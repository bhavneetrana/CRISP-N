"""Benchmark draws for the replicated study, with stress scenarios.

Every draw has a *survey* (what the method sees) and a fresh *deployment*
population from the same environment, on which certificates are scored. Truth is
the closed-form response at each field's own rate, so it is never estimated.

Scenarios change one thing at a time:
    base              Mitscherlich response, Gaussian noise, no hidden confounder
    quadratic         quadratic-plateau response
    linear            linear-plateau response (a kink at the optimum)
    heavy             Student-t(3) noise with the same variance
    hidden+x/hidden-x an unrecorded skill variable raises yield and raises (+)
                      or lowers (-) the nitrogen rate
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .synthetic import SyntheticSpec, generate

SCENARIOS = {
    "base": {}, "quadratic": {"response": "quadratic"},
    "linear": {"response": "linear"}, "heavy": {"noise": "heavy"},
    "hidden+0.3": {"hidden": 0.3}, "hidden+0.6": {"hidden": 0.6},
    "hidden-0.3": {"hidden": -0.3}, "hidden-0.6": {"hidden": -0.6},
}


class Truth:
    """Closed-form yield response for the fields of one frame."""

    def __init__(self, df: pd.DataFrame, response: str = "mitscherlich"):
        self.ymax = df["_oracle_ymax"].to_numpy()
        self.k = df["_oracle_k"].to_numpy()
        self.n0 = df["_oracle_n0"].to_numpy()
        self.split = 0.055 * (df["n_splits"].to_numpy() - 1)
        self.kind = response

    def __call__(self, n):
        n = np.clip(np.asarray(n, float), 0, None)
        if self.kind == "mitscherlich":
            return self.ymax * (1 - np.exp(-self.k * (n + self.n0))) + self.split
        zero = self.ymax * (1 - np.exp(-self.k * self.n0))
        reach = 3.6 if self.kind == "quadratic" else 3.0
        n_opt = np.clip(reach / self.k - self.n0, 40, 320)
        u = np.clip(1 - n / n_opt, 0, None)
        gap = self.ymax - zero
        return (self.ymax - gap * (u ** 2 if self.kind == "quadratic" else u)
                + self.split)


def draw(seed: int, n_survey: int = 31483, n_deploy: int = 60000,
         scenario: str = "base"):
    """Return (survey frame, deployment frame, response kind)."""
    opt = SCENARIOS[scenario]
    n = n_survey + n_deploy
    df = generate(SyntheticSpec(n_fields=n, seed=seed,
                                hidden_confounding=opt.get("hidden", 0.0)))
    kind = opt.get("response", "mitscherlich")
    if kind != "mitscherlich" or opt.get("noise") == "heavy":
        eps = df["yield_t_ha"].to_numpy() - df["_oracle_structural"].to_numpy()
        if opt.get("noise") == "heavy":
            rng = np.random.default_rng(seed + 77)
            eps = rng.standard_t(3, n) / np.sqrt(3) * np.std(eps)
        structural = Truth(df, kind)(df["n_rate_kg_ha"])
        df["_oracle_structural"] = structural
        df["yield_t_ha"] = np.clip(structural + eps, 0.25, None)
    return (df.iloc[:n_survey].reset_index(drop=True),
            df.iloc[n_survey:].reset_index(drop=True), kind)
