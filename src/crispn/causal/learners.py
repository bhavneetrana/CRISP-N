"""CATE learners, all on one interface, plus the predictive baseline.

Sign convention everywhere in CRISP-N
-------------------------------------
T = 1 means "field keeps its full nitrogen", T = 0 means "field's nitrogen is
reduced by the dose". Therefore

    tau(x) = mu_1(x) - mu_0(x) = yield LOST by making the cut

so a *positive* tau is a cost and certification asks whether the *upper* bound
on tau is small. Getting this backwards silently inverts every certificate, so
the convention is asserted in the tests.

The line-up
-----------
``dr_lgbm``        DR-learner: regress the AIPW pseudo-outcome on x. Doubly
                   robust and the workhorse estimator.
``causal_forest``  EconML CausalForestDML - honest splitting, gives its own
                   asymptotic intervals for comparison with conformal ones.
``x_learner``      Good when the arms are very unbalanced, which the high doses are.
``t_learner``      Two separate outcome models
no regularisation sharing.
``s_learner``      One model with T as a feature
biased toward zero effect.
``dragonnet``      Deep learner with a propensity head and targeted regularisation.
``xgb_difference`` THE BASELINE THAT MATTERS. A pure yield predictor f(x, n),
                   evaluated at the two nitrogen levels and differenced. This is
                   the family used by the large survey studies, so the gap
                   between it and the causal learners is the paper's first
                   result rather than an implementation detail.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol

import numpy as np
from lightgbm import LGBMRegressor

from .dragonnet import DragonNet, DragonNetConfig
from .nuisance import LGBM_KW, Nuisances, cross_fit


class CATEModel(Protocol):
    def fit(self, X, T, Y): ...
    def predict_cate(self, X) -> np.ndarray: ...


# --------------------------------------------------------------------------- #
# Meta-learners built on cross-fitted nuisances
# --------------------------------------------------------------------------- #
@dataclass
class DRLearner:
    """Second-stage regression of the AIPW pseudo-outcome on the covariates."""
    n_folds: int = 5
    seed: int = 0
    clip: float = 0.02
    model_kw: dict = field(default_factory=dict)
    nuisances_: Nuisances | None = None

    def fit(self, X, T, Y):
        X = np.asarray(X, float)
        T = np.asarray(T).astype(int)
        Y = np.asarray(Y, float)
        self.nuisances_ = cross_fit(X, T, Y, self.n_folds, self.seed)
        psi = self.nuisances_.dr_pseudo_outcome(T, Y, self.clip)
        self.pseudo_outcome_ = psi
        self.model_ = LGBMRegressor(**{**LGBM_KW, **self.model_kw}).fit(X, psi)
        return self

    def predict_cate(self, X) -> np.ndarray:
        return self.model_.predict(np.asarray(X, float))


@dataclass
class TLearner:
    seed: int = 0

    def fit(self, X, T, Y):
        X = np.asarray(X, float)
        T = np.asarray(T).astype(int)
        Y = np.asarray(Y, float)
        self.m0_ = LGBMRegressor(**LGBM_KW).fit(X[T == 0], Y[T == 0])
        self.m1_ = LGBMRegressor(**LGBM_KW).fit(X[T == 1], Y[T == 1])
        return self

    def predict_cate(self, X) -> np.ndarray:
        X = np.asarray(X, float)
        return self.m1_.predict(X) - self.m0_.predict(X)


@dataclass
class SLearner:
    seed: int = 0

    def fit(self, X, T, Y):
        X = np.asarray(X, float)
        T = np.asarray(T).astype(float)
        self.m_ = LGBMRegressor(**LGBM_KW).fit(np.hstack([X, T[:, None]]),
                                               np.asarray(Y, float))
        return self

    def predict_cate(self, X) -> np.ndarray:
        X = np.asarray(X, float)
        one = np.ones((len(X), 1))
        zero = np.zeros((len(X), 1))
        return (self.m_.predict(np.hstack([X, one]))
                - self.m_.predict(np.hstack([X, zero])))


@dataclass
class XLearner:
    """Imputes the within-arm effect, then blends the two with the propensity."""
    n_folds: int = 5
    seed: int = 0

    def fit(self, X, T, Y):
        X = np.asarray(X, float)
        T = np.asarray(T).astype(int)
        Y = np.asarray(Y, float)
        nu = cross_fit(X, T, Y, self.n_folds, self.seed)
        self.nuisances_ = nu
        d1 = Y[T == 1] - nu.mu0[T == 1]          # treated: observed minus imputed control
        d0 = nu.mu1[T == 0] - Y[T == 0]          # control: imputed treated minus observed
        self.t1_ = LGBMRegressor(**LGBM_KW).fit(X[T == 1], d1)
        self.t0_ = LGBMRegressor(**LGBM_KW).fit(X[T == 0], d0)
        from lightgbm import LGBMClassifier
        self.e_ = LGBMClassifier(**LGBM_KW).fit(X, T)
        return self

    def predict_cate(self, X) -> np.ndarray:
        X = np.asarray(X, float)
        e = np.clip(self.e_.predict_proba(X)[:, 1], 0.02, 0.98)
        return e * self.t0_.predict(X) + (1 - e) * self.t1_.predict(X)


@dataclass
class CausalForest:
    """Thin wrapper over EconML's CausalForestDML."""
    n_folds: int = 5
    seed: int = 0
    n_estimators: int = 600

    def fit(self, X, T, Y):
        from econml.dml import CausalForestDML
        from lightgbm import LGBMClassifier
        X = np.asarray(X, float)
        T = np.asarray(T).astype(int)
        Y = np.asarray(Y, float)
        self.model_ = CausalForestDML(
            model_y=LGBMRegressor(**LGBM_KW),
            model_t=LGBMClassifier(**LGBM_KW),
            discrete_treatment=True,
            n_estimators=self.n_estimators,
            min_samples_leaf=25,
            honest=True,
            cv=self.n_folds,
            random_state=self.seed,
        ).fit(Y, T, X=X)
        return self

    def predict_cate(self, X) -> np.ndarray:
        return np.asarray(self.model_.effect(np.asarray(X, float))).ravel()

    def predict_interval(self, X, alpha: float = 0.10):
        lo, hi = self.model_.effect_interval(np.asarray(X, float), alpha=alpha)
        return np.asarray(lo).ravel(), np.asarray(hi).ravel()


