"""Cross-fitted nuisance estimation.

Everything downstream - the DR-learner, the doubly-robust policy value and the
conformal pseudo-outcomes - needs out-of-fold estimates of

    mu_0(x) = E[Y | T=0, X=x]      mu_1(x) = E[Y | T=1, X=x]
    e(x)    = P(T=1 | X=x)        (the propensity score)

Fitting these in-sample would leak the outcome into the pseudo-outcome and
destroy both the orthogonality of the DR score and the exchangeability that
conformal coverage relies on. K-fold cross-fitting is therefore not optional
here
it is what makes the guarantees meaningful.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from lightgbm import LGBMClassifier, LGBMRegressor
from sklearn.model_selection import StratifiedKFold

LGBM_KW = dict(n_estimators=400, learning_rate=0.05, num_leaves=31,
               min_child_samples=40, subsample=0.9, subsample_freq=1,
               colsample_bytree=0.9, verbosity=-1)


@dataclass
class Nuisances:
    mu0: np.ndarray
    mu1: np.ndarray
    e: np.ndarray
    folds: np.ndarray

    @property
    def tau_plugin(self) -> np.ndarray:
        return self.mu1 - self.mu0

    def dr_pseudo_outcome(self, T: np.ndarray, Y: np.ndarray,
                          clip: float = 0.02) -> np.ndarray:
        """Doubly-robust (AIPW) pseudo-outcome for the CATE.

        psi_i = mu1 - mu0
                + T_i (Y_i - mu1_i) / e_i
                - (1 - T_i)(Y_i - mu0_i) / (1 - e_i)

        E[psi | X] = tau(X) if either the outcome models or the propensity model
        is correct, which is why a single misspecified component does not bias
        the certificate.
        """
        e = np.clip(self.e, clip, 1.0 - clip)
        return (self.mu1 - self.mu0
                + T * (Y - self.mu1) / e
                - (1 - T) * (Y - self.mu0) / (1.0 - e))


def cross_fit(X: np.ndarray, T: np.ndarray, Y: np.ndarray,
              n_folds: int = 5, seed: int = 0,
              outcome_kw: dict | None = None,
              propensity_kw: dict | None = None) -> Nuisances:
    X = np.asarray(X, dtype=float)
    T = np.asarray(T).astype(int)
    Y = np.asarray(Y, dtype=float)
    n = len(Y)
    mu0 = np.zeros(n)
    mu1 = np.zeros(n)
    e = np.zeros(n)
    folds = np.zeros(n, int)

    okw = {**LGBM_KW, **(outcome_kw or {})}
    pkw = {**LGBM_KW, **(propensity_kw or {})}

    skf = StratifiedKFold(n_splits=n_folds, shuffle=True, random_state=seed)
    for k, (tr, te) in enumerate(skf.split(X, T)):
        folds[te] = k
        prop = LGBMClassifier(**pkw).fit(X[tr], T[tr])
        e[te] = prop.predict_proba(X[te])[:, 1]

        for arm, store in ((0, mu0), (1, mu1)):
            idx = tr[T[tr] == arm]
            if len(idx) < 30:                      # degenerate arm in this fold
                store[te] = Y[tr].mean()
                continue
            store[te] = LGBMRegressor(**okw).fit(X[idx], Y[idx]).predict(X[te])

    return Nuisances(mu0=mu0, mu1=mu1, e=e, folds=folds)


def overlap_diagnostics(e: np.ndarray, T: np.ndarray) -> dict:
    """Numbers a reviewer will ask for: how badly does positivity hold?"""
    e = np.asarray(e)
    T = np.asarray(T).astype(int)
    return {
        "e_min": float(e.min()),
        "e_max": float(e.max()),
        "share_e_below_0.05": float((e < 0.05).mean()),
        "share_e_above_0.95": float((e > 0.95).mean()),
        "treated_mean_e": float(e[T == 1].mean()) if (T == 1).any() else float("nan"),
        "control_mean_e": float(e[T == 0].mean()) if (T == 0).any() else float("nan"),
        "ess_treated": float((e[T == 1] ** -1).sum() ** 2
                             / ((e[T == 1] ** -2).sum() + 1e-12)),
    }
