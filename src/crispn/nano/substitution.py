"""The nano-urea layer: a bounded scenario, never an estimate.

This is the module most likely to be misread, so its limits are stated first.

**CRISP-N does not estimate an effect of nano urea.** The survey data was
collected over 2016-2021; commercial nano urea was launched in 2021, so the
product is essentially absent from the records. Any number this module produces
about nano urea comes from the published trial literature, not from the model.

What the model *does* supply is the other half of the question. Every nano-urea
recommendation in circulation is really two claims bundled together:

    (a) cut the granular urea by some fraction, and
    (b) spray nano urea to make up the difference.

The trial evidence says the risk sits almost entirely in (a). A meta-analysis
of 318 paired observations found partial substitution reduced yield by 3.7% on
average, losses rising to roughly 20% at full replacement, with no detectable
penalty in arms that retained at least 75% of conventional nitrogen. In other
words nano urea is approximately harmless where the granular cut was safe
anyway, and cannot rescue a cut that was too deep.

So CRISP-N certifies (a) from data and treats (b) as a bounded sensitivity
parameter. The output is an interval, and the interval is wide on purpose.

Reading the output
------------------
``worst_case_rel_change``  certified loss plus the most pessimistic nano
                           contribution. This is the number to act on.
``best_case_rel_change``   the optimistic end, shown so the range is visible
                           rather than hidden behind a midpoint.

A field whose certified cut exceeds 25% is flagged ``experimental`` no matter
how good its statistics are, because no trial base exists at that depth.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from ..config import NanoUreaEvidence


@dataclass
class NanoScenario:
    """Maps a certified granular cut onto nano-urea substitution advice."""
    evidence: NanoUreaEvidence = None
    tolerance: float = 0.05

    def __post_init__(self):
        if self.evidence is None:
            self.evidence = NanoUreaEvidence()

    def nano_benefit_bounds(self, dose: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Plausible relative yield contribution of foliar nano urea, by the
        depth of the granular cut it is meant to compensate.

        Within the evidence-backed band the meta-analysis equivalence CI is
        used directly. Beyond it the bounds are widened toward the observed
        full-replacement penalty, because that is the only evidence available
        at those depths - and it is bad evidence for deep substitution.
        """
        dose = np.asarray(dose, float)
        ev = self.evidence
        retention = 1.0 - dose
        lo_ci, hi_ci = ev.retained_75_ci

        in_band = retention >= ev.safe_retention_threshold
        # Linear interpolation from the equivalence CI at 75% retention toward
        # the full-replacement mean at 0% retention.
        frac = np.clip((ev.safe_retention_threshold - retention)
                       / max(ev.safe_retention_threshold, 1e-9), 0.0, 1.0)
        lo = np.where(in_band, lo_ci, lo_ci + frac * (ev.full_replacement_mean - lo_ci))
        hi = np.where(in_band, hi_ci, hi_ci * (1.0 - frac))
        return lo, hi

    def advise(self, cmsr: np.ndarray, n_rate: np.ndarray,
               certified_rel_upper: np.ndarray | None = None) -> pd.DataFrame:
        """Per-field substitution advice.

        certified_rel_upper
            The certified upper bound on relative yield loss for the issued
            dose. When omitted the tolerance is used, which is the bound's
            guaranteed ceiling.
        """
        cmsr = np.asarray(cmsr, float)
        n_rate = np.asarray(n_rate, float)
        loss_ceiling = (np.full_like(cmsr, self.tolerance)
                        if certified_rel_upper is None
                        else np.asarray(certified_rel_upper, float))
        loss_ceiling = np.where(cmsr > 0, loss_ceiling, 0.0)

        lo, hi = self.nano_benefit_bounds(cmsr)
        lo = np.where(cmsr > 0, lo, 0.0)
        hi = np.where(cmsr > 0, hi, 0.0)

        ev = self.evidence
        tier = np.where(
            cmsr <= 0, "no_cut_certified",
            np.where(1.0 - cmsr >= ev.safe_retention_threshold,
                     "evidence_backed", "experimental"))

        return pd.DataFrame({
            "certified_cut": cmsr,
            "granular_n_retained_kg_ha": n_rate * (1.0 - cmsr),
            "granular_n_withdrawn_kg_ha": n_rate * cmsr,
            "certified_loss_ceiling": loss_ceiling,
            "nano_benefit_low": lo,
            "nano_benefit_high": hi,
            "worst_case_rel_change": -loss_ceiling + lo,
            "best_case_rel_change": -loss_ceiling + hi,
            "evidence_tier": tier,
            "nano_sprays_suggested": np.where(cmsr > 0, 2, 0),
        })

    def aggregate(self, advice: pd.DataFrame) -> dict:
        iss = advice["certified_cut"] > 0
        return {
            "share_with_cut": float(iss.mean()),
            "mean_cut_where_issued": float(advice.loc[iss, "certified_cut"].mean())
            if iss.any() else 0.0,
            "mean_n_withdrawn_kg_ha": float(
                advice["granular_n_withdrawn_kg_ha"].mean()),
            "share_evidence_backed": float(
                (advice["evidence_tier"] == "evidence_backed").mean()),
            "share_experimental": float(
                (advice["evidence_tier"] == "experimental").mean()),
            "mean_worst_case_rel_change": float(
                advice["worst_case_rel_change"].mean()),
        }
