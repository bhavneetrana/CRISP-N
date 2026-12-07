"""Conformal mechanics: the finite-sample correction and the shift weighting."""
import numpy as np

from crispn.conformal.split_conformal import (OneSidedConformal,
                                              conformal_quantile)
from crispn.conformal.weighted import (ShiftWeights,
                                       weighted_conformal_quantile)


def test_quantile_matches_empirical_at_scale():
    s = np.random.default_rng(0).normal(0, 1, 5000)
    assert abs(conformal_quantile(s, 0.10) - np.quantile(s, 0.90)) < 0.05


def test_tiny_calibration_set_abstains_rather_than_guessing():
    """ceil((n+1)(1-alpha)) > n means the level is unreachable."""
    assert conformal_quantile(np.arange(5.0), 0.01) == np.inf
    assert conformal_quantile(np.array([]), 0.10) == np.inf


def test_quantile_is_monotone_in_alpha():
    s = np.random.default_rng(1).normal(size=2000)
    assert (conformal_quantile(s, 0.20) <= conformal_quantile(s, 0.10)
            <= conformal_quantile(s, 0.05))


def test_one_sided_bound_achieves_nominal_coverage():
    rng = np.random.default_rng(3)
    n = 4000
    X = rng.normal(size=(n, 4))
    tau = X[:, 0] * 0.4 + 0.3
    psi = tau + rng.normal(0, 0.5, n)
    fit, cal, test = slice(0, 2000), slice(2000, 3000), slice(3000, n)

    conf = OneSidedConformal(alpha=0.10, score="cqr", seed=0).fit(
        X_cal=X[cal], psi_cal=psi[cal], X_fit=X[fit], psi_fit=psi[fit])
    cov = (psi[test] <= conf.upper(X[test])).mean()
    assert cov >= 0.85, f"coverage {cov:.3f} below nominal"
    # Covering psi is conservative for tau, which has less noise.
    assert (tau[test] <= conf.upper(X[test])).mean() >= cov - 1e-9


def test_absolute_score_mode_also_covers():
    rng = np.random.default_rng(4)
    X = rng.normal(size=(3000, 3))
    tau = X[:, 1] * 0.2
    psi = tau + rng.normal(0, 0.4, 3000)
    conf = OneSidedConformal(alpha=0.10, score="absolute").fit(
        X_cal=X[1500:], psi_cal=psi[1500:], tauhat_cal=tau[1500:])
    assert (psi[:1500] <= conf.upper(X[:1500], tau[:1500])).mean() >= 0.85


def test_weighted_quantile_widens_with_weight_and_abstains_off_support():
    s = np.random.default_rng(5).normal(size=1500)
    w = np.ones(1500)
    q = weighted_conformal_quantile(s, w, 0.10, np.array([1.0, 20.0, 1e9]))
    assert q[0] <= q[1]
    assert np.isinf(q[2]), "an off-support point must abstain, not extrapolate"


def test_shift_weights_detect_a_real_shift():
    rng = np.random.default_rng(6)
    src = rng.normal(0, 1, (2000, 3))
    tgt = rng.normal(2.5, 1, (1200, 3))          # clearly shifted
    sw = ShiftWeights(seed=0).fit(src, tgt)
    assert sw.auc_ > 0.85
    assert sw.weights(tgt).mean() > sw.weights(src).mean()


def test_shift_weights_stay_near_one_without_a_shift():
    rng = np.random.default_rng(7)
    a = rng.normal(size=(1500, 3))
    b = rng.normal(size=(1500, 3))
    sw = ShiftWeights(seed=0).fit(a, b)
    assert 0.4 < float(np.median(sw.weights(b))) < 2.5
