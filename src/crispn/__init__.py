"""CRISP-N — Certified Maximum Safe Reduction of granular urea in rice.

Certifies, for a class of rice fields, the largest fraction of granular urea
that can be withdrawn while a simultaneously valid upper bound on the resulting
yield loss stays inside an agronomic tolerance — or abstains.

    from crispn.data.loader import load
    from crispn.certify.cmsr import CMSRCertifier

    res  = load("synthetic")
    cert = CMSRCertifier(learner="dragonnet").fit(
        res.frame, res.confounders, ["region", "variety_type", "year"])
    out  = cert.certify(res.frame)
    print(out.frontier_distribution())

See docs/METHODOLOGY.md for the derivation and docs/RESULTS.md for measured
coverage. A certificate is a statement about a class of fields at a stated
confidence level, not a guarantee about any single harvest.
"""
from __future__ import annotations

__version__ = "1.0.0"

__all__ = [
    "__version__",
    "CertificationConfig",
    "ContrastConfig",
    "NanoUreaEvidence",
    "RunConfig",
    "DEFAULT_RUN",
]

from .config import (
    DEFAULT_RUN,
    CertificationConfig,
    ContrastConfig,
    NanoUreaEvidence,
    RunConfig,
)
