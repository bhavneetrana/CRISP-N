"""The predictive baseline that the literature actually uses.

Large nitrogen studies on farmer-survey data typically fit a flexible yield
model on *all* fields with the applied nitrogen rate as one feature among many,

    yhat = f(soil, weather, variety, management, n)

and then read a nitrogen recommendation off that surface - for example by
comparing predicted yield at the farmer's rate against predicted yield at a
lower rate, and concluding that the lower rate "does not compromise yield".

That procedure is not a causal estimator. The fitted surface absorbs the fact
that farmers who apply more nitrogen also tend to have better soils, more
irrigation and hybrid seed, so the partial slope in n is a mixture of the
agronomic nitrogen response and the selection pattern. Reporting how far this
surface departs from the known truth is the first result of the study, which is
why the baseline gets its own module rather than being hidden among the
meta-learners.

Two variants are provided:

``PredictiveYieldBaseline``        the procedure as described above.
``MatchedPredictiveBaseline``      the same model class, but restricted to the
                                   band-matched contrast sample. Isolates how
                                   much of the baseline's error comes from the
                                   model and how much from the design.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from xgboost import XGBRegressor

XGB_KW = dict(n_estimators=800, max_depth=6, learning_rate=0.05, subsample=0.9,
              colsample_bytree=0.9, reg_lambda=1.0, n_jobs=2,
              tree_method="hist")


@dataclass
class PredictiveYieldBaseline:
    """Fit yield ~ f(x, n) on every field, then difference across nitrogen."""
    seed: int = 0

    def fit(self, X_cov: np.ndarray, n_rate: np.ndarray, Y: np.ndarray):
        X_cov = np.asarray(X_cov, float)
        n_rate = np.asarray(n_rate, float).reshape(-1, 1)
        self.model_ = XGBRegressor(random_state=self.seed, **XGB_KW).fit(
            np.hstack([X_cov, n_rate]), np.asarray(Y, float))
        self.d_cov_ = X_cov.shape[1]
        return self

    def predict_yield(self, X_cov: np.ndarray, n_rate: np.ndarray) -> np.ndarray:
        X_cov = np.asarray(X_cov, float)
        n_rate = np.asarray(n_rate, float).reshape(-1, 1)
        return self.model_.predict(np.hstack([X_cov, n_rate]))

    def predict_loss(self, X_cov: np.ndarray, n_from: np.ndarray,
                     dose: float) -> np.ndarray:
        """Predicted yield lost by cutting `n_from` by `dose`.

        Positive = loss, matching the CRISP-N sign convention.
        """
        n_from = np.asarray(n_from, float)
        hi = self.predict_yield(X_cov, n_from)
        lo = self.predict_yield(X_cov, n_from * (1.0 - dose))
        return hi - lo

    def implied_safe_dose(self, X_cov: np.ndarray, n_from: np.ndarray,
                          dose_grid, tolerance: float) -> np.ndarray:
        """What dose this baseline would call safe - a point decision with no
        uncertainty attached, which is exactly the practice CRISP-N replaces."""
        X_cov = np.asarray(X_cov, float)
        n_from = np.asarray(n_from, float)
        base = self.predict_yield(X_cov, n_from)
        out = np.zeros(len(n_from))
        for d in sorted(dose_grid):
            rel = self.predict_loss(X_cov, n_from, d) / np.clip(base, 1e-6, None)
            out = np.where(rel <= tolerance, d, out)
        return out


@dataclass
class MatchedPredictiveBaseline(PredictiveYieldBaseline):
    """Identical model, fit only on the band-matched contrast rows."""
    pass
