#!/usr/bin/env python3
"""Export a trained certifier to JSON for in-browser inference.

The point is a shareable link that runs the *real* certifier, not a mock-up.
Three components are exported and nothing is approximated:

* the LightGBM yield model, as flat arrays (the denominator that turns an
  absolute bound into a relative one);
* each dose's subgroup tree, together with the doubly-robust upper bound
  attached to every leaf - this is the certificate itself;
* the design layout: feature order, imputation medians, missing-indicator
  positions and category levels, so the browser builds byte-identical inputs.

The CATE learner is deliberately NOT exported. It never enters the certificate:
it only discovers the classes during fitting. The per-class estimate shown in
the page is the subgroup tree's own leaf value, which is the quantity the class
bound actually brackets.

``scripts/verify_web_model.py`` checks the exported artefact reproduces the
Python certifier field for field.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import joblib
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from crispn.config import NanoUreaEvidence   # noqa: E402
from crispn.data import schema as sch        # noqa: E402


def export_design(spec) -> dict:
    return {
        "numeric": list(spec.numeric),
        "categorical": list(spec.categorical),
        "missing_flags": list(spec.missing_flags),
        "categories": {k: list(v) for k, v in spec.categories.items()},
        "medians": {k: float(v) for k, v in spec.medians.items()},
        "names": list(spec.names),
        "width": int(spec.width),
    }


def export_gbm(booster) -> dict:
    """LightGBM booster as flat arrays.

    Internal nodes are indexed from 0; a child reference of ``-k-1`` points at
    leaf ``k``. Only numerical ``<=`` splits occur in this design matrix (every
    categorical is already one-hot encoded), and the matrix carries no NaNs
    because missing values are imputed to the training median and flagged by a
    separate indicator column, so no default-direction handling is needed.
    """
    dumped = booster.dump_model()
    trees = []
    for info in dumped["tree_info"]:
        feat: list[int] = []
        thr: list[float] = []
        left: list[int] = []
        right: list[int] = []
        leaf: list[float] = []

        def walk(node) -> int:
            if "leaf_value" in node:
                leaf.append(float(node["leaf_value"]))
                return -len(leaf)                 # leaf k -> -(k+1)
            if node.get("decision_type", "<=") != "<=":
                raise ValueError(
                    f"unsupported split type {node.get('decision_type')!r}; "
                    "the browser evaluator only implements numerical <= splits")
            i = len(feat)
            feat.append(int(node["split_feature"]))
            thr.append(float(node["threshold"]))
            left.append(0)
            right.append(0)
            left[i] = walk(node["left_child"])
            right[i] = walk(node["right_child"])
            return i

        root = walk(info["tree_structure"])
        trees.append({
            "f": feat,
            "t": [round(x, 10) for x in thr],
            "l": left, "r": right,
            "v": [round(x, 10) for x in leaf],
            "root": root,
        })
    return {"trees": trees}


def export_subgroup_tree(sg) -> dict:
    """sklearn tree plus the DR bound and class estimate attached to each leaf."""
    t = sg.tree_ if hasattr(sg, "tree_") else sg.tree.tree_
    return {
        "children_left": [int(x) for x in t.children_left],
        "children_right": [int(x) for x in t.children_right],
        "feature": [int(x) for x in t.feature],
        "threshold": [float(x) for x in t.threshold],
        "value": [float(v[0][0]) for v in t.value],
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="artifacts/crispn_model.joblib")
    ap.add_argument("--out", default="artifacts/web_model.json")
    a = ap.parse_args()

    bundle = joblib.load(a.model)
    cert = bundle["certifier"]

    doses = []
    for dose in sorted(cert.models_):
        m = cert.models_[dose]
        sg = m.subgroups
        bounds = {str(int(k)): float(v.upper) for k, v in sg.bounds.items()}
        counts = {str(int(k)): int(v.n) for k, v in sg.bounds.items()}
        doses.append({
            "dose": float(dose),
            "tree": export_subgroup_tree(sg.tree),
            "bounds": bounds,
            "leaf_n": counts,
            "alpha_family": float(m.alpha_family),
            "n_fit": int(m.n_fit),
            "n_cal": int(m.n_cal),
            "overlap": {k: float(v) for k, v in m.overlap.items()},
            "gap_error": float(m.gap_error),
            "rules": sg.rules(),
        })

    ev = NanoUreaEvidence()
    payload = {
        "format": 1,
        "design": export_design(cert.design_),
        "yield_design": export_design(cert.yield_design_),
        "yield_model": export_gbm(cert.yield_model_.booster_),
        "treatment_column": sch.TREATMENT,
        "doses": doses,
        "certification": {
            "tolerance": float(cert.cert.tolerance),
            "alpha": float(cert.cert.alpha),
            "evidence_backed_cap": float(cert.cert.evidence_backed_cap),
            "union_bound_tests": int(cert.n_tests_),
        },
        "nano": {
            "retained_75_ci": list(ev.retained_75_ci),
            "full_replacement_mean": float(ev.full_replacement_mean),
            "safe_retention_threshold": float(ev.safe_retention_threshold),
        },
        "provenance": bundle["provenance"],
        "ranges": bundle["ranges"],
    }

    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, separators=(",", ":"))
    out.write_text(text)
    print(f"wrote {out}  ({len(text)/1e6:.2f} MB)")
    print(f"  doses        : {[d['dose'] for d in doses]}")
    print(f"  yield trees  : {len(payload['yield_model']['trees'])}")
    print(f"  design width : {payload['design']['width']}"
          f" / yield {payload['yield_design']['width']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
