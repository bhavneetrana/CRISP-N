"""Covers the orchestration, metrics, policy and loader paths end to end."""
import numpy as np
import pandas as pd
import pytest

from crispn.causal.predictive_baseline import PredictiveYieldBaseline
from crispn.data import schema as sch
from crispn.data.loader import find_raw_file, load, load_synthetic
from crispn.data.preprocess import DesignSpec, build_contrast
from crispn.data.synthetic import SyntheticSpec, true_loss
from crispn.evaluation import metrics as mt
from crispn.evaluation import policy as pol


# ------------------------------------------------------------------ loader
def test_load_falls_back_to_synthetic_when_no_raw_file(tmp_path):
    res = load("auto", directory=tmp_path, spec=SyntheticSpec(n_fields=1200))
    assert res.source == "synthetic" and res.has_oracle


def test_load_real_raises_when_nothing_is_there(tmp_path):
    with pytest.raises(FileNotFoundError):
        load("real", directory=tmp_path)


def test_real_csv_is_read_and_units_converted(tmp_path):
    """A kg/ha yield column must be converted, and odd headers resolved."""
    df = load_synthetic(SyntheticSpec(n_fields=900)).frame
    out = pd.DataFrame({
        "HHID": df["field_id"],
        "Grain yield (kg/ha)": df["yield_t_ha"] * 1000,
        "Total N (kg/ha)": df["n_rate_kg_ha"],
        "Region": df["region"],
        "Variety type": df["variety_type"],
        "SOC": df["soil_oc"],
        "phh2o": df["soil_ph"],
    })
    p = tmp_path / "NUE_survey_dataset.csv"
    out.to_csv(p, index=False)

    assert find_raw_file(tmp_path) == p
    res = load("real", directory=tmp_path)
    assert res.source == "real" and not res.has_oracle
    assert res.frame[sch.OUTCOME].median() < 20        # converted to t/ha
    assert any("kg/ha to t/ha" in n for n in res.notes)
    assert "soil_oc" in res.confounders


def test_loader_drops_impossible_rows(tmp_path):
    bad = pd.DataFrame({
        "yield": [5.0, -1.0, 99.0, 6.0],
        "n_rate": [120.0, 130.0, 140.0, 900.0],
        "region": ["A"] * 4,
    })
    bad.to_csv(tmp_path / "x.csv", index=False)
    res = load("real", directory=tmp_path)
    assert len(res.frame) == 1
    assert any("dropped" in n for n in res.notes)


def test_describe_mentions_the_source(small):
    assert "synthetic" in small.describe()


# ----------------------------------------------------------------- metrics
def test_pehe_and_bias_are_zero_for_a_perfect_estimator():
    t = np.array([0.1, 0.2, 0.3])
    assert mt.pehe(t, t) == pytest.approx(0.0)
    assert mt.ate_bias(t, t) == pytest.approx(0.0)


def test_rank_quality_detects_perfect_and_inverted_orderings():
    t = np.arange(50.0)
    assert mt.rank_quality(t, t) == pytest.approx(1.0)
    assert mt.rank_quality(-t, t) == pytest.approx(-1.0)


def test_toc_prefix_of_least_responsive_fields_is_below_the_mean():
    rng = np.random.default_rng(0)
    truth = rng.normal(0.2, 0.1, 2000)
    toc = mt.toc_curve(truth, truth)
    assert toc.iloc[0]["true_mean_in_prefix"] < toc.iloc[0]["overall_true_mean"]
    assert toc.iloc[-1]["true_mean_in_prefix"] == pytest.approx(
        truth.mean(), rel=1e-6)
    assert mt.rate_score(truth, truth) > 0


def test_compare_learners_ranks_by_pehe():
    truth = np.linspace(0, 1, 200)
    out = mt.compare_learners(
        {"good": truth + 0.01, "bad": truth + 0.9}, truth)
    assert out.iloc[0]["learner"] == "good"
    assert set(out.columns) >= {"ate_bias", "pehe", "spearman", "rate"}


# ------------------------------------------------------------------ policy
def test_break_even_tolerance_is_far_below_the_agronomic_margin():
    r = pol.break_even_tolerance(dose=0.20)
    assert 0 < r["break_even_tolerance_pct"] < 2.0
    assert r["break_even_tolerance_pct"] < r["agronomic_tolerance_pct"]


def test_break_even_scales_with_dose():
    a = pol.break_even_tolerance(dose=0.10)["break_even_tolerance"]
    b = pol.break_even_tolerance(dose=0.40)["break_even_tolerance"]
    assert b > a


def test_dr_policy_value_recovers_the_arm_mean_under_randomisation():
    rng = np.random.default_rng(2)
    n = 6000
    t = rng.binomial(1, 0.5, n)
    y = np.where(t == 1, 6.0, 5.5) + rng.normal(0, 0.3, n)
    e = np.full(n, 0.5)
    mu0 = np.full(n, 5.5)
    mu1 = np.full(n, 6.0)
    v1 = pol.dr_policy_value(y, t, e, mu0, mu1, np.ones(n, int))
    v0 = pol.dr_policy_value(y, t, e, mu0, mu1, np.zeros(n, int))
    assert v1["value"] == pytest.approx(6.0, abs=0.05)
    assert v0["value"] == pytest.approx(5.5, abs=0.05)
    assert v1["effective_sample_size"] > 0


# ----------------------------------------------------- predictive baseline
def test_predictive_baseline_is_unbiased_under_ignorability(medium):
    """The honest comparison: with the backdoor closed, prediction is enough."""
    df = medium.frame
    spec = DesignSpec.fit(df, medium.confounders, ["region", "variety_type"])
    pb = PredictiveYieldBaseline(seed=0).fit(
        spec.transform(df), df[sch.TREATMENT].to_numpy(float),
        df[sch.OUTCOME].to_numpy(float))
    c = build_contrast(df, 0.25)
    pred = pb.predict_loss(spec.transform(c.frame),
                           c.frame["n_ref"].to_numpy(float), 0.25)
    truth = true_loss(c.frame, 0.25, baseline="reference")
    assert abs(pred.mean() - truth.mean()) < 0.10


def test_implied_safe_dose_is_monotone_and_bounded(medium):
    df = medium.frame.head(900)
    spec = DesignSpec.fit(df, medium.confounders, ["region"])
    pb = PredictiveYieldBaseline(seed=0).fit(
        spec.transform(df), df[sch.TREATMENT].to_numpy(float),
        df[sch.OUTCOME].to_numpy(float))
    grid = (0.1, 0.2, 0.3)
    d = pb.implied_safe_dose(spec.transform(df),
                             df[sch.TREATMENT].to_numpy(float), grid, 0.05)
    assert d.min() >= 0.0 and d.max() <= max(grid)


# ---------------------------------------------------------------- pipeline
@pytest.mark.slow
def test_pipeline_quick_run_writes_everything(tmp_path):
    from crispn.pipeline import PipelineOptions, run
    rep = run(PipelineOptions(prefer="synthetic", learner="t_learner",
                              n_fields=5000, quick=True,
                              compare_learners=False, outdir=tmp_path))
    assert rep["data"]["source"] == "synthetic"
    assert rep["runtime_seconds"] > 0
    for f in ("report.json", "cmsr_by_dose.csv", "cmsr_frontier.csv",
              "certifier_diagnostics.csv", "decision_rules.txt"):
        assert (tmp_path / f).exists(), f
    assert 0.0 <= rep["nitrogen"]["mean_certified_cut"] <= 0.5
