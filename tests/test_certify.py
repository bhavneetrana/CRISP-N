"""Certification invariants - the properties a certificate must always have."""
import numpy as np
import pytest

from crispn.certify.cmsr import (TIER_EVIDENCE, TIER_EXPERIMENTAL,
                                 CMSRCertifier)
from crispn.certify.subgroup import fit_subgroups
from crispn.config import CertificationConfig
from crispn.evaluation import coverage as cov


def test_union_bound_divides_the_level():
    c = CertificationConfig(alpha=0.10)
    assert c.per_dose_alpha == pytest.approx(0.10 / len(c.dose_grid))
    assert CertificationConfig(alpha=0.10, union_bound=False).per_dose_alpha == 0.10


def test_subgroup_bound_covers_the_truth_and_beats_the_individual_spread():
    rng = np.random.default_rng(0)
    n = 6000
    X = rng.normal(size=(n, 3))
    tau = 0.2 + 0.1 * X[:, 0]
    psi = tau + rng.normal(0, 1.0, n)            # survey-scale noise
    fit, cal = slice(0, 3000), slice(3000, n)

    sm = fit_subgroups(
        X_fit=X[fit], tau_fit=tau[fit], X_cal=X[cal], psi_cal=psi[cal],
        tau_cal=tau[cal], feature_names=["a", "b", "c"], alpha=0.10,
        n_tests=8, max_depth=2, min_samples_leaf=600, min_leaf_for_bound=120)

    assert sm.bounds, "no leaf could be bounded"
    leaves = sm.assign(X[cal])
    for lf, b in sm.bounds.items():
        true_mean = tau[cal][leaves == lf].mean()
        assert true_mean <= b.upper, f"leaf {lf} bound missed the truth"
        # A class bound must be far tighter than the raw score spread.
        assert (b.upper - b.dr_mean) < 0.5 * psi.std()


def test_small_leaves_are_refused_not_bounded():
    rng = np.random.default_rng(1)
    X = rng.normal(size=(400, 2))
    tau = X[:, 0]
    sm = fit_subgroups(X_fit=X[:200], tau_fit=tau[:200], X_cal=X[200:],
                       psi_cal=tau[200:], tau_cal=tau[200:],
                       feature_names=["a", "b"], alpha=0.10, n_tests=1,
                       max_depth=3, min_samples_leaf=50,
                       min_leaf_for_bound=500)
    assert sm.bounds == {}
    assert np.isinf(sm.upper_for(X[200:])).all()


@pytest.fixture(scope="module")
def fitted(medium):
    cert = CMSRCertifier(learner="dragonnet", seed=0).fit(
        medium.frame, medium.confounders, ["region", "variety_type", "year"])
    return cert, cert.certify(medium.frame), medium


def test_bounds_are_monotone_in_dose(fitted):
    _, res, _ = fitted
    d = np.diff(res.upper, axis=1)
    assert (d[np.isfinite(d)] >= -1e-9).all(), "a deeper cut was bounded lower"


def test_certified_set_is_a_prefix_of_the_ladder(fitted):
    """Monotone bounds imply certification can never resume after it stops."""
    _, res, _ = fitted
    for row in res.certified:
        flipped = np.where(np.diff(row.astype(int)) > 0)[0]
        assert len(flipped) == 0, "certification resumed after a failure"


def test_cmsr_equals_deepest_certified_dose(fitted):
    _, res, _ = fitted
    doses = np.array(res.doses)
    for i in range(0, len(res.cmsr), 97):
        expected = doses[res.certified[i]].max() if res.certified[i].any() else 0.0
        assert res.cmsr[i] == pytest.approx(expected)


def test_cmsr_never_exceeds_the_dose_grid(fitted):
    _, res, _ = fitted
    assert res.cmsr.max() <= max(res.doses) + 1e-12
    assert res.cmsr.min() >= 0.0


def test_evidence_tier_tracks_the_retention_threshold(fitted):
    _, res, _ = fitted
    deep = res.cmsr > 0.25
    if deep.any():
        assert set(res.tier[deep]) <= {TIER_EXPERIMENTAL, "abstain"}
    shallow = (res.cmsr > 0) & (res.cmsr <= 0.25)
    if shallow.any():
        assert set(res.tier[shallow]) <= {TIER_EVIDENCE, "abstain"}


def test_individual_bounds_are_much_wider_than_class_bounds(fitted):
    """The headline negative result, asserted so a refactor cannot erase it."""
    _, res, med = fitted
    ic = cov.individual_coverage(res, med.frame)
    assert (ic["width_ratio"].dropna() > 3.0).all()


def test_no_false_certification_beyond_the_level(fitted):
    _, res, med = fitted
    fc = cov.false_certification(res, med.frame)
    if fc["n_certified"] > 0:
        assert fc["class_fcr"] <= 0.25, f"class FCR {fc['class_fcr']}"


def test_certifier_refuses_impossible_data():
    import pandas as pd
    df = pd.DataFrame({"region": ["A"] * 100, "variety_type": ["local"] * 100,
                       "yield_t_ha": np.ones(100) * 5,
                       "n_rate_kg_ha": np.ones(100) * 120,
                       "soil_ph": np.ones(100) * 7})
    with pytest.raises(RuntimeError):
        CMSRCertifier(seed=0).fit(df, ["soil_ph"], ["region"])
