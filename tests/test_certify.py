"""Certification invariants - the properties a certificate must always have."""
import numpy as np
import pytest

from crispn.certify.cmsr import TIER_EVIDENCE, TIER_EXPERIMENTAL, CMSRCertifier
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


# --------------------------------------------------- shift-weighted bounds
def _toy_subgroups(seed=0, n=5000):
    import numpy as np

    from crispn.certify.subgroup import fit_subgroups
    rng = np.random.default_rng(seed)
    X = rng.normal(size=(n, 3))
    tau = 0.2 + 0.15 * X[:, 0]
    psi = tau + rng.normal(0, 0.8, n)
    fit, cal = slice(0, n // 2), slice(n // 2, n)
    sm = fit_subgroups(X_fit=X[fit], tau_fit=tau[fit], X_cal=X[cal],
                       psi_cal=psi[cal], tau_cal=tau[cal],
                       feature_names=["a", "b", "c"], alpha=0.10, n_tests=6,
                       max_depth=2, min_samples_leaf=500,
                       min_leaf_for_bound=120, seed=seed)
    return sm, X[cal], tau[cal]


def test_weighted_bound_matches_unweighted_when_weights_are_uniform():
    """A no-op reweighting must not move the bound."""
    sm, Xc, _ = _toy_subgroups()
    plain = sm.upper_for(Xc)
    weighted = sm.upper_weighted(Xc, lambda X: np.ones(len(X)))
    finite = np.isfinite(plain) & np.isfinite(weighted)
    assert finite.any()
    assert np.allclose(plain[finite], weighted[finite], atol=0.03)


def test_weighted_bound_abstains_when_effective_sample_collapses():
    """Heavy-tailed weights must trip the ESS floor in every leaf.

    Note the floor is on *effective* sample size, not row count, and ESS is
    scale-invariant: uniformly tiny weights still give ESS = n. What collapses
    it is weight concentrated on a few rows *within a leaf*, which is exactly
    what an extreme likelihood ratio produces.
    """
    sm, Xc, _ = _toy_subgroups()
    # exp(3*z) is lognormal with ESS/n ~ exp(-9) ~ 1e-4, so no leaf survives.
    assert np.isinf(sm.upper_weighted(Xc, lambda X: np.exp(3.0 * X[:, 1]))).all()


def test_ess_floor_is_about_concentration_not_scale():
    """A constant rescaling of every weight must not change the bound."""
    sm, Xc, _ = _toy_subgroups()
    a = sm.upper_weighted(Xc, lambda X: np.full(len(X), 1.0))
    b = sm.upper_weighted(Xc, lambda X: np.full(len(X), 1e-6))
    finite = np.isfinite(a) & np.isfinite(b)
    assert finite.any()
    assert np.allclose(a[finite], b[finite])


def test_weighted_bound_still_covers_the_truth():
    sm, Xc, tau_c = _toy_subgroups()
    rng = np.random.default_rng(2)
    w = rng.uniform(0.5, 1.5, len(Xc))
    up = sm.upper_weighted(Xc, lambda X: w[:len(X)])
    leaves = sm.assign(Xc)
    for lf in np.unique(leaves):
        m = leaves == lf
        if np.isfinite(up[m]).all() and m.sum() > 5:
            assert tau_c[m].mean() <= up[m].max() + 1e-9


def test_overlap_gate_fires_on_perfectly_separable_domains():
    """The silent-failure case: a region indicator makes separation perfect."""
    from crispn.conformal.weighted import ShiftWeights
    rng = np.random.default_rng(3)
    base = rng.normal(size=(1500, 3))
    src = np.hstack([base, np.zeros((1500, 1))])          # indicator = 0
    tgt = np.hstack([rng.normal(size=(900, 3)), np.ones((900, 1))])
    sw = ShiftWeights(seed=0).fit(src, tgt)
    assert sw.auc_ > 0.99
    assert sw.overlap_ok_ is False
    assert sw.diagnostics["share_clipped"] > 0.9


def test_overlap_gate_passes_on_a_genuine_but_partial_shift():
    from crispn.conformal.weighted import ShiftWeights
    rng = np.random.default_rng(4)
    src = rng.normal(0.0, 1.0, (2000, 3))
    tgt = rng.normal(0.8, 1.0, (1200, 3))
    sw = ShiftWeights(seed=0).fit(src, tgt)
    assert 0.55 < sw.auc_ < 0.95
    assert sw.overlap_ok_ is True


def test_withholding_measurements_does_not_shrink_the_certificate(fitted):
    """Supplying detail does not reliably buy a deeper cut - it buys a better fit.

    This pins a counter-intuitive property that the interface copy once got
    backwards. A field whose soil is unmeasured falls into a broader class
    defined partly by "soil unknown", and those classes are less nitrogen-
    responsive on average, so their bound is often *lower*. Withholding
    information can therefore yield a larger permitted cut.

    That is a perverse incentive and a known limitation rather than a feature,
    documented in docs/v1/RESULTS.md. The test exists so the direction cannot
    change silently: if a future version removes the incentive, this test fails
    and the copy and the docs must be revisited.
    """
    cert, _, med = fitted
    df = med.frame.sample(800, random_state=3).reset_index(drop=True)
    soil = [c for c in med.confounders if c.startswith("soil_")]
    assert soil, "expected soil columns in the adjustment set"

    with_detail = cert.certify(df).cmsr
    blanked = df.copy()
    for c in soil:
        blanked[c] = np.nan
    without_detail = cert.certify(blanked).cmsr

    deeper = (with_detail > without_detail).mean()
    shallower = (with_detail < without_detail).mean()

    # The documented direction: detail more often narrows than widens.
    assert shallower > deeper, (
        f"direction changed: detail made the cut deeper {deeper:.1%} of the time "
        f"and shallower {shallower:.1%}. If this is now a genuine improvement, "
        "update docs/v1/RESULTS.md and the interface copy to match."
    )
