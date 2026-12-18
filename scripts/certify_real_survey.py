"""Apply the revised certifier to the real CIMMYT survey.

    1. put NUE_survey_dataset.csv in data/raw/
    2. python scripts/certify_real_survey.py

Writes results/real/revised_classes.csv (one row per class: the rule that
defines it, its size, the loss estimated for every cut, the certified cut) and
results/real/revised_summary.json.

A survey holds no counterfactual yields, so the error rate CANNOT be measured
here. Report these numbers as what the method recommends, not as evidence that
the recommendations are right. --allow-synthetic is a dry run only.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from crispn.certify.shift_certifier import (  # noqa: E402
    ShiftCertConfig,
    ShiftCertifier,
    covariate_groups,
)
from crispn.data import schema as sch  # noqa: E402
from crispn.data.loader import load  # noqa: E402
from crispn.data.preprocess import DesignSpec  # noqa: E402
from crispn.data.synthetic import SyntheticSpec  # noqa: E402


def leaf_rules(tree, names):
    """Plain-language path to every leaf of the class tree."""
    t, out = tree.tree_, {}

    def walk(node, path):
        if t.children_left[node] == -1:
            out[node] = " and ".join(path) or "all fields"
            return
        name, cut = names[t.feature[node]], t.threshold[node]
        if "=" in name:
            col, level = name.split("=", 1)
            lo, hi = f"{col} is not {level}", f"{col} is {level}"
        else:
            lo, hi = f"{name} <= {cut:.2f}", f"{name} > {cut:.2f}"
        walk(t.children_left[node], path + [lo])
        walk(t.children_right[node], path + [hi])

    walk(0, [])
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--allow-synthetic", action="store_true")
    ap.add_argument("--tolerance", type=float, default=0.05)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--guard", type=float, default=2.0,
                    help="hidden-bias guard multiplier k for the guarded column")
    ap.add_argument("--outdir", type=Path, default=ROOT / "results" / "real")
    a = ap.parse_args()

    if a.allow_synthetic:
        res = load("synthetic", spec=SyntheticSpec(n_fields=12000))
    else:
        res = load("real")
    df = res.frame.dropna(subset=[sch.TREATMENT, sch.OUTCOME]).reset_index(drop=True)
    cats = [c for c in ("region", "variety_type", "year") if c in df.columns]
    spec = DesignSpec.fit(df, res.confounders, cats)
    keep = [i for i, c in enumerate(spec.names)
            if not c.startswith("year") and "__other__" not in c
            and "__missing" not in c]
    names = [spec.names[i] for i in keep]
    X = spec.transform(df)
    n = df[sch.TREATMENT].to_numpy(float)
    y = df[sch.OUTCOME].to_numpy(float)

    cfg = ShiftCertConfig(tolerance=a.tolerance, seed=a.seed)
    c = ShiftCertifier(cfg).fit(X, n, y, X[:, keep], names)
    c.benchmark_bias(X, n, y, covariate_groups(spec.names), X[:, keep])
    table = c.certify_classes()
    guarded = c.certify_classes(guard=a.guard)
    rules = leaf_rules(c.tree_, names)
    g = c.assign(X[:, keep])
    level = 1 - cfg.alpha / len(c.classes_)
    rows = []
    for k in c.classes_:
        m = g == k
        row = {"source": res.source, "class": rules[int(k)],
               "fields": int(m.sum()), "share": round(float(m.mean()), 4),
               "mean_n_kg_ha": round(float(n[m].mean()), 1),
               "mean_yield_t_ha": round(float(y[m].mean()), 2),
               "certified_cut": table[int(k)],
               f"certified_cut_guard_{a.guard:g}": guarded[int(k)]}
        yb = y[m].mean()
        for d in cfg.doses:
            mean, se, dfree = c.cells_[k, d]
            if not np.isfinite(mean):      # refused by the overlap gate
                row[f"loss_pct_at_{d:g}"] = row[f"upper_pct_at_{d:g}"] = "refused"
                continue
            row[f"loss_pct_at_{d:g}"] = round(100 * (mean / yb + a.tolerance), 2)
            row[f"upper_pct_at_{d:g}"] = round(
                100 * ((mean + stats.t.ppf(level, dfree) * se) / yb
                       + a.tolerance), 2)
        rows.append(row)
    out = pd.DataFrame(rows).sort_values("certified_cut", ascending=False)
    cut = np.array([table[int(k)] for k in g])
    cut_g = np.array([guarded[int(k)] for k in g])
    summary = {"source": res.source, "fields": int(len(df)),
               "classes": int(len(c.classes_)), "tolerance": a.tolerance,
               "share_certified": float((cut > 0).mean()),
               "mean_cut": float(cut.mean()),
               "mean_n_kg_ha": float(n.mean()),
               "n_released_kg_ha": float((cut * n).mean()),
               "guard": a.guard, "benchmarked_drivers": c.drivers_,
               "share_certified_guarded": float((cut_g > 0).mean()),
               "n_released_guarded_kg_ha": float((cut_g * n).mean()),
               "ratio_max_by_dose": {str(d): float(v.max())
                                     for d, v in c.ratio_cal_.items()}}
    a.outdir.mkdir(parents=True, exist_ok=True)
    tag = "" if res.source == "real" else "DRYRUN_"
    out.to_csv(a.outdir / f"{tag}revised_classes.csv", index=False)
    (a.outdir / f"{tag}revised_summary.json").write_text(json.dumps(summary, indent=2))
    print(out.iloc[:, :7].to_string(index=False))
    print(json.dumps(summary, indent=2))
    if res.source != "real":
        print("DRY RUN on generated data. Do not report these as survey results.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
