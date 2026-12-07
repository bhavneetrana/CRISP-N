#!/usr/bin/env python3
"""Fit a CRISP-N certifier and persist it for serving.

The bundle holds the certifier (dose ladder, subgroup trees, bounds, conformal
calibration), the design layout and enough provenance that a served certificate
can state which data and which configuration produced it. A certificate without
that provenance is not auditable, so the API refuses to start without it.
"""
from __future__ import annotations

import argparse
import json
import logging
import sys
import time
from pathlib import Path

import joblib

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from crispn.certify.cmsr import CMSRCertifier          # noqa: E402
from crispn.config import ARTIFACTS, CertificationConfig  # noqa: E402
from crispn.data import schema as sch                   # noqa: E402
from crispn.data.loader import load                     # noqa: E402
from crispn.data.synthetic import SyntheticSpec         # noqa: E402

CATEGORICAL = ["region", "variety_type", "year"]


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--data", default="auto", choices=["auto", "real", "synthetic"])
    p.add_argument("--learner", default="dragonnet")
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--n-fields", type=int, default=None)
    p.add_argument("--tolerance", type=float, default=0.05)
    p.add_argument("--alpha", type=float, default=0.10)
    p.add_argument("--out", default=str(ARTIFACTS / "crispn_model.joblib"))
    a = p.parse_args()

    logging.basicConfig(level=logging.INFO,
                        format="%(asctime)s  %(levelname)-7s %(message)s",
                        datefmt="%H:%M:%S")
    log = logging.getLogger("train")

    spec = SyntheticSpec(**({"n_fields": a.n_fields} if a.n_fields else {}))
    res = load(a.data, spec=spec)
    log.info("data\n%s", res.describe())

    cert_cfg = CertificationConfig(tolerance=a.tolerance, alpha=a.alpha)
    t0 = time.time()
    cert = CMSRCertifier(learner=a.learner, cert=cert_cfg, seed=a.seed).fit(
        res.frame, res.confounders, CATEGORICAL)
    log.info("fitted %d doses in %.0fs", len(cert.models_), time.time() - t0)

    df = res.frame
    bundle = {
        "certifier": cert,
        "categorical": CATEGORICAL,
        "numeric": res.confounders,
        "provenance": {
            "data_source": res.source,
            "data_path": str(res.path) if res.path else None,
            "rows": int(len(df)),
            "regions": sorted(df[sch.REGION].dropna().astype(str).unique()),
            "varieties": sorted(df["variety_type"].dropna().astype(str).unique())
            if "variety_type" in df else [],
            "years": sorted(int(y) for y in df["year"].dropna().unique())
            if "year" in df else [],
            "learner": a.learner,
            "seed": a.seed,
            "tolerance": a.tolerance,
            "alpha": a.alpha,
            "union_bound_tests": int(cert.n_tests_),
            "dose_grid": list(cert.cert.dose_grid),
            "trained_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "notes": res.notes,
        },
        # Feature ranges, so the API can tell an out-of-range input from a
        # plausible one instead of silently extrapolating.
        "ranges": {
            c: {"min": float(df[c].quantile(0.01)),
                "max": float(df[c].quantile(0.99)),
                "median": float(df[c].median())}
            for c in res.confounders + [sch.TREATMENT] if c in df
        },
        "diagnostics": cert.diagnostics_frame().to_dict("records"),
    }

    outp = Path(a.out)
    outp.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, outp, compress=3)
    (outp.parent / "provenance.json").write_text(
        json.dumps(bundle["provenance"], indent=2, default=str))
    log.info("saved bundle -> %s (%.1f MB)", outp, outp.stat().st_size / 1e6)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
