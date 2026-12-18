"""Does the guarantee hold? Validation against known ground truth.

A certificate is only worth the coverage it actually delivers, and coverage can
only be checked where the truth is known - which is why the semi-synthetic
benchmark exists. Three questions are answered separately, because conflating
them is the easiest way to overstate what has been proved.

1. **Group coverage.** The bound is a statement about a field class's *mean*
   effect. For each class: is the true mean loss at or below the bound? This is
   the quantity the union bound guarantees, so it should land at or above
   ``1 - alpha``.

2. **Individual coverage.** Does the conformal bound cover each field's own
   effect? Reported to show the cost of the individual-level question, not
   because CMSR relies on it.

3. **False certification.** Among fields issued a certificate, how often is the
   true loss actually worse than the tolerance? Reported at class level (what is
   guaranteed) *and* at field level (what a farmer experiences). The field-level
   number is necessarily worse, and publishing both is the honest framing: the
   method guarantees the average of a class, not every member of it.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from ..certify.cmsr import CMSRResult
from ..data.synthetic import true_loss, true_relative_loss


def group_coverage(result: CMSRResult, df: pd.DataFrame,
                   baseline: str = "own") -> pd.DataFrame:
    """Per-dose coverage of the class-mean bound.

    Every dose has its own class tree, so the bound for dose j is scored on the
    classes of dose j. Until December 2026 this function reused the classes of
    the shallowest dose for all doses and took the largest bound inside them,
    which reported a coverage of 1.000 where the correct figure was 29 of 30.
    """
    rows = []
    for j, dose in enumerate(result.doses):
        truth = true_loss(df, dose, baseline=baseline)
        leaf = result.leaf if result.leaves is None else result.leaves[:, j]
        bound = result.upper if result.raw_upper is None else result.raw_upper
        ok, total = 0, 0
        for lf in np.unique(leaf):
            m = leaf == lf
            if m.sum() < 2 or not np.isfinite(bound[m, j]).all():
                continue
            total += 1
            ok += int(truth[m].mean() <= bound[m, j].max())
        rows.append({
            "dose": dose,
            "classes": total,
            "classes_covered": ok,
            "group_coverage": ok / total if total else np.nan,
        })
    return pd.DataFrame(rows)


def individual_coverage(result: CMSRResult, df: pd.DataFrame,
                        baseline: str = "own") -> pd.DataFrame:
    rows = []
    for j, dose in enumerate(result.doses):
        truth = true_loss(df, dose, baseline=baseline)
        gi = np.isfinite(result.individual_upper[:, j])
        gg = np.isfinite(result.upper[:, j])
        rows.append({
            "dose": dose,
            "indiv_coverage": float((truth[gi] <= result.individual_upper[gi, j]).mean())
            if gi.any() else np.nan,
            "indiv_mean_width": float(result.individual_upper[gi, j].mean())
            if gi.any() else np.nan,
            "group_mean_width": float(result.upper[gg, j].mean())
            if gg.any() else np.nan,
            "width_ratio": float(result.individual_upper[gi, j].mean()
                                 / max(result.upper[gg, j].mean(), 1e-9))
            if gi.any() and gg.any() else np.nan,
        })
    return pd.DataFrame(rows)


def false_certification(result: CMSRResult, df: pd.DataFrame,
                        baseline: str = "own") -> dict:
    """The headline safety metric.

    A certificate at CMSR = d claims the class mean loss of a d cut is within
    tolerance. ``class_fcr`` checks exactly that claim. ``field_fcr`` reports how
    many individual certified fields exceed tolerance anyway - larger by
    construction, since a class mean hides within-class spread.
    """
    issued = result.cmsr > 0
    if not issued.any():
        return {"n_certified": 0, "share_certified": 0.0,
                "class_fcr": np.nan, "field_fcr": np.nan,
                "mean_true_rel_loss": np.nan, "p95_true_rel_loss": np.nan}

    field_bad = np.zeros(len(df), bool)
    true_rel = np.full(len(df), np.nan)
    for dose in np.unique(result.cmsr[issued]):
        m = result.cmsr == dose
        rel = true_relative_loss(df, float(dose), baseline=baseline)
        true_rel[m] = rel[m]
        field_bad[m] = rel[m] > result.tolerance

    class_bad, class_total = 0, 0
    for lf in np.unique(result.leaf):
        for dose in np.unique(result.cmsr[issued]):
            m = (result.leaf == lf) & (result.cmsr == dose)
            if m.sum() < 2:
                continue
            class_total += 1
            rel = true_relative_loss(df, float(dose), baseline=baseline)
            class_bad += int(rel[m].mean() > result.tolerance)

    return {
        "n_certified": int(issued.sum()),
        "share_certified": float(issued.mean()),
        "class_fcr": class_bad / class_total if class_total else np.nan,
        "field_fcr": float(field_bad[issued].mean()),
        "mean_true_rel_loss": float(np.nanmean(true_rel[issued])),
        "p95_true_rel_loss": float(np.nanquantile(true_rel[issued], 0.95)),
    }


def cmsr_accuracy(result: CMSRResult, df: pd.DataFrame,
                  tolerance: float, baseline: str = "own") -> dict:
    """How close is the certified frontier to the oracle frontier?

    ``over_issued`` is the share of fields certified deeper than the truth
    allows - the unsafe direction. ``under_issued`` is conservatism: real
    nitrogen savings the method declined to authorise.
    """
    doses = np.array(result.doses)
    oracle = np.zeros(len(df))
    for d in np.sort(doses):
        ok = true_relative_loss(df, float(d), baseline=baseline) <= tolerance
        oracle = np.where(ok, d, oracle)
    return {
        "mean_cmsr": float(result.cmsr.mean()),
        "mean_oracle": float(oracle.mean()),
        "exact_match": float((result.cmsr == oracle).mean()),
        "over_issued": float((result.cmsr > oracle).mean()),
        "under_issued": float((result.cmsr < oracle).mean()),
        "mean_gap": float((oracle - result.cmsr).mean()),
    }
