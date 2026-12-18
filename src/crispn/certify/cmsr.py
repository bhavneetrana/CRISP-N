"""CMSR - Certified Maximum Safe Reduction.

This module is the contribution of the project. Everything else serves one
output: for a class of rice fields, the **largest fraction of granular urea that
can be withdrawn while a statistically guaranteed upper bound on the resulting
yield loss stays inside an agronomic tolerance** - or an explicit refusal.

    CMSR(g) = max { d in D : U_d(g) / yhat(g) <= tau }

``U_d(g)`` is a one-sided upper confidence bound on the yield loss that dose
``d`` causes in field class ``g``; ``tau = 0.05`` matches the equivalence margin
used in the nano-urea trial meta-analysis, so a certificate is directly
comparable with the agronomic literature.

Why classes and not individual fields
-------------------------------------
See ``subgroup.py``. Briefly: a field's realised loss contains irreducible
weather and measurement noise, so an honest individual-level interval is about
six times the agronomic tolerance and could never certify anything. The
conditional *mean* over a class of similar fields is identified an order of
magnitude more precisely. The individual conformal bound is still computed and
reported, because the gap between the two is itself a finding: it quantifies
exactly how far survey-scale data is from supporting per-farm guarantees.

Three design decisions make this a *frontier* rather than a pile of tests.

1. **Simultaneous validity.** Doses x classes tests are run, so each is
   evaluated at ``alpha / (|D| * K)``. By a union bound the entire
   recommendation table holds simultaneously at ``1 - alpha``. A farmer's
   certificate is a statement about the whole table, not one cell of it.

2. **Monotone enforcement.** A deeper cut cannot cost less yield, but
   independently estimated bounds can violate that by chance. A running maximum
   across ascending doses restores monotonicity, only ever raising a bound, and
   makes CMSR well defined: the certified set becomes a prefix of the ladder.

3. **Abstention is a first-class output.** A class too small to bound, or a
   field falling outside the support the shift weights can cover, is returned
   as ``abstain`` - never as a cautious zero. Conflating "we cannot tell" with
   "do not cut" would hide the method's uncertainty from whoever acts on it.

Evidence tiers. The meta-analysis detected no yield penalty only for arms
retaining at least 75% of conventional nitrogen, so certified doses up to 0.25
are labelled ``evidence-backed`` and deeper certified cuts ``experimental``,
even when the statistics support them.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from lightgbm import LGBMRegressor

from ..causal.learners import build as build_learner
from ..causal.nuisance import LGBM_KW, cross_fit, overlap_diagnostics
from ..config import CertificationConfig, ContrastConfig
from ..conformal.split_conformal import OneSidedConformal
from ..conformal.weighted import MaskedShift, ShiftWeights, WeightedOneSidedConformal
from ..data import schema as sch
from ..data.preprocess import DesignSpec, build_contrast, trim_by_propensity
from .subgroup import SubgroupModel, count_leaves, fit_subgroups

TIER_NONE = "none"
TIER_EVIDENCE = "evidence-backed"
TIER_EXPERIMENTAL = "experimental"
TIER_ABSTAIN = "abstain"


@dataclass
class DoseModel:
    dose: float
    learner: object
    subgroups: SubgroupModel
    conformal: OneSidedConformal | None
    numeric: list[str]
    categorical: list[str]
    feature_names: list[str]
    n_fit: int
    n_cal: int
    alpha_family: float
    overlap: dict
    gap_error: float
    calib_X: np.ndarray | None = None
    calib_psi: np.ndarray | None = None
    notes: list[str] = field(default_factory=list)


@dataclass
class CMSRResult:
    doses: tuple[float, ...]
    upper: np.ndarray            # (n, n_doses) monotone group bounds, t/ha
    tau_hat: np.ndarray          # (n, n_doses) point CATE, t/ha
    rel_upper: np.ndarray        # (n, n_doses) bound / predicted yield
    certified: np.ndarray        # (n, n_doses) bool
    cmsr: np.ndarray             # (n,) certified maximum safe reduction
    tier: np.ndarray             # (n,) str
    y_base: np.ndarray           # (n,) predicted yield at current N
    abstain: np.ndarray          # (n,) bool
    leaf: np.ndarray             # (n,) class id at the shallowest dose
    individual_upper: np.ndarray  # (n, n_doses) conformal ITE bounds, for contrast
    tolerance: float
    alpha: float
    leaves: np.ndarray | None = None     # (n, n_doses) class id of EACH dose
    raw_upper: np.ndarray | None = None  # (n, n_doses) bounds before monotone step

    def summary(self) -> pd.DataFrame:
        rows = []
        for j, d in enumerate(self.doses):
            rows.append({
                "dose": d,
                "tau_hat_t_ha": float(np.nanmean(self.tau_hat[:, j])),
                "group_upper_t_ha": float(np.nanmean(self.upper[:, j])),
                "indiv_upper_t_ha": float(np.nanmean(self.individual_upper[:, j])),
                "rel_upper": float(np.nanmean(self.rel_upper[:, j])),
                "certified_share": float(np.nanmean(self.certified[:, j])),
            })
        return pd.DataFrame(rows)

    def frontier_distribution(self) -> pd.DataFrame:
        vals, counts = np.unique(self.cmsr, return_counts=True)
        return pd.DataFrame({"cmsr": vals, "n_fields": counts,
                             "share": counts / len(self.cmsr)})

    def nitrogen_saved(self, n_rate: np.ndarray) -> np.ndarray:
        return np.asarray(n_rate, float) * self.cmsr


class CMSRCertifier:
    def __init__(self,
                 learner: str = "dragonnet",
                 cert: CertificationConfig | None = None,
                 contrast: ContrastConfig | None = None,
                 seed: int = 0,
                 shift_exclude: tuple[str, ...] = ("region",),
                 calibration_fraction: float = 0.40,
                 score: str = "cqr",
                 n_folds: int = 5,
                 tree_depth: int = 3,
                 min_samples_leaf: int = 400,
                 with_individual_bounds: bool = True):
        self.learner_name = learner
        self.cert = cert or CertificationConfig()
        self.contrast_cfg = contrast or ContrastConfig()
        self.seed = seed
        self.calibration_fraction = calibration_fraction
        self.score = score
        self.n_folds = n_folds
        self.tree_depth = tree_depth
        self.min_samples_leaf = min_samples_leaf
        # Design-column prefixes hidden from the covariate-shift gate.
        self.shift_exclude = tuple(shift_exclude)
        self.with_individual_bounds = with_individual_bounds
        self.models_: dict[float, DoseModel] = {}
        self.diagnostics_: list[dict] = []
        self.shift_diagnostics_: dict[float, dict] = {}

    # ------------------------------------------------------------------ fit
    def fit(self, df: pd.DataFrame, numeric: list[str],
            categorical: list[str] | None = None):
        categorical = categorical or []
        rng = np.random.default_rng(self.seed)

        # One frozen design layout for the whole certifier. Fitting it on the
        # full survey rather than on each dose contrast is what keeps the
        # feature space identical between fitting and certification.
        self.design_ = DesignSpec.fit(df, numeric, categorical)
        names = self.design_.names
        self.shift_cols_ = np.array(
            [i for i, nm in enumerate(names)
             if not any(nm.startswith(p) for p in self.shift_exclude)], int)
        self.shift_excluded_ = [nm for nm in names
                                if any(nm.startswith(p) for p in self.shift_exclude)]

        # Observational yield model at the field's own rate. Nitrogen is a
        # feature here on purpose: this is the denominator that converts an
        # absolute bound into a relative one, not a causal contrast.
        self.yield_design_ = DesignSpec.fit(
            df, numeric + [sch.TREATMENT], categorical)
        self.yield_model_ = LGBMRegressor(random_state=self.seed, **LGBM_KW).fit(
            self.yield_design_.transform(df), df[sch.OUTCOME].to_numpy(float))

        prepared: list[dict] = []
        total_leaves = 0

        # ---- pass 1: build every dose's splits and count leaves, so the
        # ---- union bound can be sized before any bound is computed.
        for dose in self.cert.dose_grid:
            c = build_contrast(df, dose, self.contrast_cfg)
            if c.frame.empty or min(c.n_treated, c.n_control) < 60:
                self.diagnostics_.append({
                    "dose": dose, "status": "skipped",
                    "reason": f"arms too small ({c.n_treated}/{c.n_control})"})
                continue

            X = self.design_.transform(c.frame)
            names = self.design_.names
            T = c.frame["T"].to_numpy(int)
            Y = c.frame[sch.OUTCOME].to_numpy(float)

            nu = cross_fit(X, T, Y, self.n_folds, self.seed)
            keep = trim_by_propensity(nu.e, self.contrast_cfg)
            psi = nu.dr_pseudo_outcome(T, Y, self.contrast_cfg.trim_propensity)

            Xk, Tk, Yk, psik = X[keep], T[keep], Y[keep], psi[keep]
            if len(psik) < 400:
                self.diagnostics_.append({
                    "dose": dose, "status": "skipped",
                    "reason": f"only {len(psik)} rows after trimming"})
                continue

            perm = rng.permutation(len(psik))
            n_cal = int(round(self.calibration_fraction * len(psik)))
            cal_idx, fit_idx = perm[:n_cal], perm[n_cal:]

            learner = build_learner(self.learner_name, seed=self.seed)
            learner.fit(Xk[fit_idx], Tk[fit_idx], Yk[fit_idx])
            tau_fit = learner.predict_cate(Xk[fit_idx])

            # Leaves must be large enough that their DR bound is tighter than
            # the tolerance. Scaling the minimum with the available rows keeps
            # a small survey honest (fewer, bigger classes) instead of
            # producing many classes nobody can bound.
            leaf_min = max(self.min_samples_leaf, int(0.10 * len(fit_idx)))
            n_leaves = count_leaves(Xk[fit_idx], tau_fit, self.tree_depth,
                                    leaf_min, self.seed)
            total_leaves += n_leaves

            prepared.append(dict(
                dose=dose, X=Xk, T=Tk, Y=Yk, psi=psik, names=names,
                fit_idx=fit_idx, cal_idx=cal_idx, learner=learner,
                tau_fit=tau_fit, n_leaves=n_leaves,
                overlap=overlap_diagnostics(nu.e, T), gap_error=c.gap_error,
                trimmed=int((~keep).sum()), notes=c.notes,
                n_treated=c.n_treated, n_control=c.n_control,
                strata=c.strata_used,
            ))

        if not prepared:
            raise RuntimeError(
                "no dose could be fitted; inspect .diagnostics_ - usually the "
                "strata are too small or nitrogen rates too uniform")

        self.n_tests_ = max(total_leaves, 1)

        # ---- pass 2: bound every leaf at the family-wide corrected level.
        for p in prepared:
            Xk, psik = p["X"], p["psi"]
            fit_idx, cal_idx = p["fit_idx"], p["cal_idx"]
            learner = p["learner"]

            sub = fit_subgroups(
                X_fit=Xk[fit_idx], tau_fit=p["tau_fit"],
                X_cal=Xk[cal_idx], psi_cal=psik[cal_idx],
                tau_cal=learner.predict_cate(Xk[cal_idx]),
                feature_names=p["names"],
                alpha=self.cert.alpha, n_tests=self.n_tests_,
                max_depth=self.tree_depth,
                min_samples_leaf=max(self.min_samples_leaf,
                                     int(0.10 * len(fit_idx))),
                seed=self.seed,
            )

            conf = None
            if self.with_individual_bounds:
                conf = OneSidedConformal(alpha=self.cert.per_dose_alpha,
                                         score=self.score, seed=self.seed)
                conf.fit(X_cal=Xk[cal_idx], psi_cal=psik[cal_idx],
                         X_fit=Xk[fit_idx], psi_fit=psik[fit_idx])

            self.models_[p["dose"]] = DoseModel(
                dose=p["dose"], learner=learner, subgroups=sub, conformal=conf,
                numeric=numeric, categorical=categorical,
                feature_names=p["names"],
                n_fit=len(fit_idx), n_cal=len(cal_idx),
                alpha_family=self.cert.alpha, overlap=p["overlap"],
                gap_error=p["gap_error"],
                calib_X=Xk[cal_idx], calib_psi=psik[cal_idx],
                notes=p["notes"],
            )
            self.diagnostics_.append({
                "dose": p["dose"], "status": "fitted",
                "n_treated": p["n_treated"], "n_control": p["n_control"],
                "n_fit": len(fit_idx), "n_cal": len(cal_idx),
                "trimmed": p["trimmed"], "leaves": p["n_leaves"],
                "leaf_min": max(self.min_samples_leaf, int(0.10 * len(fit_idx))),
                "leaves_bounded": len(sub.bounds),
                "indiv_conformal_q": None if conf is None else conf.q_,
                "gap_error": p["gap_error"], "strata": p["strata"],
            })
        return self

    # -------------------------------------------------------------- certify
    def certify(self, df: pd.DataFrame, weighted: bool = False) -> CMSRResult:
        doses = tuple(sorted(self.models_))
        n = len(df)
        upper = np.full((n, len(doses)), np.inf)
        indiv = np.full((n, len(doses)), np.inf)
        tau_hat = np.full((n, len(doses)), np.nan)
        leaf = np.zeros(n, dtype=int)
        leaves = np.zeros((n, len(doses)), dtype=int)

        y_base = np.clip(
            self.yield_model_.predict(self.yield_design_.transform(df)), 0.3, None)
        X = self.design_.transform(df)

        for j, dose in enumerate(doses):
            m = self.models_[dose]
            tau_hat[:, j] = m.learner.predict_cate(X)
            leaves[:, j] = m.subgroups.assign(X)
            if j == 0:
                leaf = leaves[:, 0]

            if weighted and m.calib_X is not None:
                # Shift weighting applies to the CLASS bound, which is what
                # drives CMSR. Weighting only the individual conformal bound
                # would leave the certificate itself uncorrected.
                shift_g = self._shift(m.calib_X, X)
                self.shift_diagnostics_[dose] = shift_g.diagnostics
                if shift_g.overlap_ok_:
                    upper[:, j] = m.subgroups.upper_weighted(X, shift_g.weights)
                else:
                    # No covariate overlap: the likelihood ratio is undefined,
                    # so the transfer is not identified and the field abstains.
                    upper[:, j] = np.inf
            else:
                upper[:, j] = m.subgroups.upper_for(X)

            if m.conformal is not None:
                if weighted and m.calib_X is not None:
                    shift = self._shift(m.calib_X, X)
                    wc = WeightedOneSidedConformal(alpha=m.conformal.alpha,
                                                   seed=self.seed)
                    qhat_cal = m.conformal.qhat_model_.predict(m.calib_X)
                    wc.fit(m.calib_X, m.calib_psi, qhat_cal, shift)
                    indiv[:, j] = wc.upper(X, m.conformal.qhat_model_.predict(X))
                else:
                    indiv[:, j] = m.conformal.upper(X, tau_hat[:, j])

        raw_upper = upper.copy()
        upper = np.maximum.accumulate(upper, axis=1)
        indiv = np.maximum.accumulate(indiv, axis=1)

        rel_upper = upper / y_base[:, None]
        certified = rel_upper <= self.cert.tolerance
        abstain = ~np.isfinite(upper).any(axis=1)

        cmsr = np.zeros(n)
        for j, dose in enumerate(doses):
            cmsr = np.where(certified[:, j], dose, cmsr)

        tier = np.full(n, TIER_NONE, dtype=object)
        tier = np.where(cmsr > 0, TIER_EXPERIMENTAL, tier)
        tier = np.where((cmsr > 0) & (cmsr <= self.cert.evidence_backed_cap),
                        TIER_EVIDENCE, tier)
        tier = np.where(abstain, TIER_ABSTAIN, tier)

        return CMSRResult(
            doses=doses, upper=upper, tau_hat=tau_hat, rel_upper=rel_upper,
            certified=certified, cmsr=cmsr, tier=tier.astype(str),
            y_base=y_base, abstain=abstain, leaf=leaf,
            individual_upper=indiv,
            tolerance=self.cert.tolerance, alpha=self.cert.alpha,
            leaves=leaves, raw_upper=raw_upper,
        )

    def diagnostics_frame(self) -> pd.DataFrame:
        return pd.DataFrame(self.diagnostics_)

    def _shift(self, calib_X: np.ndarray, X: np.ndarray):
        """Fit the gate, hiding any design columns named in shift_exclude."""
        cols = getattr(self, "shift_cols_", None)
        if cols is None or len(cols) == len(self.design_.names):
            return ShiftWeights(seed=self.seed).fit(calib_X, X)
        inner = ShiftWeights(seed=self.seed).fit(calib_X[:, cols], X[:, cols])
        return MaskedShift(inner, cols, self.shift_excluded_)

    def rules(self, dose: float) -> str:
        return self.models_[dose].subgroups.rules()
