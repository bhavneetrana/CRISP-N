"""Weighted conformal prediction for cross-region transfer.

Plain split conformal assumes the calibration rows and the field being advised
are exchangeable. That assumption is exactly what fails when a model calibrated
in the Eastern Indo-Gangetic Plain is used to advise a field in the Bangladesh
delta: soils, rainfall and varietal mix all shift, so the nominal 90% bound can
cover far less than 90%.

Under covariate shift - the covariate distribution changes but the conditional
law of the effect given covariates does not - validity is restored by
reweighting the calibration scores by the likelihood ratio

    w(x) = p_target(x) / p_source(x)

(Tibshirani, Barber, Candes & Ramdas, NeurIPS 2019). The ratio is estimated with
a domain classifier: train d(x) = P(target | x) on source-vs-target covariates,
then w(x) = d(x) / (1 - d(x)) * n_source / n_target.

The weighted quantile puts a point mass ``w(x_test)`` at +infinity. When the
target point is so far outside the source support that this mass alone exceeds
the error budget, the quantile is +infinity and the method **abstains** - the
correct behaviour, and the reason a transferred certificate degrades into
silence rather than into a wrong answer.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from lightgbm import LGBMClassifier
from sklearn.model_selection import cross_val_predict

CLF_KW = dict(n_estimators=400, learning_rate=0.05, num_leaves=31,
              min_child_samples=40, verbosity=-1)


@dataclass
class ShiftWeights:
    """Likelihood-ratio weights from a cross-fitted domain classifier.

    The classifier also answers a prior question: **is the likelihood ratio
    defined at all?** Covariate-shift correction assumes source and target
    overlap in covariate space. If a classifier can tell them apart almost
    perfectly, there is no region of the space where both appear, the ratio
    diverges, and no reweighting can rescue the transfer.

    That case is not hypothetical here. Including a region indicator among the
    covariates makes source and target perfectly separable by construction, so
    every weight pins to the same clip bound and reweighting silently becomes a
    no-op - the failure looks like success. ``overlap_ok`` detects this and the
    certifier abstains instead.
    """
    seed: int = 0
    clip: tuple[float, float] = (0.02, 0.98)
    max_weight: float = 50.0
    auc_limit: float = 0.95
    """AUC above which source and target are treated as non-overlapping.

    Measured on the design columns the gate is allowed to see. Leaving the
    stratifying column in that set makes the test circular: see MaskedShift.
    """

    def fit(self, X_source: np.ndarray, X_target: np.ndarray):
        Xs = np.asarray(X_source, float)
        Xt = np.asarray(X_target, float)
        X = np.vstack([Xs, Xt])
        d = np.r_[np.zeros(len(Xs)), np.ones(len(Xt))]
        self.clf_ = LGBMClassifier(random_state=self.seed, **CLF_KW)
        # Cross-fitted so in-sample optimism does not shrink the weights.
        probs = cross_val_predict(self.clf_, X, d, cv=5, method="predict_proba")[:, 1]
        self.clf_.fit(X, d)
        self.ratio_const_ = len(Xs) / max(len(Xt), 1)
        self.auc_ = _auc(d, probs)
        # Share of calibration rows whose weight sits on the clip bound. When
        # almost all of them do, the weights carry no information.
        p_src = np.clip(probs[:len(Xs)], *self.clip)
        self.share_clipped_ = float(
            ((p_src <= self.clip[0] + 1e-9) | (p_src >= self.clip[1] - 1e-9)).mean())
        # Kish effective sample size of the calibration weights. A conformal
        # quantile taken over n rows whose weight is concentrated on a few of
        # them is really taken over ESS rows, so ESS - not n - says how much
        # calibration data the bound actually rests on.
        w_src = np.clip((p_src / (1.0 - p_src)) * self.ratio_const_,
                        1e-6, self.max_weight)
        self.n_calib_ = int(len(Xs))
        ss = float(np.sum(w_src ** 2))
        self.ess_ = float(w_src.sum() ** 2 / ss) if ss > 0 else float("nan")
        self.overlap_ok_ = bool(
            np.isfinite(self.auc_) and self.auc_ < self.auc_limit
            and self.share_clipped_ < 0.90)
        return self

    @property
    def diagnostics(self) -> dict:
        ess = getattr(self, "ess_", float("nan"))
        n_cal = getattr(self, "n_calib_", 0)
        return {"domain_auc": self.auc_,
                "share_clipped": getattr(self, "share_clipped_", float("nan")),
                "ess": ess,
                "n_calib": n_cal,
                "ess_frac": (ess / n_cal) if n_cal else float("nan"),
                "overlap_ok": getattr(self, "overlap_ok_", False)}

    def weights(self, X: np.ndarray) -> np.ndarray:
        p = np.clip(self.clf_.predict_proba(np.asarray(X, float))[:, 1], *self.clip)
        w = (p / (1.0 - p)) * self.ratio_const_
        return np.clip(w, 1e-6, self.max_weight)


class MaskedShift:
    """A fitted ShiftWeights that sees only some of the design columns.

    The gate asks whether calibration and target fields are distinguishable.
    If the column that defines the split is itself a feature - the region
    one-hot, in leave-one-region-out - the classifier separates them perfectly
    whatever the agronomy, the AUC is 1 by construction and the test answers a
    question nobody asked. Masking those columns leaves the test measuring
    covariate shift rather than the label it was given.

    Call sites pass this object where a ShiftWeights went, so it exposes the
    same surface and applies the mask on the way in.
    """

    def __init__(self, inner: ShiftWeights, cols: np.ndarray,
                 excluded: list[str] | None = None):
        self.inner = inner
        self.cols = np.asarray(cols, int)
        self.excluded = list(excluded or [])

    def weights(self, X: np.ndarray) -> np.ndarray:
        return self.inner.weights(np.asarray(X, float)[:, self.cols])

    @property
    def overlap_ok_(self) -> bool:
        return self.inner.overlap_ok_

    @property
    def auc_(self) -> float:
        return self.inner.auc_

    @property
    def diagnostics(self) -> dict:
        d = dict(self.inner.diagnostics)
        d["shift_features_masked"] = len(self.excluded)
        return d


def _auc(y: np.ndarray, s: np.ndarray) -> float:
    y = np.asarray(y)
    s = np.asarray(s)
    pos, neg = s[y == 1], s[y == 0]
    if len(pos) == 0 or len(neg) == 0:
        return float("nan")
    order = np.argsort(np.r_[pos, neg])
    ranks = np.empty(len(order), float)
    ranks[order] = np.arange(1, len(order) + 1)
    return float((ranks[:len(pos)].sum() - len(pos) * (len(pos) + 1) / 2)
                 / (len(pos) * len(neg)))


def weighted_conformal_quantile(scores: np.ndarray, weights: np.ndarray,
                                alpha: float,
                                test_weights: np.ndarray) -> np.ndarray:
    """Per-test-point weighted conformal quantile.

    For a test point with weight ``wt`` the calibration weights are normalised
    over ``sum(w) + wt`` and the quantile is the smallest score whose cumulative
    normalised weight reaches ``1 - alpha``. Returns +inf where the budget is
    exhausted by the point mass at infinity, which signals abstention.
    """
    scores = np.asarray(scores, float)
    weights = np.asarray(weights, float)
    order = np.argsort(scores)
    s_sorted = scores[order]
    w_sorted = weights[order]
    cum = np.cumsum(w_sorted)
    total = cum[-1] if len(cum) else 0.0

    tw = np.asarray(test_weights, float)
    target = (1.0 - alpha) * (total + tw)                 # per test point
    idx = np.searchsorted(cum, target, side="left")
    out = np.full(len(tw), np.inf)
    ok = idx < len(s_sorted)
    out[ok] = s_sorted[idx[ok]]
    return out


@dataclass
class WeightedOneSidedConformal:
    """One-sided conformal upper bound that stays valid under covariate shift."""
    alpha: float = 0.10
    seed: int = 0

    def fit(self, X_cal: np.ndarray, psi_cal: np.ndarray,
            qhat_cal: np.ndarray, shift: ShiftWeights):
        self.scores_ = np.asarray(psi_cal, float) - np.asarray(qhat_cal, float)
        self.w_cal_ = shift.weights(X_cal)
        self.shift_ = shift
        self.n_calib_ = len(self.scores_)
        return self

    def upper(self, X: np.ndarray, qhat: np.ndarray) -> np.ndarray:
        w_test = self.shift_.weights(X)
        q = weighted_conformal_quantile(self.scores_, self.w_cal_,
                                        self.alpha, w_test)
        self.last_q_ = q
        return np.asarray(qhat, float) + q
