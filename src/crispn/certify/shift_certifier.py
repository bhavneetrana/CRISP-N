"""Class-level certificates for a proportional nitrogen cut (revised certifier).

What is certified
-----------------
For a field class ``g`` and a cut ``d`` the claim is about what the farmer does:
every field in the class lowers *its own* nitrogen rate N to (1 - d) N.

    H0(g, d):  E[Y(N) - Y((1-d)N) | g]  >  eps * E[Y(N) | g]

The certificate "class g may cut by d" is issued only when H0 is rejected. This
is a modified treatment policy (Haneuse & Rotnitzky 2013; Diaz et al. 2023), so
no reference rate, no dose bands and no discarded fields are needed.

The score
---------
    eta_d = (1-eps) Y - mu(X,(1-d)N) - r_d(X,N) * (Y - mu(X,N))

with ``mu`` a cross-fitted yield surface and ``r_d`` the density ratio of the
shifted to the observed nitrogen rate. E[eta_d | g] <= 0 is exactly "the class
loses at most eps". The score is Neyman-orthogonal: the bias is a product of the
errors of ``mu`` and ``r_d``.

The bound is a one-sided Student-t confidence bound on a class mean. It is
asymptotic and it rests on no unmeasured confounding and on overlap. It is NOT a
conformal bound: conformal prediction bounds one field's outcome, and such a
bound is several times wider than the tolerance.

Multiplicity
------------
Classes are learned once, on a discovery split, and shared by every dose. Within
a class the doses are tested in increasing order and testing stops at the first
failure, so a class spends alpha/|G| however long the dose ladder is. A union
bound over classes then controls the chance of ANY false certificate at alpha.

Two safeguards
--------------
*Overlap gate.* A deep cut moves fields to rates that few farmers use, and the
density ratio then rests on a handful of fields. A dose is tested only if the
reweighted calibration sample of the class is worth at least ``min_ess`` fields.
The gate looks at covariates and nitrogen rates, never at yields.

*Guard against hidden confounding.* ``benchmark_bias`` leaves out each of the
strongest RECORDED drivers of the nitrogen rate in turn and records how far the
estimated loss moves. ``certify_classes(guard=k)`` adds k times the largest move
to the bound, so a certificate survives a hidden factor that does k times the
damage of hiding the strongest recorded one. It can only raise a bound, so it
never makes a certificate less safe.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from lightgbm import LGBMClassifier, LGBMRegressor
from scipy import stats
from sklearn.tree import DecisionTreeRegressor, export_text

DOSES = (0.10, 0.20, 0.25, 0.30, 0.40, 0.50)


@dataclass(frozen=True)
class ShiftCertConfig:
    doses: tuple[float, ...] = DOSES
    tolerance: float = 0.05
    alpha: float = 0.10
    focal_dose: float = 0.25        # dose whose predicted loss defines classes
    discovery_fraction: float = 0.40
    n_folds: int = 5
    max_depth: int = 3
    min_leaf_fraction: float = 0.08
    ratio_clip: float = 20.0
    min_ess: float = 150.0          # overlap gate, in effective fields
    n_benchmark: int = 3            # recorded drivers hidden for the guard
    seed: int = 0
    n_jobs: int = 2
    mu_kw: dict = field(default_factory=lambda: dict(
        n_estimators=300, learning_rate=0.05, num_leaves=15,
        min_child_samples=60, subsample=0.9, subsample_freq=1,
        colsample_bytree=0.8, max_bin=63, verbosity=-1))
    ratio_kw: dict = field(default_factory=lambda: dict(
        n_estimators=60, learning_rate=0.15, num_leaves=15,
        min_child_samples=100, subsample=0.9, subsample_freq=1,
        colsample_bytree=0.5, max_bin=63, verbosity=-1))


def covariate_groups(names):
    """Design columns of each covariate, e.g. {"region": [0, 1], "soil_oc": [2]}."""
    out: dict[str, list[int]] = {}
    for i, name in enumerate(names):
        out.setdefault(name.split("=")[0].split("__")[0], []).append(i)
    return out


def _with_n(X, n, n_mean):
    """Design with the rate and its deviation from the rate expected given X."""
    return np.column_stack([X, n, n - n_mean])


class _Nuisance:
    """Yield surface mu(x, n), rate model E[N|x] and density ratios r_d(x, n)."""

    def __init__(self, cfg: ShiftCertConfig, with_ratio: bool = True):
        self.cfg, self.with_ratio = cfg, with_ratio

    def fit(self, X, n, y):
        c = self.cfg
        kw = dict(random_state=c.seed, n_jobs=c.n_jobs)
        self.rate_ = LGBMRegressor(**c.mu_kw, **kw).fit(X, n)
        nm = self.rate_.predict(X)
        self.mu_ = LGBMRegressor(**c.mu_kw, **kw).fit(_with_n(X, n, nm), y)
        self.ratio_ = {}
        if self.with_ratio:
            obs = _with_n(X, n, nm)
            lab = np.r_[np.zeros(len(n)), np.ones(len(n))]
            for d in c.doses:
                Z = np.vstack([obs, _with_n(X, (1 - d) * n, nm)])
                self.ratio_[d] = LGBMClassifier(**c.ratio_kw, **kw).fit(Z, lab)
        return self

    def mu(self, X, n):
        return self.mu_.predict(_with_n(X, n, self.rate_.predict(X)))

    def ratio(self, X, n, d):
        p = self.ratio_[d].predict_proba(
            _with_n(X, n, self.rate_.predict(X)))[:, 1]
        return np.clip(p / np.clip(1 - p, 1e-6, None), 0.0, self.cfg.ratio_clip)


class ShiftCertifier:
    """Learn classes on one split, certify cuts for them on the other."""

    def __init__(self, cfg: ShiftCertConfig | None = None):
        self.cfg = cfg or ShiftCertConfig()

    # ------------------------------------------------------------------ fit
    def fit(self, X, n, y, class_X=None, class_names=None):
        """X: adjustment covariates (never any N-derived column). class_X: the
        columns the readable tree may use; defaults to X."""
        c = self.cfg
        X, n, y = (np.asarray(a, float) for a in (X, n, y))
        CX = X if class_X is None else np.asarray(class_X, float)
        self.class_names_ = class_names
        rng = np.random.default_rng(c.seed)
        perm = rng.permutation(len(y))
        n_disc = int(round(c.discovery_fraction * len(y)))
        A, B = perm[:n_disc], perm[n_disc:]
        self.disc_idx_, self.cal_idx_ = A, B

        # classes: a shallow tree on the predicted relative loss, split A only
        nuA = _Nuisance(c, with_ratio=False).fit(X[A], n[A], y[A])
        base = nuA.mu(X[A], n[A])
        rel = 1.0 - nuA.mu(X[A], (1 - c.focal_dose) * n[A]) / np.clip(base, 0.3, None)
        self.tree_ = DecisionTreeRegressor(
            max_depth=c.max_depth, random_state=c.seed,
            min_samples_leaf=max(int(c.min_leaf_fraction * len(A)), 50),
        ).fit(CX[A], rel)
        self.surface_ = nuA

        # scores: cross-fitted on split B, discovery rows always in training
        self.scores_, self.resid_ = self._scores(X, n, y, A, B)
        self.cal_class_ = self.tree_.apply(CX[B])
        self.classes_ = np.unique(self.tree_.apply(CX[A]))
        self.cells_ = self._cells(self.scores_, self.cal_class_)
        self.bias_ = None
        return self

    def _scores(self, X, n, y, A, B):
        c = self.cfg
        folds = np.random.default_rng(c.seed + 1).permutation(len(B)) % c.n_folds
        eta = {d: np.zeros(len(B)) for d in c.doses}
        self.ratio_cal_ = {d: np.zeros(len(B)) for d in c.doses}
        resid = np.zeros(len(B))
        for k in range(c.n_folds):
            te = folds == k
            tr = np.r_[A, B[~te]]
            nu = _Nuisance(c).fit(X[tr], n[tr], y[tr])
            Xt, nt, yt = X[B[te]], n[B[te]], y[B[te]]
            res = yt - nu.mu(Xt, nt)
            resid[te] = res
            for d in c.doses:
                r = nu.ratio(Xt, nt, d)
                r = r / r.mean()
                self.ratio_cal_[d][te] = r
                eta[d][te] = ((1 - c.tolerance) * yt
                              - nu.mu(Xt, (1 - d) * nt) - r * res)
        return eta, resid

    # ------------------------------------------------ hidden-bias benchmark
    def benchmark_bias(self, X, n, y, groups, class_X=None):
        """How far the estimated loss moves when a recorded driver is hidden.

        ``groups`` maps a covariate to its design columns (``covariate_groups``).
        Sets ``drivers_`` and ``bias_[class, dose]``, the largest move in t/ha.
        """
        c = self.cfg
        X, n, y = (np.asarray(a, float) for a in (X, n, y))
        g = self.assign(X if class_X is None else class_X)
        half = np.random.default_rng(c.seed + 2).permutation(len(y)) % 2
        gain = np.zeros(X.shape[1])

        def losses(cols):
            out = {d: np.zeros(len(y)) for d in c.doses}
            for k in (0, 1):
                tr, te = half != k, half == k
                nu = _Nuisance(c, with_ratio=False).fit(X[tr][:, cols], n[tr], y[tr])
                if len(cols) == X.shape[1]:
                    gain[:] += nu.rate_.booster_.feature_importance("gain")
                Z = X[te][:, cols]
                now = nu.mu(Z, n[te])
                for d in c.doses:
                    out[d][te] = now - nu.mu(Z, (1 - d) * n[te])
            return out

        full = losses(list(range(X.shape[1])))
        self.drivers_ = sorted(groups, key=lambda j: -gain[groups[j]].sum()
                               )[:c.n_benchmark]
        self.bias_ = {(k, d): 0.0 for k in self.classes_ for d in c.doses}
        for j in self.drivers_:
            hidden = set(groups[j])
            part = losses([i for i in range(X.shape[1]) if i not in hidden])
            for k in self.classes_:
                m = g == k
                for d in c.doses:
                    if m.any():
                        move = abs(float(part[d][m].mean() - full[d][m].mean()))
                        self.bias_[k, d] = max(self.bias_[k, d], move)
        return self.bias_

    # --------------------------------------------------------------- bounds
    def _cells(self, scores, cls, weights=None, gate=True):
        """Mean, standard error and degrees of freedom for each (class, dose).

        An infinite mean marks a cell that the overlap gate refuses.
        """
        cells = {}
        for g in self.classes_:
            m = cls == g
            for d in self.cfg.doses:
                s = scores[d][m]
                w = np.ones(m.sum()) if weights is None else weights[m]
                if len(s) < 2 or w.sum() <= 0:
                    cells[g, d] = (np.inf, np.inf, 1.0)
                    continue
                ess = w.sum() ** 2 / (w ** 2).sum()
                mean = (w * s).sum() / w.sum()
                se = np.sqrt((w ** 2 * (s - mean) ** 2).sum()) / w.sum()
                wr = w * self.ratio_cal_[d][m]
                overlap = wr.sum() ** 2 / max((wr ** 2).sum(), 1e-12)
                if gate and min(ess, overlap) < self.cfg.min_ess:
                    mean = se = np.inf
                cells[g, d] = (mean, se, max(ess - 1, 1.0))
        return cells

    def certify_classes(self, rule: str = "sequential", cells=None, alpha=None,
                        guard: float = 0.0):
        """Deepest certified cut per class.

        rule: "sequential" (proposed), "bonferroni" (every cell at
        alpha/(|G||D|)), "marginal" (every cell at alpha), "point" (no bound).
        guard: multiple of the hidden-bias benchmark added to every bound.
        """
        if guard and self.bias_ is None:
            raise ValueError("call benchmark_bias() before using a guard")
        c = self.cfg
        cells = cells or self.cells_
        a = alpha or c.alpha
        level = {"sequential": a / len(self.classes_),
                 "bonferroni": a / (len(self.classes_) * len(c.doses)),
                 "marginal": a, "point": 0.5}[rule]
        out = {}
        for g in self.classes_:
            best = 0.0
            for d in c.doses:
                mean, se, df = cells[g, d]
                if not np.isfinite(mean):
                    break
                extra = guard * self.bias_[g, d] if guard else 0.0
                if mean + stats.t.ppf(1 - level, df) * se + extra > 0:
                    break
                best = d
            out[int(g)] = best
        return out

    def assign(self, class_X):
        return self.tree_.apply(np.asarray(class_X, float))

    def issue(self, class_X, rule="sequential", cells=None, guard=0.0):
        table = self.certify_classes(rule, cells, guard=guard)
        return np.array([table[int(g)] for g in self.assign(class_X)])

    def rules(self):
        return export_text(self.tree_, feature_names=self.class_names_,
                           decimals=2)
