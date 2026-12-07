#!/usr/bin/env python3
"""Check the exported web model reproduces the Python certifier exactly.

The browser page is only worth publishing if it is the same certifier, so this
re-implements the exported format's inference path in plain Python - no pandas,
no sklearn, no LightGBM - and compares it field by field against the real
`CMSRCertifier.certify`. Any divergence in CMSR is a hard failure. The yield denominator is allowed
1e-4 t/ha - a tenth of a gram per hectare, far below the precision of the
quantity itself - because exported thresholds are rounded for file size.

This same algorithm is what `app.js` implements in the published page, so a pass
here is the evidence that the link serves real certificates.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from crispn.data import schema as sch      # noqa: E402
from crispn.data.loader import load        # noqa: E402


# ----------------------------------------------------------- pure-python side
def build_vector(spec: dict, row: dict) -> list[float]:
    out: list[float] = []
    for c in spec["numeric"]:
        v = row.get(c, None)
        missing = v is None or (isinstance(v, float) and math.isnan(v))
        out.append(float(spec["medians"].get(c, 0.0)) if missing else float(v))
        if c in spec["missing_flags"]:
            out.append(1.0 if missing else 0.0)
    for c in spec["categorical"]:
        raw = row.get(c, None)
        val = "NA" if raw is None else str(raw)
        known = spec["categories"][c]
        for lvl in known:
            out.append(1.0 if val == lvl else 0.0)
        out.append(0.0 if val in known else 1.0)
    return out


def gbm_predict(model: dict, x: list[float]) -> float:
    total = 0.0
    for tree in model["trees"]:
        node = tree["root"]
        while node >= 0:
            node = (tree["l"][node] if x[tree["f"][node]] <= tree["t"][node]
                    else tree["r"][node])
        total += tree["v"][-node - 1]
    return total


def tree_leaf(tree: dict, x: list[float]) -> int:
    node = 0
    while tree["children_left"][node] != -1:
        node = (tree["children_left"][node]
                if x[tree["feature"][node]] <= tree["threshold"][node]
                else tree["children_right"][node])
    return node


def certify_js_equivalent(payload: dict, row: dict) -> dict:
    xq = build_vector(payload["yield_design"], row)
    y_base = max(gbm_predict(payload["yield_model"], xq), 0.3)
    x = build_vector(payload["design"], row)

    tol = payload["certification"]["tolerance"]
    cap = payload["certification"]["evidence_backed_cap"]

    running = -math.inf
    ladder = []
    cmsr = 0.0
    for d in payload["doses"]:
        leaf = tree_leaf(d["tree"], x)
        up = d["bounds"].get(str(leaf), math.inf)
        running = up if running == -math.inf else max(running, up)
        rel = running / y_base if math.isfinite(running) else math.inf
        ok = rel <= tol
        if ok:
            cmsr = d["dose"]
        ladder.append({"dose": d["dose"], "upper": running, "rel": rel,
                       "certified": ok,
                       "class_estimate": d["tree"]["value"][leaf],
                       "leaf": leaf})

    abstain = all(not math.isfinite(r["upper"]) for r in ladder)
    tier = ("abstain" if abstain else
            "none" if cmsr <= 0 else
            "evidence-backed" if cmsr <= cap else "experimental")
    return {"cmsr": cmsr, "y_base": y_base, "ladder": ladder,
            "tier": tier, "abstain": abstain}


# --------------------------------------------------------------------- driver
def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="artifacts/crispn_model.joblib")
    ap.add_argument("--web", default="artifacts/web_model.json")
    ap.add_argument("--n", type=int, default=400)
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()

    payload = json.loads(Path(a.web).read_text())
    bundle = joblib.load(a.model)
    cert = bundle["certifier"]

    res = load("synthetic")
    rng = np.random.default_rng(a.seed)
    sample = res.frame.sample(a.n, random_state=a.seed).reset_index(drop=True)

    # Blank out a random subset of measurements so the missing-indicator path
    # is exercised rather than assumed.
    cols = list(bundle["numeric"])
    for c in cols:
        mask = rng.random(len(sample)) < 0.25
        sample.loc[mask, c] = np.nan

    truth = cert.certify(sample)

    bad_cmsr = 0
    max_y_err = 0.0
    max_rel_err = 0.0
    for i in range(len(sample)):
        row = {c: (None if pd.isna(sample.at[i, c]) else sample.at[i, c])
               for c in cols}
        row["region"] = sample.at[i, "region"]
        row["variety_type"] = sample.at[i, "variety_type"]
        row["year"] = sample.at[i, "year"]
        row[sch.TREATMENT] = float(sample.at[i, sch.TREATMENT])

        got = certify_js_equivalent(payload, row)
        if abs(got["cmsr"] - float(truth.cmsr[i])) > 1e-12:
            bad_cmsr += 1
            if bad_cmsr <= 3:
                print(f"  mismatch row {i}: web={got['cmsr']} "
                      f"python={truth.cmsr[i]}")
        max_y_err = max(max_y_err, abs(got["y_base"] - float(truth.y_base[i])))
        for j, r in enumerate(got["ladder"]):
            t = truth.rel_upper[i, j]
            if math.isfinite(r["rel"]) and np.isfinite(t):
                max_rel_err = max(max_rel_err, abs(r["rel"] - float(t)))

    print(f"fields compared        : {len(sample)}")
    print(f"CMSR mismatches        : {bad_cmsr}")
    print(f"max yield-denominator  : {max_y_err:.3e} t/ha")
    print(f"max relative-bound err : {max_rel_err:.3e}")

    ok = bad_cmsr == 0 and max_y_err < 1e-4 and max_rel_err < 1e-5
    print("PARITY OK" if ok else "PARITY FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
