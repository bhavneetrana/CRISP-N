"""The contrast design is the identification step; its fidelity is load-bearing."""
import numpy as np

from crispn.data.preprocess import DesignSpec, band_half_width, build_contrast


def test_bands_cannot_overlap():
    for d in (0.05, 0.10, 0.20, 0.50):
        w = band_half_width(d)
        assert 1 - w > 1 - d + w, f"bands overlap at dose {d}"


def test_realised_gap_tracks_nominal_dose(medium):
    """An open-ended treated arm would inflate this; two-sided bands should not."""
    for d in (0.10, 0.25, 0.40):
        c = build_contrast(medium.frame, d)
        assert abs(c.gap_error) < 0.12, f"dose {d} gap error {c.gap_error:.3f}"


def test_both_arms_populated(medium):
    c = build_contrast(medium.frame, 0.25)
    assert c.n_treated > 100 and c.n_control > 100
    assert set(c.frame["T"].unique()) == {0, 1}


def test_control_arm_has_lower_nitrogen(medium):
    c = build_contrast(medium.frame, 0.30)
    t = c.frame.loc[c.frame["T"] == 1, "n_rate_kg_ha"].mean()
    k = c.frame.loc[c.frame["T"] == 0, "n_rate_kg_ha"].mean()
    assert k < t


def test_degenerate_input_returns_empty_not_exception():
    import pandas as pd
    df = pd.DataFrame({"region": ["A"] * 50, "variety_type": ["local"] * 50,
                       "yield_t_ha": np.ones(50), "n_rate_kg_ha": np.ones(50) * 100})
    c = build_contrast(df, 0.25)
    assert c.frame.empty and c.strata_used == 0


def test_design_width_is_stable_across_frames(medium):
    """The original bug: dynamic feature building gave different widths."""
    spec = DesignSpec.fit(medium.frame, medium.confounders,
                          ["region", "variety_type", "year"])
    c = build_contrast(medium.frame, 0.25)
    assert spec.transform(c.frame).shape[1] == spec.width
    assert spec.transform(medium.frame).shape[1] == spec.width
    assert len(spec.names) == spec.width


def test_design_handles_unseen_category(medium):
    spec = DesignSpec.fit(medium.frame, medium.confounders, ["region"])
    df = medium.frame.head(20).copy()
    df["region"] = "Atlantis"
    X = spec.transform(df)
    assert X.shape[1] == spec.width
    assert X[:, spec.names.index("region=__other__")].sum() == 20
