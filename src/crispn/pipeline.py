"""End-to-end CRISP-N run: fit, certify, validate, report.

The order is deliberate. Learner comparison comes first so the certifier is not
built on an estimator nobody checked; certification follows; validation against
ground truth comes last and is allowed to fail loudly. Every stage writes its
table to ``artifacts/`` so a reader can audit any number without rerunning.
"""
from __future__ import annotations

import json
import logging
import time
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from .causal.learners import PREDICTIVE_ONLY, REGISTRY, build
from .causal.predictive_baseline import PredictiveYieldBaseline
from .certify.cmsr import CMSRCertifier
from .config import ARTIFACTS
from .data import schema as sch
from .data.loader import LoadResult, load
from .data.preprocess import DesignSpec, build_contrast
from .data.synthetic import SyntheticSpec, true_loss
from .evaluation import coverage as cov
from .evaluation import metrics as mt
from .evaluation import policy as pol
from .nano.substitution import NanoScenario

log = logging.getLogger("crispn")
CATEGORICAL = ["region", "variety_type", "year"]


@dataclass
class PipelineOptions:
    prefer: str = "auto"
    learner: str = "dragonnet"
    focal_dose: float = 0.25
    seed: int = 0
    compare_learners: bool = True
    leave_one_region_out: bool = True
    confounding_sweep: tuple[float, ...] = (0.0, 0.3, 0.6)
    n_fields: int | None = None
    outdir: Path = ARTIFACTS
    quick: bool = False

    def resolved(self) -> PipelineOptions:
        if self.quick:
            self.confounding_sweep = (0.0,)
            self.leave_one_region_out = False
            self.n_fields = self.n_fields or 9000
        return self


