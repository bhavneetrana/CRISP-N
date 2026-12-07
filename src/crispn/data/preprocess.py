"""Turning a continuous N rate into auditable binary dose contrasts.

Certification needs a well-defined counterfactual: "this field keeps its
current nitrogen" versus "this field cuts it by d". The survey only records
what each farmer actually did, so for each dose we build a contrast *within*
region x variety x N-band strata:

    reference  n_ref(stratum) = high quantile of applied N in the stratum
    treated    T = 1          if n is inside n_ref         +/- w*n_ref
    control    T = 0          if n is inside (1-d)*n_ref   +/- w*n_ref

Both arms are two-sided bands. An open-ended treated arm ("all fields above
n_ref") looks appealing because it keeps more data, but it makes the *realised*
nitrogen gap larger than the nominal dose d, so the estimator targets a bigger
cut than the certificate claims - a silent, conservative-in-the-wrong-direction
bias. With two-sided bands the realised gap matches d to within ~4%.

The half-width adapts as w = min(w_max, 0.4*d) so the two bands can never
overlap, which would otherwise contaminate the contrast at small doses.

Fields in neither band are dropped for that dose. Stratifying before
contrasting is what gives overlap: comparing a 180 kg/ha Eastern-IGP hybrid
field against a 60 kg/ha Central-India local-variety field would be a region
comparison, not a nitrogen comparison.

The estimand for dose d is therefore
    tau_d(x) = E[ Y(full N) - Y(reduced N) | X = x ]
i.e. the **yield loss caused by the cut**, which is what has to be bounded.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from ..config import ContrastConfig
from . import schema as sch

STRATA = ["region", "variety_type"]


@dataclass
class Contrast:
    dose: float
    frame: pd.DataFrame            # rows in either arm, with 'T', 'n_ref', 'band_w'
    n_treated: int
    n_control: int
    strata_used: int
    notes: list[str]
    half_width: float = 0.0

    @property
    def balance(self) -> float:
        return self.n_treated / max(self.n_treated + self.n_control, 1)

    @property
    def realised_gap(self) -> float:
        """Mean applied-N difference between the arms (kg/ha)."""
        if self.frame.empty:
            return float("nan")
        t = self.frame.loc[self.frame["T"] == 1, sch.TREATMENT].mean()
        c = self.frame.loc[self.frame["T"] == 0, sch.TREATMENT].mean()
        return float(t - c)

    @property
    def nominal_gap(self) -> float:
        if self.frame.empty:
            return float("nan")
        return float(self.frame["n_ref"].mean() * self.dose)

    @property
    def gap_error(self) -> float:
        """Relative mismatch between the realised and nominal cut. Should be ~0."""
        ng = self.nominal_gap
        return float("nan") if not ng else (self.realised_gap - ng) / ng


def _strata_keys(df: pd.DataFrame) -> list[str]:
    return [c for c in STRATA if c in df.columns] or ["region"]


def band_half_width(dose: float, cfg: ContrastConfig = ContrastConfig()) -> float:
    """Half-width of each N band, as a fraction of n_ref.

    Capped at ``0.4 * dose`` so the treated band [1-w, 1+w] and the control band
    [1-d-w, 1-d+w] stay disjoint with a margin of 0.2*d.
    """
    return min(cfg.window, 0.40 * dose)


def build_contrast(df: pd.DataFrame, dose: float,
                   cfg: ContrastConfig = ContrastConfig()) -> Contrast:
    keys = _strata_keys(df)
    notes: list[str] = []
    out = []
    strata_used = 0
    w = band_half_width(dose, cfg)

    for _, g in df.groupby(keys, dropna=False, observed=True):
        if len(g) < cfg.min_stratum_size:
            continue
        n = g[sch.TREATMENT].to_numpy()
        n_ref = float(np.quantile(n, cfg.reference_quantile))
        if not np.isfinite(n_ref) or n_ref <= 0:
            continue

        treated_band = (n >= n_ref * (1.0 - w)) & (n <= n_ref * (1.0 + w))
        control_band = (n >= n_ref * (1.0 - dose - w)) & (n <= n_ref * (1.0 - dose + w))

        if (treated_band.sum() < cfg.min_arm_size
                or control_band.sum() < cfg.min_arm_size):
            continue

        chunk = pd.concat([g[treated_band].assign(T=1),
                           g[control_band].assign(T=0)])
        chunk["n_ref"] = n_ref
        chunk["band_w"] = w
        out.append(chunk)
        strata_used += 1

    if not out:
        empty = df.head(0).copy()
        empty["T"] = pd.Series(dtype=int)
        empty["n_ref"] = pd.Series(dtype=float)
        empty["band_w"] = pd.Series(dtype=float)
        return Contrast(dose, empty, 0, 0, 0,
                        ["no stratum had both bands populated"], w)

    frame = pd.concat(out, ignore_index=True)
    notes.append(f"{strata_used} strata contributed both bands (half-width {w:.3f})")
    return Contrast(dose, frame, int((frame["T"] == 1).sum()),
                    int((frame["T"] == 0).sum()), strata_used, notes, w)


class DesignSpec:
    """A frozen design matrix recipe.

    Building features on the fly is the classic source of silent breakage here:
    a missing-value indicator appears only when that column happens to have a
    gap, and a one-hot level appears only when that category happens to be
    present. Fit on a dose contrast and predict on the full survey and the two
    matrices no longer line up - sometimes by a column count that errors, and
    sometimes, worse, by a reordering that does not.

    DesignSpec therefore records at fit time exactly which columns exist, which
    carry a missing indicator, which category levels are recognised and what the
    imputation medians are, and then reproduces that layout for any frame.
    Unseen categories fall into an explicit ``__other__`` bucket rather than
    silently vanishing.
    """

    def __init__(self, numeric: list[str], categorical: list[str],
                 missing_flags: list[str], categories: dict[str, list[str]],
                 medians: dict[str, float]):
        self.numeric = list(numeric)
        self.categorical = list(categorical)
        self.missing_flags = list(missing_flags)
        self.categories = {k: list(v) for k, v in categories.items()}
        self.medians = dict(medians)

    # ----------------------------------------------------------------- fit
    @classmethod
    def fit(cls, frame: pd.DataFrame, numeric: list[str],
            categorical: list[str] | None = None,
            max_levels: int = 40) -> DesignSpec:
        categorical = [c for c in (categorical or []) if c in frame.columns]
        numeric = [c for c in numeric if c in frame.columns]

        missing_flags, medians = [], {}
        for c in numeric:
            v = pd.to_numeric(frame[c], errors="coerce")
            med = v.median()
            medians[c] = 0.0 if not np.isfinite(med) else float(med)
            if v.isna().any():
                missing_flags.append(c)

        categories = {}
        for c in categorical:
            vals = (frame[c].astype("string").fillna("NA")
                    .value_counts().index.tolist())
            categories[c] = sorted(vals[:max_levels])
        return cls(numeric, categorical, missing_flags, categories, medians)

    # ----------------------------------------------------------- transform
    def transform(self, frame: pd.DataFrame) -> np.ndarray:
        blocks = []
        for c in self.numeric:
            v = (pd.to_numeric(frame[c], errors="coerce") if c in frame.columns
                 else pd.Series(np.nan, index=frame.index))
            miss = v.isna().to_numpy(dtype=float)
            vals = v.fillna(self.medians.get(c, 0.0)).to_numpy(dtype=float)
            blocks.append(vals[:, None])
            if c in self.missing_flags:
                blocks.append(miss[:, None])

        for c in self.categorical:
            col = (frame[c].astype("string").fillna("NA") if c in frame.columns
                   else pd.Series("NA", index=frame.index, dtype="string"))
            known = self.categories[c]
            for lvl in known:
                blocks.append((col == lvl).to_numpy(dtype=float)[:, None])
            blocks.append((~col.isin(known)).to_numpy(dtype=float)[:, None])

        if not blocks:
            return np.zeros((len(frame), 1))
        return np.hstack(blocks)

    @property
    def names(self) -> list[str]:
        out = []
        for c in self.numeric:
            out.append(c)
            if c in self.missing_flags:
                out.append(f"{c}__missing")
        for c in self.categorical:
            out += [f"{c}={lvl}" for lvl in self.categories[c]]
            out.append(f"{c}=__other__")
        return out

    @property
    def width(self) -> int:
        return len(self.names)


def design(frame: pd.DataFrame, numeric: list[str],
           categorical: list[str] | None = None,
           spec: DesignSpec | None = None) -> tuple[np.ndarray, list[str]]:
    """Convenience wrapper. Pass ``spec`` to reuse a fitted layout."""
    spec = spec or DesignSpec.fit(frame, numeric, categorical)
    return spec.transform(frame), spec.names


def trim_by_propensity(p: np.ndarray,
                       cfg: ContrastConfig = ContrastConfig()) -> np.ndarray:
    """Boolean keep-mask enforcing the positivity/overlap assumption."""
    return (p > cfg.trim_propensity) & (p < 1.0 - cfg.trim_propensity)
