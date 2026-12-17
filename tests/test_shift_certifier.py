"""Properties the revised certificate must have."""
import numpy as np
import pytest

from crispn.certify.shift_certifier import (
    ShiftCertConfig,
    ShiftCertifier,
    covariate_groups,
)
from crispn.data.stress import SCENARIOS, Truth, draw


@pytest.fixture(scope="module")
def fitted():
    rng = np.random.default_rng(0)
    n = 6000
    X = rng.normal(size=(n, 3))
    rate = np.clip(140 + 15 * X[:, 0] + rng.normal(0, 28, n), 20, None)
    y = 6.5 * (1 - np.exp(-0.018 * (rate + 60))) + rng.normal(0, 0.5, n)
    cfg = ShiftCertConfig(max_depth=1, n_jobs=1)
    return ShiftCertifier(cfg).fit(X, rate, y), X, rate, y


def test_discovery_and_calibration_rows_are_disjoint(fitted):
    c, *_ = fitted
    assert not set(c.disc_idx_) & set(c.cal_idx_)


def test_every_dose_uses_the_same_classes(fitted):
    c, *_ = fitted
    assert set(c.cells_) == {(g, d) for g in c.classes_ for d in c.cfg.doses}


def test_rules_are_ordered_by_strictness(fitted):
    c, *_ = fitted
    cut = {r: c.certify_classes(r) for r in
           ("bonferroni", "sequential", "marginal", "point")}
    for g in cut["point"]:
        assert (cut["bonferroni"][g] <= cut["sequential"][g]
                <= cut["marginal"][g] <= cut["point"][g])


def test_testing_stops_at_the_first_failure(fitted):
    c, *_ = fitted
    cells = {k: (-1.0, 0.01, 500.0) for k in c.cells_}
    for g in c.classes_:
        cells[g, 0.20] = (1.0, 0.01, 500.0)       # fails at 20%, passes after
    assert set(c.certify_classes(cells=cells).values()) == {0.10}


def test_overlap_gate_refuses_a_dose_that_rests_on_few_fields(fitted):
    """A dose whose density ratio sits on a handful of fields is never tested."""
    c, *_ = fitted
    kept = {d: v.copy() for d, v in c.ratio_cal_.items()}
    try:
        c.ratio_cal_[0.20][:] = 1e-9
        for g in c.classes_:
            c.ratio_cal_[0.20][np.flatnonzero(c.cal_class_ == g)[:20]] = 1.0
        cells = c._cells(c.scores_, c.cal_class_)
        assert all(np.isinf(cells[g, 0.20][0]) for g in c.classes_)
        assert max(c.certify_classes(cells=cells).values()) <= 0.10
    finally:
        c.ratio_cal_ = kept


def test_guard_needs_the_benchmark_and_only_makes_cuts_smaller(fitted):
    c, X, rate, y = fitted
    with pytest.raises(ValueError):
        c.certify_classes(guard=1.0)
    c.benchmark_bias(X, rate, y, {"a": [0], "b": [1], "c": [2]})
    assert c.drivers_[0] == "a"                 # column 0 drives the rate
    assert all(v >= 0 for v in c.bias_.values())
    free, g1, g2 = (c.certify_classes(guard=k) for k in (0.0, 1.0, 2.0))
    assert all(g2[k] <= g1[k] <= free[k] for k in free)


def test_covariate_groups_collect_dummies_and_missing_flags():
    names = ["soil_oc", "soil_oc__missing", "region=A", "region=B"]
    assert covariate_groups(names) == {"soil_oc": [0, 1], "region": [2, 3]}


def test_too_little_information_means_no_certificate(fitted):
    c, *_ = fitted
    w = np.zeros(len(c.cal_idx_))
    w[:50] = 1.0
    cells = c._cells(c.scores_, c.cal_class_, w)
    assert set(c.certify_classes(cells=cells).values()) == {0.0}


@pytest.mark.parametrize("name", list(SCENARIOS))
def test_truth_matches_the_generated_structure(name):
    sv, _, kind = draw(3, 2000, 100, name)
    np.testing.assert_allclose(Truth(sv, kind)(sv["n_rate_kg_ha"]),
                               sv["_oracle_structural"], atol=1e-9)


def test_group_coverage_uses_the_classes_of_each_dose():
    """Regression: classes of the shallowest dose were reused for every dose."""
    import pandas as pd

    from crispn.certify.cmsr import CMSRResult
    from crispn.data.synthetic import SyntheticSpec, generate, true_loss
    from crispn.evaluation.coverage import group_coverage

    df = generate(SyntheticSpec(n_fields=2000, seed=1))
    loss = true_loss(df, 0.25)
    hi = (loss > np.median(loss)).astype(int)
    z = np.zeros(len(df))
    leaves = np.column_stack([np.zeros(len(df), int), hi])
    # one bound is far too low for the high-loss class at the second dose
    up = np.column_stack([z + 9.0, np.where(hi == 1, 0.0, 9.0)])
    r = CMSRResult(doses=(0.10, 0.25), upper=up, tau_hat=up, rel_upper=up,
                   certified=up > 99, cmsr=z, tier=z.astype(str), y_base=z + 1,
                   abstain=up[:, 0] > 99, leaf=leaves[:, 0],
                   individual_upper=up, tolerance=0.05, alpha=0.10,
                   leaves=leaves, raw_upper=up)
    out = group_coverage(r, df)
    assert isinstance(out, pd.DataFrame)
    assert out["group_coverage"].tolist() == [1.0, 0.5]
