"""Central configuration for CRISP-N.

All scientific constants used by the certification logic live here so that a
reviewer can audit every number in one place.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_RAW = PROJECT_ROOT / "data" / "raw"
DATA_SAMPLES = PROJECT_ROOT / "data" / "samples"
ARTIFACTS = PROJECT_ROOT / "artifacts"

# Candidate file names for the CIMMYT rice NUE survey (v1/v2/v3 releases).
CIMMYT_CANDIDATES = (
    "NUE_survey_dataset.csv",
    "NUE_survey_dataset_v2.csv",
    "NUE_survey_dataset_v3.csv",
)


@dataclass(frozen=True)
class CertificationConfig:
    """Parameters of the certification decision rule.

    tolerance
        Maximum *relative* yield loss that still counts as "safe". 0.05 mirrors
        the +/-5% equivalence margin used in the nano-urea meta-analysis
        (Islam et al. 2026), so a certificate is directly comparable with the
        agronomic trial literature.
    alpha
        Target miscoverage of the conformal intervals (0.10 -> 90% intervals).
    dose_grid
        Relative granular-urea reductions that are tested, in increasing order.
    union_bound
        If True the per-dose level is alpha / len(dose_grid) (Bonferroni), so
        the *whole frontier* holds simultaneously at level alpha rather than
        each dose separately.
    monotone
        If True a field is only certified at dose d when every smaller dose is
        also certified, which makes CMSR a well-defined frontier.
    evidence_backed_cap
        Doses above this are flagged "experimental": the meta-analysis found no
        detectable yield loss only for arms retaining >=75% of conventional N.
    """

    tolerance: float = 0.05
    alpha: float = 0.10
    dose_grid: tuple[float, ...] = (0.10, 0.20, 0.25, 0.30, 0.40, 0.50)
    union_bound: bool = True
    monotone: bool = True
    evidence_backed_cap: float = 0.25

    @property
    def per_dose_alpha(self) -> float:
        if self.union_bound:
            return self.alpha / len(self.dose_grid)
        return self.alpha


@dataclass(frozen=True)
class ContrastConfig:
    """How a continuous N rate is turned into a binary dose contrast.

    Fields are stratified by region x variety-type, the reference N rate is a
    high quantile within the stratum, and the "reduced" arm is a window around
    (1 - d) * reference. Fields in neither arm are dropped for that dose.
    """

    reference_quantile: float = 0.60
    window: float = 0.10          # half-band width as a fraction of n_ref
    min_band_kg: float = 8.0      # absolute floor on the half-band (kg N/ha)
    min_stratum_size: int = 40
    min_arm_size: int = 25        # per-arm minimum for a stratum to contribute
    trim_propensity: float = 0.02


@dataclass(frozen=True)
class NanoUreaEvidence:
    """Effect sizes digitised from Islam et al. 2026 (meta-analysis, 318 paired
    observations, 20 experiments) and PAU 2024 / Frontiers 2026 field trials.

    These are used ONLY as a bounded sensitivity layer. CRISP-N never estimates
    a nano-urea effect from the survey data, because the surveys predate the
    product's commercial launch.
    """

    partial_substitution_mean: float = -0.037      # -3.7% mean yield change
    prediction_interval: tuple[float, float] = (-0.24, 0.22)
    full_replacement_mean: float = -0.20           # ~-20% at 100% replacement
    retained_75_mean: float = 0.012                # +1.2% when >=75% N retained
    retained_75_ci: tuple[float, float] = (-0.029, 0.054)
    safe_retention_threshold: float = 0.75


@dataclass(frozen=True)
class RunConfig:
    seed: int = 20261207
    n_folds: int = 5
    calibration_fraction: float = 0.30
    learners: tuple[str, ...] = (
        "dragonnet", "causal_forest", "dr_lgbm", "xgb_difference")
    certification: CertificationConfig = field(default_factory=CertificationConfig)
    contrast: ContrastConfig = field(default_factory=ContrastConfig)
    nano: NanoUreaEvidence = field(default_factory=NanoUreaEvidence)


DEFAULT_RUN = RunConfig()
