"""The nano layer must stay a bounded scenario, never an estimate."""
import numpy as np

from crispn.nano.substitution import NanoScenario


def test_bounds_widen_pessimistically_as_retention_falls():
    s = NanoScenario()
    lo_shallow, _ = s.nano_benefit_bounds(np.array([0.20]))
    lo_deep, _ = s.nano_benefit_bounds(np.array([0.80]))
    assert lo_deep[0] < lo_shallow[0]


def test_inside_the_retention_band_the_meta_analysis_ci_is_used():
    s = NanoScenario()
    lo, hi = s.nano_benefit_bounds(np.array([0.0, 0.10, 0.25]))
    assert np.allclose(lo, s.evidence.retained_75_ci[0])
    assert np.allclose(hi, s.evidence.retained_75_ci[1])


def test_full_replacement_reaches_the_published_penalty():
    s = NanoScenario()
    lo, _ = s.nano_benefit_bounds(np.array([1.0]))
    assert lo[0] <= s.evidence.full_replacement_mean + 1e-9


def test_no_cut_means_no_advice():
    s = NanoScenario()
    a = s.advise(np.array([0.0]), np.array([140.0]))
    assert a.loc[0, "evidence_tier"] == "no_cut_certified"
    assert a.loc[0, "nano_sprays_suggested"] == 0
    assert a.loc[0, "granular_n_withdrawn_kg_ha"] == 0


def test_nitrogen_accounting_is_consistent():
    s = NanoScenario()
    a = s.advise(np.array([0.25]), np.array([200.0]))
    assert a.loc[0, "granular_n_retained_kg_ha"] == 150.0
    assert a.loc[0, "granular_n_withdrawn_kg_ha"] == 50.0


def test_worst_case_is_never_better_than_best_case():
    s = NanoScenario()
    a = s.advise(np.array([0.1, 0.25, 0.5]), np.full(3, 150.0))
    assert (a["worst_case_rel_change"] <= a["best_case_rel_change"]).all()


def test_deep_cuts_are_flagged_experimental():
    s = NanoScenario()
    a = s.advise(np.array([0.30, 0.50]), np.full(2, 150.0))
    assert (a["evidence_tier"] == "experimental").all()
