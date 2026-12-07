"""One-sided conformal upper bounds on a conditional average treatment effect.

The certificate only ever needs an *upper* bound: "the yield you lose is at most
this much". Spending the error budget on one tail rather than two gives a
materially tighter bound at the same confidence, which translates directly into
more fields certified.

Validity
--------
The effect ``tau(x)`` is never observed, so conformal calibration is run on the
doubly-robust pseudo-outcome

    psi_i = mu1 - mu0 + T(Y - mu1)/e - (1-T)(Y - mu0)/(1-e),

which satisfies ``E[psi | X = x] = tau(x)`` when the nuisances are consistent.
A conformal interval calibrated to cover ``psi`` therefore covers ``tau`` plus
the extra conditional noise of the pseudo-outcome, i.e. it is **conservative**
for ``tau`` (Alaa, Ahmad & van der Schaar, NeurIPS 2023). This conservativeness
is a property worth measuring rather than assuming, so the evaluation reports
coverage against the known truth on synthetic data, where it should exceed
nominal.

Two score functions
-------------------
``absolute``  s = psi - tauhat(x). One global width - simple and robust.
``cqr``       s = psi - qhat(x), where qhat is a gradient-boosted quantile
              regression of psi on x at level 1-alpha. The width then adapts to
              the local noise, which matters here because pseudo-outcome
              variance explodes where the propensity is extreme. Adaptive
              widths are what let the method abstain on hard fields instead of
              issuing one uniformly useless bound everywhere.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from lightgbm import LGBMRegressor

QUANTILE_KW = dict(n_estimators=500, learning_rate=0.05, num_leaves=31,
                   min_child_samples=40, verbosity=-1)


def conformal_quantile(scores: np.ndarray, alpha: float) -> float:
    """Finite-sample conformal quantile: the ceil((n+1)(1-alpha))-th order statistic.

    The (n+1) correction is what makes coverage hold in finite samples rather
    than only asymptotically. If the required order statistic exceeds n the
    calibration set is too small for this alpha and the function returns +inf,
    which propagates into an abstention instead of a false certificate.
    """
    s = np.sort(np.asarray(scores, dtype=float))
    n = len(s)
    if n == 0:
        return float("inf")
    k = int(np.ceil((n + 1) * (1.0 - alpha)))
    if k > n:
        return float("inf")
    return float(s[k - 1])


@dataclass
class OneSidedConformal:
    """Calibrated upper bound on tau(x)."""
    alpha: float = 0.10
    score: str = "cqr"            # "cqr" | "absolute"
    seed: int = 0
    quantile_kw: dict = field(default_factory=dict)

    # fitted state
    q_: float = float("nan")
    n_calib_: int = 0
    qhat_model_: object | None = None

    def fit(self, X_cal: np.ndarray, psi_cal: np.ndarray,
            tauhat_cal: np.ndarray | None = None,
            X_fit: np.ndarray | None = None,
            psi_fit: np.ndarray | None = None):
        """Calibrate on held-out rows.

        absolute mode needs ``tauhat_cal`` (the point CATE on calibration rows).
        cqr mode needs ``X_fit``/``psi_fit`` - a *separate* split on which the
        quantile model is trained, so the calibration scores stay exchangeable.
        """
        X_cal = np.asarray(X_cal, float)
        psi_cal = np.asarray(psi_cal, float)
        self.n_calib_ = len(psi_cal)

        if self.score == "absolute":
            if tauhat_cal is None:
                raise ValueError("absolute score needs tauhat_cal")
            scores = psi_cal - np.asarray(tauhat_cal, float)
        elif self.score == "cqr":
            if X_fit is None or psi_fit is None:
                raise ValueError("cqr score needs X_fit and psi_fit")
            self.qhat_model_ = LGBMRegressor(
                objective="quantile", alpha=1.0 - self.alpha,
                random_state=self.seed,
                **{**QUANTILE_KW, **self.quantile_kw},
            ).fit(np.asarray(X_fit, float), np.asarray(psi_fit, float))
            scores = psi_cal - self.qhat_model_.predict(X_cal)
        else:
            raise ValueError("score must be 'cqr' or 'absolute'")

        self.scores_ = scores
        self.q_ = conformal_quantile(scores, self.alpha)
        return self

    def upper(self, X: np.ndarray,
              tauhat: np.ndarray | None = None) -> np.ndarray:
        """Upper confidence bound on tau for each row of X."""
        X = np.asarray(X, float)
        if self.score == "absolute":
            if tauhat is None:
                raise ValueError("absolute score needs tauhat at predict time")
            base = np.asarray(tauhat, float)
        else:
            base = self.qhat_model_.predict(X)
        return base + self.q_

    def lower(self, X: np.ndarray, tauhat: np.ndarray | None = None) -> np.ndarray:
        """Symmetric companion bound. Reported for context only - certification
        never relies on it, because a lower bound cannot establish safety."""
        X = np.asarray(X, float)
        if self.score == "absolute":
            base = np.asarray(tauhat, float)
        else:
            base = self.qhat_model_.predict(X)
        q_lo = conformal_quantile(-self.scores_, self.alpha)
        return base - q_lo
