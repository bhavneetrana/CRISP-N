"""Estimator-level invariants, including the sign convention."""
import numpy as np
import pytest

from crispn.causal.learners import PREDICTIVE_ONLY, REGISTRY, build
from crispn.causal.nuisance import cross_fit, overlap_diagnostics
from crispn.data.preprocess import DesignSpec, build_contrast
from crispn.data.synthetic import true_loss


@pytest.fixture(scope="module")
def contrast(medium):
    c = build_contrast(medium.frame, 0.25)
    spec = DesignSpec.fit(medium.frame, medium.confounders,
                          ["region", "variety_type", "year"])
    return (spec.transform(c.frame), c.frame["T"].to_numpy(int),
            c.frame["yield_t_ha"].to_numpy(float),
            true_loss(c.frame, 0.25, baseline="reference"))


def test_overlap_holds_after_excluding_the_dose(contrast):
    """The regression test for the propensity-collapse bug."""
    X, T, Y, _ = contrast
    nu = cross_fit(X, T, Y, n_folds=5, seed=0)
    od = overlap_diagnostics(nu.e, T)
    assert od["e_min"] > 0.001, "propensity collapsed - a dose column leaked in"
    assert od["e_max"] < 0.999
    assert od["share_e_below_0.05"] < 0.10


def test_dr_score_is_mean_unbiased_for_the_effect(contrast):
    X, T, Y, truth = contrast
    nu = cross_fit(X, T, Y, n_folds=5, seed=0)
    psi = nu.dr_pseudo_outcome(T, Y)
    # DR should land far closer than the unadjusted difference in means.
    naive = Y[T == 1].mean() - Y[T == 0].mean()
    assert abs(psi.mean() - truth.mean()) < abs(naive - truth.mean())


def test_dr_beats_naive_by_a_wide_margin(contrast):
    X, T, Y, truth = contrast
    nu = cross_fit(X, T, Y, n_folds=5, seed=0)
    psi = nu.dr_pseudo_outcome(T, Y)
    naive_bias = abs(Y[T == 1].mean() - Y[T == 0].mean() - truth.mean())
    dr_bias = abs(psi.mean() - truth.mean())
    assert dr_bias < 0.5 * naive_bias


@pytest.mark.parametrize("name", sorted(REGISTRY))
def test_every_learner_fits_and_predicts_finite_values(contrast, name):
    X, T, Y, _ = contrast
    m = build(name, seed=0).fit(X, T, Y)
    c = m.predict_cate(X)
    assert c.shape == (len(Y),)
    assert np.isfinite(c).all()


def test_sign_convention_positive_means_yield_lost(contrast):
    """T=1 is 'keeps full N', so a positive CATE must be a cost.

    Getting this backwards would silently invert every certificate.
    """
    X, T, Y, truth = contrast
    assert truth.mean() > 0, "ground truth must report cutting N as a loss"
    m = build("dragonnet", seed=0).fit(X, T, Y)
    assert m.predict_cate(X).mean() > 0


def test_predictive_learners_are_labelled_as_such():
    assert "xgb_difference" in PREDICTIVE_ONLY
    assert "dr_lgbm" not in PREDICTIVE_ONLY


def test_unknown_learner_raises():
    with pytest.raises(KeyError):
        build("not_a_learner")
