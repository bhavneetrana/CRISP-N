"""The schema layer is where silent data bugs enter, so it is tested hardest."""
import pandas as pd

from crispn.data import schema as sch


def test_resolves_messy_real_world_headers():
    cols = ["HHID", "Grain yield (kg/ha)", "Total N (kg/ha)", "Region",
            "Variety type", "N splits", "CHIRPS rainfall", "phh2o", "SOC",
            "Sand", "Irrigations", "TPdate", "P2O5", "K2O", "Year"]
    mapping, missing = sch.resolve_columns(cols)
    assert missing == []
    assert mapping["yield_t_ha"] == "Grain yield (kg/ha)"
    assert mapping["n_rate_kg_ha"] == "Total N (kg/ha)"
    assert mapping["region"] == "Region"


def test_missing_required_is_reported_not_guessed():
    _, missing = sch.resolve_columns(["Region", "Variety", "Sand"])
    assert "yield_t_ha" in missing and "n_rate_kg_ha" in missing


def test_one_column_is_never_claimed_twice():
    mapping, _ = sch.resolve_columns(
        ["yield", "n_rate", "region", "soil_ph", "soil_oc"])
    assert len(set(mapping.values())) == len(mapping)


def test_treatment_components_excluded_from_adjustment_set():
    """Conditioning on the dose would collapse the propensity onto {0,1}."""
    available = {v.name for v in sch.SCHEMA}
    conf = set(sch.confounders(available))
    for col in sch.TREATMENT_DERIVED:
        assert col not in conf, f"{col} must never be an adjustment variable"
    assert not conf & set(sch.effect_modifiers(available)) - conf


def test_normalise():
    assert sch.normalise("N rate (kg/ha)") == "n_rate_kg_ha"
    assert sch.normalise("  Soil-pH  ") == "soil_ph"