def _save(df: pd.DataFrame | dict, path: Path, label: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(df, pd.DataFrame):
        df.to_csv(path, index=False)
    else:
        path.write_text(json.dumps(df, indent=2, default=float))
    log.info("wrote %s -> %s", label, path.name)


def compare_learner_table(res: LoadResult, dose: float,
                          seed: int) -> pd.DataFrame:
    """Every learner plus the predictive baseline, scored on the contrast."""
    df = res.frame
    c = build_contrast(df, dose)
    spec = DesignSpec.fit(df, res.confounders, CATEGORICAL)
    Xc = spec.transform(c.frame)
    T = c.frame["T"].to_numpy(int)
    Y = c.frame[sch.OUTCOME].to_numpy(float)

    cates: dict[str, np.ndarray] = {}
    timings: dict[str, float] = {}
    for name in REGISTRY:
        t0 = time.time()
        try:
            m = build(name, seed=seed).fit(Xc, T, Y)
            cates[name] = m.predict_cate(Xc)
            timings[name] = time.time() - t0
        except Exception as exc:                       # noqa: BLE001
            log.warning("learner %s failed: %s", name, exc)

    # The baseline the literature actually uses: a yield surface over ALL
    # fields with nitrogen as a feature, differenced across nitrogen.
    pb = PredictiveYieldBaseline(seed=seed).fit(
        spec.transform(df), df[sch.TREATMENT].to_numpy(float),
        df[sch.OUTCOME].to_numpy(float))
    cates["predictive_yield_surface"] = pb.predict_loss(
        Xc, c.frame["n_ref"].to_numpy(float), dose)
    timings["predictive_yield_surface"] = np.nan

    if not res.has_oracle:
        out = pd.DataFrame([{"learner": k, "ate_hat": float(np.mean(v))}
                            for k, v in cates.items()])
        out["seconds"] = out["learner"].map(timings)
        out["kind"] = np.where(out["learner"].isin(
            set(PREDICTIVE_ONLY) | {"predictive_yield_surface"}),
            "predictive", "causal")
        return out

    truth = true_loss(c.frame, dose, baseline="reference")
    out = mt.compare_learners(cates, truth)
    out["seconds"] = out["learner"].map(timings)
    out["kind"] = np.where(out["learner"].isin(
        set(PREDICTIVE_ONLY) | {"predictive_yield_surface"}),
        "predictive", "causal")
    return out


def run(options: PipelineOptions | None = None) -> dict:
    opt = (options or PipelineOptions()).resolved()
    out = Path(opt.outdir)
    out.mkdir(parents=True, exist_ok=True)
    report: dict = {"options": {k: (list(v) if isinstance(v, tuple) else str(v))
                                for k, v in asdict(opt).items()}}
    t_start = time.time()

    # ---------------------------------------------------------------- data
    spec = SyntheticSpec(**({"n_fields": opt.n_fields} if opt.n_fields else {}))
    res = load(opt.prefer, spec=spec)
    log.info("data loaded\n%s", res.describe())
    report["data"] = {
        "source": res.source, "rows": int(len(res.frame)),
        "regions": int(res.frame[sch.REGION].nunique()),
        "confounders": res.confounders, "has_oracle": res.has_oracle,
        "notes": res.notes,
    }

    # ----------------------------------------------------- learner contest
    if opt.compare_learners:
        tbl = compare_learner_table(res, opt.focal_dose, opt.seed)
        _save(tbl, out / "learner_comparison.csv", "learner comparison")
        report["learner_comparison"] = tbl.to_dict("records")

    # ------------------------------------------------------- certification
    cert = CMSRCertifier(learner=opt.learner, seed=opt.seed)
    cert.fit(res.frame, res.confounders, CATEGORICAL)
    diag = cert.diagnostics_frame()
    _save(diag, out / "certifier_diagnostics.csv", "certifier diagnostics")
    report["union_bound_tests"] = int(cert.n_tests_)

    result = cert.certify(res.frame)
    _save(result.summary(), out / "cmsr_by_dose.csv", "per-dose summary")
    _save(result.frontier_distribution(), out / "cmsr_frontier.csv", "frontier")
    report["cmsr_by_dose"] = result.summary().to_dict("records")
    report["frontier"] = result.frontier_distribution().to_dict("records")

    n_rate = res.frame[sch.TREATMENT].to_numpy(float)
    report["nitrogen"] = {
        "mean_applied_kg_ha": float(n_rate.mean()),
        "mean_certified_cut": float(result.cmsr.mean()),
        "mean_n_saved_kg_ha": float(result.nitrogen_saved(n_rate).mean()),
        "share_any_cut": float((result.cmsr > 0).mean()),
        "share_abstain": float(result.abstain.mean()),
    }

    # decision rules, which are the human-readable deliverable
    rules_path = out / "decision_rules.txt"
    rules_path.write_text("\n\n".join(
        f"=== dose {d:.2f} ===\n{cert.rules(d)}" for d in sorted(cert.models_)))
    log.info("wrote decision rules -> %s", rules_path.name)

    # ------------------------------------------------------------ nano layer
    focal_rel = result.rel_upper[
        np.arange(len(result.cmsr)),
        np.clip(np.searchsorted(np.array(result.doses), result.cmsr), 0,
                len(result.doses) - 1)]
    advice = NanoScenario(tolerance=result.tolerance).advise(
        result.cmsr, n_rate, focal_rel)
    _save(advice.head(500), out / "nano_advice_sample.csv", "nano advice sample")
    report["nano"] = NanoScenario(tolerance=result.tolerance).aggregate(advice)

    # ------------------------------------------------------------ validation
    if res.has_oracle:
        gc = cov.group_coverage(result, res.frame)
        ic = cov.individual_coverage(result, res.frame)
        fc = cov.false_certification(result, res.frame)
        ac = cov.cmsr_accuracy(result, res.frame, result.tolerance)
        pv = pol.oracle_policy_value(result, res.frame)
        _save(gc, out / "group_coverage.csv", "group coverage")
        _save(ic, out / "individual_coverage.csv", "individual coverage")
        _save(pv, out / "policy_value.csv", "policy value")
        report["group_coverage"] = gc.to_dict("records")
        report["individual_coverage"] = ic.to_dict("records")
        report["false_certification"] = fc
        report["cmsr_accuracy"] = ac
        report["policy_value"] = pv.to_dict("records")
        report["target_coverage"] = 1.0 - result.alpha

    # ------------------------------------------------- cross-region transfer
    if opt.leave_one_region_out:
        rows = []
        for region in sorted(res.frame[sch.REGION].dropna().unique()):
            tr = res.frame[res.frame[sch.REGION] != region]
            te = res.frame[res.frame[sch.REGION] == region]
            if len(te) < 500 or len(tr) < 3000:
                continue
            try:
                c2 = CMSRCertifier(learner=opt.learner, seed=opt.seed).fit(
                    tr, res.confounders, CATEGORICAL)
            except RuntimeError as exc:
                rows.append({"held_out_region": region, "status": str(exc)})
                continue
            for weighted in (False, True):
                r2 = c2.certify(te, weighted=weighted)
                row = {"held_out_region": region, "weighted": weighted,
                       "n_fields": int(len(te)),
                       "mean_cmsr": float(r2.cmsr.mean()),
                       "share_any_cut": float((r2.cmsr > 0).mean()),
                       "share_abstain": float(r2.abstain.mean())}
                if weighted:
                    # The gate's own diagnostics, one set per dose. Without
                    # these a reader sees that a region was refused but not
                    # on what evidence, so they are recorded here rather
                    # than left on the certifier object.
                    diag = getattr(c2, "shift_diagnostics_", {}) or {}
                    if diag:
                        aucs = [d["domain_auc"] for d in diag.values()]
                        row.update({
                            "domain_auc_mean": float(np.nanmean(aucs)),
                            "domain_auc_max": float(np.nanmax(aucs)),
                            "ess_min": float(np.nanmin(
                                [d.get("ess", np.nan) for d in diag.values()])),
                            "ess_frac_min": float(np.nanmin(
                                [d.get("ess_frac", np.nan) for d in diag.values()])),
                            "share_clipped_max": float(np.nanmax(
                                [d["share_clipped"] for d in diag.values()])),
                            "doses_gated": int(sum(
                                not d["overlap_ok"] for d in diag.values())),
                            "n_doses": int(len(diag)),
                        })
                if res.has_oracle:
                    row.update(cov.false_certification(r2, te))
                    row["group_coverage_focal"] = float(
                        cov.group_coverage(r2, te)["group_coverage"].mean())
                rows.append(row)
        loo = pd.DataFrame(rows)
        _save(loo, out / "transfer_leave_one_region_out.csv", "transfer")
        report["transfer"] = loo.to_dict("records")

    # --------------------------------------------- confounding stress test
    if res.has_oracle and len(opt.confounding_sweep) > 1:
        rows = []
        for hc in opt.confounding_sweep:
            s = SyntheticSpec(hidden_confounding=hc,
                              **({"n_fields": opt.n_fields} if opt.n_fields else {}))
            r3 = load("synthetic", spec=s)
            try:
                c3 = CMSRCertifier(learner=opt.learner, seed=opt.seed).fit(
                    r3.frame, r3.confounders, CATEGORICAL)
            except RuntimeError:
                continue
            res3 = c3.certify(r3.frame)
            row = {"hidden_confounding": hc,
                   "mean_cmsr": float(res3.cmsr.mean()),
                   "share_any_cut": float((res3.cmsr > 0).mean())}
            row.update(cov.false_certification(res3, r3.frame))
            row["group_coverage"] = float(
                cov.group_coverage(res3, r3.frame)["group_coverage"].mean())
            rows.append(row)
        sweep = pd.DataFrame(rows)
        _save(sweep, out / "confounding_sweep.csv", "confounding sweep")
        report["confounding_sweep"] = sweep.to_dict("records")

    report["runtime_seconds"] = round(time.time() - t_start, 1)
    _save(report, out / "report.json", "report")
    return report
