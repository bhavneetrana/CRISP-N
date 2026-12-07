"""Canonical variable schema and tolerant column resolution.

The CIMMYT rice NUE survey has been released in several versions whose column
names differ in case, separators and abbreviation. Rather than hard-coding one
release, CRISP-N declares the *canonical* variables it needs and resolves them
against whatever file is supplied, reporting exactly what it matched. This keeps
the pipeline reproducible across dataset versions and makes schema drift an
explicit, logged event instead of a silent failure.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass


@dataclass(frozen=True)
class Variable:
    name: str
    role: str          # outcome | treatment | confounder | effect_modifier | strata | id
    aliases: tuple[str, ...]
    required: bool = False
    kind: str = "numeric"   # numeric | categorical
    description: str = ""


SCHEMA: tuple[Variable, ...] = (
    Variable(
        "yield_t_ha", "outcome",
        ("yield", "grain_yield", "yield_tha", "yield_t_ha", "gy", "yield_kg_ha",
         "grainyield", "rice_yield", "yld"),
        required=True,
        description="Rice grain yield (t/ha). kg/ha is auto-converted.",
    ),
    Variable(
        "n_rate_kg_ha", "treatment",
        ("n_rate", "total_n", "n_total", "nitrogen", "n_kg_ha", "n_applied",
         "totaln", "n_rate_kg_ha", "nitrogen_kg_ha", "n_dose"),
        required=True,
        description="Total applied nitrogen (kg/ha) - the treatment variable.",
    ),
    Variable(
        "region", "strata",
        ("region", "domain", "zone", "state", "agro_region", "region_name",
         "district", "site"),
        required=True, kind="categorical",
        description="Geographic stratum used for stratification and transfer tests.",
    ),
    Variable(
        "variety_type", "strata",
        ("variety_type", "variety", "var_type", "cultivar_type", "varietytype",
         "variety_group", "seed_type"),
        kind="categorical",
        description="Hybrid / improved / local variety class.",
    ),
    Variable(
        "n_at_planting_kg_ha", "treatment_component",
        ("n_basal", "n_at_planting", "n_planting", "basal_n", "n_basal_kg_ha"),
        description="N applied at/just before transplanting.",
    ),
    Variable(
        "n_at_tillering_kg_ha", "treatment_component",
        ("n_tillering", "n_at_tillering", "tillering_n", "n_topdress1"),
        description="N applied at tillering (first top-dressing).",
    ),
    Variable(
        "n_splits", "confounder",
        ("n_splits", "splits", "n_split", "num_splits", "nsplit",
         "number_of_splits"),
        description="Number of N split applications.",
    ),
    Variable("p_rate_kg_ha", "confounder",
             ("p_rate", "p2o5", "phosphorus", "p_kg_ha", "total_p")),
    Variable("k_rate_kg_ha", "confounder",
             ("k_rate", "k2o", "potassium", "k_kg_ha", "total_k")),
    Variable("zn_applied", "confounder",
             ("zn", "zinc", "zn_applied", "zn_kg_ha")),
    Variable("irrigation_count", "confounder",
             ("irrigation", "irrigation_count", "n_irrigation", "num_irrigation",
              "irrig_number", "irrigations")),
    Variable("transplanting_doy", "confounder",
             ("transplanting_date", "tpdate", "transplant_doy", "sowing_doy",
              "transplanting_doy", "tp_doy", "sowing_date"),
             description="Transplanting date as day-of-year."),
    Variable("rainfall_mm", "confounder",
             ("rainfall", "precip", "chirps", "rain_mm", "rainfall_mm",
              "seasonal_rainfall", "total_rainfall")),
    Variable("soil_ph", "confounder", ("ph", "soil_ph", "phh2o", "ph_h2o")),
    Variable("soil_oc", "confounder",
             ("soc", "organic_carbon", "soil_oc", "oc", "orgc")),
    Variable("soil_sand", "confounder", ("sand", "soil_sand", "sand_pct")),
    Variable("soil_clay", "confounder", ("clay", "soil_clay", "clay_pct")),
    Variable("soil_cec", "confounder", ("cec", "soil_cec")),
    Variable("soil_n", "confounder", ("soil_n", "nitrogen_soil", "total_soil_n")),
    Variable("field_size_ha", "confounder",
             ("field_size", "plot_size", "area_ha", "field_size_ha", "area")),
    Variable("year", "strata", ("year", "season_year", "harvest_year", "yr"),
             kind="categorical"),
    Variable("field_id", "id",
             ("id", "field_id", "plot_id", "hhid", "farmer_id", "uid", "index")),
)

BY_NAME = {v.name: v for v in SCHEMA}
OUTCOME = "yield_t_ha"
TREATMENT = "n_rate_kg_ha"
REGION = "region"

#: Columns that are deterministic functions of the applied nitrogen dose.
#: Conditioning on any of these would make the dose contrast a deterministic
#: function of the covariates, collapse the propensity score onto {0, 1} and
#: destroy overlap. They are excluded from every design matrix.
TREATMENT_DERIVED: tuple[str, ...] = (
    "n_rate_kg_ha",
    "n_at_planting_kg_ha",
    "n_at_tillering_kg_ha",
    "n_ref",
)


def normalise(col: str) -> str:
    """Lowercase, strip accents/punctuation so 'N rate (kg/ha)' -> 'n_rate_kg_ha'."""
    s = unicodedata.normalize("NFKD", str(col)).encode("ascii", "ignore").decode()
    s = s.lower().strip()
    s = re.sub(r"[^a-z0-9]+", "_", s)
    return s.strip("_")


def _score(norm_col: str, alias: str) -> int:
    """Higher is better. Exact > prefix/suffix > substring. 0 means no match."""
    if norm_col == alias:
        return 100
    if norm_col.startswith(alias + "_") or norm_col.endswith("_" + alias):
        return 70
    if alias in norm_col:
        return 40 - abs(len(norm_col) - len(alias))
    return 0


def resolve_columns(columns) -> tuple[dict[str, str], list[str]]:
    """Map canonical name -> actual column. Returns (mapping, unmatched_required)."""
    norm = {normalise(c): c for c in columns}
    mapping: dict[str, str] = {}
    taken: set[str] = set()

    for var in SCHEMA:
        best, best_score = None, 0
        for nc, original in norm.items():
            if original in taken:
                continue
            for alias in var.aliases:
                sc = _score(nc, normalise(alias))
                if sc > best_score:
                    best, best_score = original, sc
        if best is not None and best_score >= 40:
            mapping[var.name] = best
            taken.add(best)

    missing = [v.name for v in SCHEMA if v.required and v.name not in mapping]
    return mapping, missing


def confounders(available: set[str]) -> list[str]:
    """Pre-treatment adjustment set, with every dose-derived column removed."""
    return [v.name for v in SCHEMA
            if v.role == "confounder"
            and v.name in available
            and v.name not in TREATMENT_DERIVED]


def effect_modifiers(available: set[str]) -> list[str]:
    """Variables allowed to modify the effect of an N cut.

    Deliberately a *subset* of the confounders: soil supply, water, variety and
    the field's own N level are plausible biological moderators, whereas e.g.
    field size is a selection variable only.
    """
    preferred = [
        "soil_n", "soil_oc", "soil_ph", "soil_sand", "soil_clay", "soil_cec",
        "rainfall_mm", "irrigation_count", "n_splits", "transplanting_doy",
        "p_rate_kg_ha", "k_rate_kg_ha",
    ]
    return [c for c in preferred
            if c in available and c not in TREATMENT_DERIVED]
