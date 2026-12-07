"""Semi-synthetic rice-nitrogen benchmark with known ground truth.

Why this module exists
----------------------
Field-level causal effects are never observed, so *no* real dataset can tell
you whether a conformal certificate actually covers the truth. The standard
practice in the causal-ML literature is therefore to benchmark on data whose
response surface is known by construction. CRISP-N generates such data from an
agronomically standard Mitscherlich (exponential-plateau) nitrogen response:

    y(n) = ymax(x) * (1 - exp(-k(x) * (n + n0(x)))) + noise

* ``ymax(x)``  attainable yield, driven by variety, water and soil quality
* ``k(x)``     response curvature - small k = highly N-responsive field,
               large k = already on the plateau (the over-fertilised fields)
* ``n0(x)``    indigenous soil N supply in fertiliser-equivalent units

Because the functional form is known, the true yield loss of cutting applied N
by a fraction ``d`` is available in closed form for every field and every dose,
which yields exact PEHE, exact interval coverage and an exact
false-certification rate.

Treatment assignment is deliberately **confounded**: farmers with better soil
and more irrigation apply more nitrogen, which is precisely the non-random
assignment that makes predictive ML recover the wrong N response
(cf. Iatrou et al. 2026). Regions differ in both covariate distribution and
response curvature so that cross-region transfer is a genuine shift.

Calibration targets (mean relative yield loss of a pure granular cut), chosen
to bracket the trial evidence in Islam et al. 2026 and PAU 2024:
    d = 0.25  ->  ~1-3 %      (meta-analysis: no detectable loss at >=75% N retained)
    d = 0.50  ->  ~8-14 %     (PAU 2024 reported 13 % in rice at 50 % RDN + nano)
    d = 1.00  ->  ~30-45 %
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

REGIONS = (
    "Eastern-IGP", "Western-IGP", "Central-India",
    "Bangladesh-Delta", "Nepal-Terai", "Southern-India",
)
VARIETIES = ("hybrid", "improved", "local")


@dataclass(frozen=True)
class SyntheticSpec:
    n_fields: int = 31483   # matches the field count analysed by Coggins et al. 2025
    seed: int = 20261207
    noise_sd: float = 0.42          # t/ha measurement + husbandry noise
    farmer_report_bias_sd: float = 0.18   # extra noise on farmer-reported yields
    crop_cut_fraction: float = 0.30       # share measured by crop cut (low noise)
    hidden_confounding: float = 0.0
    """Strength with which latent farmer skill drives the N decision.

    0.0  -> conditional ignorability holds given the recorded covariates, so
            nominal conformal coverage is attainable and any shortfall is a
            fault of the method rather than of the data. This is the setting
            used to validate the certification machinery.
    >0   -> latent skill drives both yield and the N decision, so no adjustment
            set is sufficient. Sweeping this knob measures how fast
            certification degrades when unconfoundedness fails, which is the
            honest sensitivity analysis the survey design demands.
    """
    hidden_outcome_strength: float = 0.45
    """How strongly latent farmer skill raises attainable yield (t/ha per SD)."""


def _region_profile(rng: np.random.Generator, n_regions: int) -> pd.DataFrame:
    """Per-region hyper-parameters, so each region is a different environment."""
    return pd.DataFrame({
        "region": list(REGIONS)[:n_regions],
        "n_mean": rng.uniform(95, 185, n_regions),       # kg/ha applied N
        "n_sd": rng.uniform(22, 48, n_regions),
        "rain_mean": rng.uniform(620, 1550, n_regions),
        "oc_mean": rng.uniform(0.42, 1.25, n_regions),
        "ph_mean": rng.uniform(5.9, 8.1, n_regions),
        "k_center": rng.uniform(0.0135, 0.0225, n_regions),  # response curvature
        "ymax_center": rng.uniform(4.15, 6.75, n_regions),
    })


def generate(spec: SyntheticSpec = SyntheticSpec(),
             n_regions: int = len(REGIONS)) -> pd.DataFrame:
    rng = np.random.default_rng(spec.seed)
    n = spec.n_fields
    prof = _region_profile(rng, n_regions).set_index("region")

    region = rng.choice(prof.index.to_numpy(), size=n)
    p = prof.loc[region]

    # ---------------- covariates ----------------
    soil_oc = np.clip(rng.normal(p["oc_mean"].to_numpy(), 0.26, n), 0.08, 2.6)
    soil_ph = np.clip(rng.normal(p["ph_mean"].to_numpy(), 0.55, n), 4.4, 9.1)
    soil_sand = np.clip(rng.normal(36, 13, n), 5, 88)
    soil_clay = np.clip(rng.normal(31, 11, n), 4, 72)
    soil_cec = np.clip(rng.normal(16 + 6 * soil_oc, 4.0, n), 2, 48)
    rainfall = np.clip(rng.normal(p["rain_mean"].to_numpy(), 215, n), 180, 2900)
    variety = rng.choice(VARIETIES, size=n, p=(0.34, 0.50, 0.16))
    irrigation = np.clip(rng.poisson(np.where(rainfall < 900, 5.2, 2.6)), 0, 20)
    transplant_doy = np.clip(rng.normal(188, 17, n), 140, 250).round()
    field_size = np.clip(rng.lognormal(-0.75, 0.85, n), 0.04, 14.0)
    year = rng.choice([2016, 2017, 2018, 2019, 2020, 2021], size=n)

    # Indigenous soil N supply (fertiliser-equivalent kg/ha)
    n0 = np.clip(24 + 28 * soil_oc + 0.6 * soil_cec
                 + rng.normal(0, 7.5, n), 8, 130)
    soil_n_measured = n0 / 10.0 + rng.normal(0, 0.9, n)   # noisy proxy, as in surveys

    # Latent farmer skill / management quality: never recorded in a survey.
    u_skill = rng.normal(0.0, 1.0, n)

    # Attainable yield
    v_bonus = np.select(
        [variety == "hybrid", variety == "improved"], [0.78, 0.29], default=0.0)
    ymax = np.clip(
        p["ymax_center"].to_numpy() + v_bonus
        + 0.42 * soil_oc
        + 0.30 * np.tanh((rainfall - 900) / 420)
        + 0.055 * irrigation
        - 0.11 * np.abs(soil_ph - 6.9)
        + spec.hidden_outcome_strength * u_skill
        + rng.normal(0, 0.38, n),
        2.2, 9.5)

    # Response curvature: lower k = more N-responsive. Sandy, low-OC, low-CEC
    # soils stay responsive; rich soils plateau early.
    k = np.clip(
        p["k_center"].to_numpy()
        + 0.0042 * (soil_oc - 0.8)
        + 0.000085 * (soil_cec - 16)
        - 0.000042 * (soil_sand - 36)
        + np.where(variety == "hybrid", -0.0016, 0.0)
        + rng.normal(0, 0.0021, n),
        0.0075, 0.034)

    # ---------------- confounded treatment assignment ----------------
    # Farmers with better endowments apply MORE nitrogen, which is the positive
    # confounding that makes a naive high-N vs low-N comparison overstate the
    # value of nitrogen. Crucially the index below is built from *recorded*
    # covariates only, so the confounding is strong but adjustable. Latent skill
    # enters only through `hidden_confounding`.
    def z(v):
        v = np.asarray(v, dtype=float)
        return (v - v.mean()) / (v.std() + 1e-9)

    propensity_index = (
        0.62 * z(soil_oc)
        + 0.38 * z(irrigation)
        + 0.34 * z(soil_cec)
        + 0.26 * z(rainfall)
        + 0.30 * np.where(variety == "hybrid", 1.0, 0.0)
        - 0.24 * z(np.log(field_size))
        - 0.14 * z(np.abs(soil_ph - 6.9))
        + spec.hidden_confounding * u_skill
    )
    n_rate = np.clip(
        p["n_mean"].to_numpy()
        + p["n_sd"].to_numpy() * (0.62 * propensity_index + rng.normal(0, 0.80, n)),
        12, 360)

    n_splits = np.clip(rng.poisson(2.1, n), 1, 5)
    share_basal = np.clip(rng.beta(2.2, 3.1, n), 0.05, 0.95)
    n_basal = n_rate * share_basal
    n_till = (n_rate - n_basal) * np.clip(rng.beta(3.0, 1.9, n), 0.1, 1.0)

    # ---------------- outcome ----------------
    def response(n_applied: np.ndarray) -> np.ndarray:
        return ymax * (1.0 - np.exp(-k * (np.clip(n_applied, 0, None) + n0)))

    # Small agronomic bonus for splitting N (timing effect, not a dose effect)
    split_bonus = 0.055 * (n_splits - 1)
    structural = response(n_rate) + split_bonus

    is_crop_cut = rng.random(n) < spec.crop_cut_fraction
    noise = rng.normal(0, spec.noise_sd, n)
    report_noise = np.where(is_crop_cut, 0.0,
                            rng.normal(0, spec.farmer_report_bias_sd, n))
    y = np.clip(structural + noise + report_noise, 0.25, None)

    df = pd.DataFrame({
        "field_id": np.arange(n),
        "region": region,
        "year": year,
        "variety_type": variety,
        "yield_t_ha": y,
        "n_rate_kg_ha": n_rate,
        "n_at_planting_kg_ha": n_basal,
        "n_at_tillering_kg_ha": n_till,
        "n_splits": n_splits,
        "p_rate_kg_ha": np.clip(rng.normal(52, 20, n), 0, 160),
        "k_rate_kg_ha": np.clip(rng.normal(38, 21, n), 0, 170),
        "zn_applied": (rng.random(n) < 0.33).astype(int),
        "irrigation_count": irrigation,
        "transplanting_doy": transplant_doy,
        "rainfall_mm": rainfall,
        "soil_ph": soil_ph,
        "soil_oc": soil_oc,
        "soil_sand": soil_sand,
        "soil_clay": soil_clay,
        "soil_cec": soil_cec,
        "soil_n": soil_n_measured,
        "field_size_ha": field_size,
        # ---- oracle columns, prefixed so they can never leak into features ----
        "_oracle_ymax": ymax,
        "_oracle_k": k,
        "_oracle_n0": n0,
        "_oracle_structural": structural,
        "_oracle_u_skill": u_skill,
        "_oracle_crop_cut": is_crop_cut.astype(int),
    })
    return df


def _response(df: pd.DataFrame, n_applied: np.ndarray) -> np.ndarray:
    ymax = df["_oracle_ymax"].to_numpy()
    k = df["_oracle_k"].to_numpy()
    n0 = df["_oracle_n0"].to_numpy()
    return ymax * (1.0 - np.exp(-k * (np.clip(n_applied, 0, None) + n0)))


def true_loss(df: pd.DataFrame, dose: float,
              baseline: str = "own") -> np.ndarray:
    """Exact yield loss in t/ha (positive = loss) from cutting nitrogen.

    baseline="own"
        Deployment semantics: the field currently applies ``n_rate_kg_ha`` and
        is asked to cut by ``dose``. This is the quantity a farmer-facing
        certificate is actually claiming.
    baseline="reference"
        Estimation semantics: the contrast that ``build_contrast`` identifies,
        namely the stratum reference rate ``n_ref`` versus
        ``(1 - dose) * n_ref``. Use this to score a CATE estimator, because it
        is the estimand the estimator is targeting.

    The two coincide for fields sitting at the reference rate. For fields above
    it the "own" loss is *smaller* (they are further along the plateau), so a
    certificate transferred from the reference contrast errs on the safe side.
    """
    if baseline == "reference":
        if "n_ref" not in df:
            raise KeyError("baseline='reference' needs the 'n_ref' column "
                           "produced by build_contrast()")
        base = df["n_ref"].to_numpy()
    elif baseline == "own":
        base = df["n_rate_kg_ha"].to_numpy()
    else:
        raise ValueError("baseline must be 'own' or 'reference'")
    return _response(df, base) - _response(df, base * (1.0 - dose))


def true_relative_loss(df: pd.DataFrame, dose: float,
                       baseline: str = "own") -> np.ndarray:
    """Ground-truth loss as a fraction of the yield at the chosen baseline."""
    base = (df["n_ref"].to_numpy() if baseline == "reference"
            else df["n_rate_kg_ha"].to_numpy())
    return true_loss(df, dose, baseline) / np.clip(_response(df, base), 1e-6, None)


def true_cmsr(df: pd.DataFrame, dose_grid, tolerance: float) -> np.ndarray:
    """Ground-truth Certified Maximum Safe Reduction: the largest dose on the
    grid whose true relative loss stays within `tolerance` (monotone)."""
    out = np.zeros(len(df))
    for d in sorted(dose_grid):
        ok = true_relative_loss(df, d) <= tolerance
        out = np.where(ok & (out >= max([x for x in sorted(dose_grid) if x < d],
                                        default=0.0) - 1e-12), d, out)
    return out


def calibration_report(df: pd.DataFrame) -> pd.DataFrame:
    """Mean true relative loss per dose - compare against the trial literature."""
    rows = []
    for d in (0.10, 0.25, 0.50, 0.75, 1.00):
        rl = true_relative_loss(df, d)
        rows.append({
            "dose": d,
            "mean_rel_loss_pct": 100 * rl.mean(),
            "p10_pct": 100 * np.quantile(rl, 0.10),
            "p90_pct": 100 * np.quantile(rl, 0.90),
            "share_within_5pct": (rl <= 0.05).mean(),
        })
    return pd.DataFrame(rows)
