"""The benchmark is the measuring instrument, so its calibration is asserted."""
import numpy as np

from crispn.data.synthetic import (SyntheticSpec, calibration_report, generate,
                                   true_loss, true_relative_loss)


def test_shape_and_no_oracle_leakage_into_features(small):
    df = small.frame
    assert len(df) == 6000
    for c in small.confounders + small.effect_modifiers:
        assert not c.startswith("_oracle")


def test_calibrated_against_trial_literature(small):
    """Mean relative loss must bracket the published trial evidence."""
    rep = calibration_report(small.frame).set_index("dose")
    assert 0.5 < rep.loc[0.25, "mean_rel_loss_pct"] < 7.0
    assert 6.0 < rep.loc[0.50, "mean_rel_loss_pct"] < 18.0
    assert 28.0 < rep.loc[1.00, "mean_rel_loss_pct"] < 55.0


def test_loss_increases_with_dose(small):
    prev = -np.inf
    for d in (0.10, 0.25, 0.50, 0.75):
        cur = true_loss(small.frame, d).mean()
        assert cur > prev
        prev = cur


def test_loss_is_non_negative(small):
    """Mitscherlich response is monotone, so cutting N can never raise yield."""
    assert (true_loss(small.frame, 0.25) >= -1e-9).all()


def test_hidden_confounding_knob_changes_assignment_not_response():
    a = generate(SyntheticSpec(n_fields=4000, seed=5, hidden_confounding=0.0))
    b = generate(SyntheticSpec(n_fields=4000, seed=5, hidden_confounding=0.8))
    # Same seed, so the structural response parameters match...
    assert np.allclose(a["_oracle_k"], b["_oracle_k"])
    # ...but the nitrogen decision does not.
    assert not np.allclose(a["n_rate_kg_ha"], b["n_rate_kg_ha"])


def test_relative_loss_baselines_differ_for_off_reference_fields(small):
    df = small.frame.copy()
    df["n_ref"] = df["n_rate_kg_ha"] * 0.8      # field applies above reference
    own = true_relative_loss(df, 0.25, baseline="own")
    ref = true_relative_loss(df, 0.25, baseline="reference")
    assert own.mean() < ref.mean()  # further along the plateau = smaller loss
