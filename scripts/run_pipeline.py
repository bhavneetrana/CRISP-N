#!/usr/bin/env python3
"""CRISP-N command line entry point."""
from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from crispn.config import ARTIFACTS  # noqa: E402
from crispn.pipeline import PipelineOptions, run  # noqa: E402


def main() -> int:
    p = argparse.ArgumentParser(description="Run the CRISP-N pipeline.")
    p.add_argument("--data", default="auto", choices=["auto", "real", "synthetic"],
                   help="auto uses data/raw/*.csv when present")
    p.add_argument("--learner", default="dragonnet")
    p.add_argument("--focal-dose", type=float, default=0.25)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--n-fields", type=int, default=None,
                   help="synthetic only: number of fields to generate")
    p.add_argument("--quick", action="store_true",
                   help="small run for smoke testing")
    p.add_argument("--no-transfer", action="store_true")
    p.add_argument("--no-learner-comparison", action="store_true")
    p.add_argument("--outdir", default=str(ARTIFACTS))
    a = p.parse_args()

    logging.basicConfig(level=logging.INFO,
                        format="%(asctime)s  %(levelname)-7s %(message)s",
                        datefmt="%H:%M:%S")

    rep = run(PipelineOptions(
        prefer=a.data, learner=a.learner, focal_dose=a.focal_dose, seed=a.seed,
        n_fields=a.n_fields, quick=a.quick,
        leave_one_region_out=not a.no_transfer,
        compare_learners=not a.no_learner_comparison,
        outdir=Path(a.outdir),
    ))
    print(f"\ndone in {rep['runtime_seconds']}s -> {a.outdir}")
    if "false_certification" in rep:
        fc = rep["false_certification"]
        share = fc["share_certified"]
        if fc["n_certified"] == 0:
            print(f"certified {share:.1%} of fields — the bounds were wider than the "
                  "tolerance everywhere, so nothing was certified. At small sample "
                  "sizes this is the expected, correct behaviour.")
        else:
            print(f"certified {share:.1%} of fields | "
                  f"class-level false certification {fc['class_fcr']:.1%}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