@dataclass
class XGBDifference:
    """The predictive baseline: a yield model differenced across nitrogen.

    This is NOT a causal estimator. It is included because it is what the
    large-survey nitrogen studies effectively do, and quantifying its bias is
    the motivation for the whole pipeline.
    """
    seed: int = 0
    n_estimators: int = 700

    def fit(self, X, T, Y):
        from xgboost import XGBRegressor
        X = np.asarray(X, float)
        T = np.asarray(T).astype(float)
        self.model_ = XGBRegressor(
            n_estimators=self.n_estimators, max_depth=6, learning_rate=0.05,
            subsample=0.9, colsample_bytree=0.9, reg_lambda=1.0,
            random_state=self.seed, n_jobs=2, tree_method="hist",
        ).fit(np.hstack([X, T[:, None]]), np.asarray(Y, float))
        return self

    def predict_cate(self, X) -> np.ndarray:
        X = np.asarray(X, float)
        one = np.ones((len(X), 1))
        zero = np.zeros((len(X), 1))
        return (self.model_.predict(np.hstack([X, one]))
                - self.model_.predict(np.hstack([X, zero])))


@dataclass
class DragonNetLearner:
    seed: int = 0
    cfg: DragonNetConfig | None = None

    def fit(self, X, T, Y):
        cfg = self.cfg or DragonNetConfig(seed=self.seed)
        self.model_ = DragonNet(cfg).fit(X, T, Y)
        return self

    def predict_cate(self, X) -> np.ndarray:
        return self.model_.predict_cate(X)


REGISTRY = {
    "dr_lgbm": DRLearner,
    "t_learner": TLearner,
    "s_learner": SLearner,
    "x_learner": XLearner,
    "causal_forest": CausalForest,
    "dragonnet": DragonNetLearner,
    "xgb_difference": XGBDifference,
}

#: Learners that do not target a causal contrast. Reported separately so a
#: reader cannot mistake the baseline for a competing causal method.
PREDICTIVE_ONLY = frozenset({"xgb_difference", "s_learner"})


def build(name: str, seed: int = 0, **kw) -> CATEModel:
    if name not in REGISTRY:
        raise KeyError(f"unknown learner {name!r}; options: {sorted(REGISTRY)}")
    return REGISTRY[name](seed=seed, **kw)
