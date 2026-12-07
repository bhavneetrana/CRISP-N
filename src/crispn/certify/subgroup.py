"""Subgroup discovery and doubly-robust upper confidence bounds.

Why certification cannot be per-field
-------------------------------------
A field's *realised* yield loss contains weather, pest pressure and
measurement error that no covariate predicts. The doubly-robust pseudo-outcome
inherits all of it, inflated further by the inverse-propensity term, so its
conditional standard deviation on survey data is on the order of 1 t/ha. Any
interval honestly calibrated to cover an individual pseudo-outcome at 98%
confidence is therefore 2 t/ha wide - six times the 5% agronomic tolerance on a
6.5 t/ha crop. Individual-level certification is not a tuning problem
it is
ruled out by the noise.

What *is* identified at useful precision is the **conditional mean** effect over
a group of similar fields. Averaging m fields shrinks the standard error by
sqrt(m), so a group of a few hundred fields admits a bound an order of magnitude
tighter than the tolerance. This also matches how the advice is delivered:
extension services issue recommendations to field classes ("sandy, low-organic-
carbon fields in this district"), not to individually calibrated farms.

The procedure
-------------
1. On a *fit* split, train a CATE learner and then distil it into a shallow,
   human-readable decision tree over agronomic covariates. The tree is the
   subgroup definition
   its leaves are the field classes.
2. On a *held-out calibration* split, compute each leaf's doubly-robust group
   effect and a one-sided upper confidence bound. Discovering groups and
   estimating their effects on different data is what avoids the winner's curse
   - a leaf selected because it looked N-unresponsive would otherwise appear
   safer than it is.
3. Correct for multiplicity across all leaves and all doses, so the complete
   recommendation table is simultaneously valid.

The bound uses Student's t on the DR scores. Each leaf's score mean is an
average of independent, mean-tau influence-function contributions, so the
normal approximation is the standard one for AIPW estimators; the t quantile
adds a small-sample penalty, and leaves below ``min_leaf_for_bound`` are
refused outright rather than bounded on a handful of observations.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.tree import DecisionTreeRegressor, export_text


@dataclass
class SubgroupBound:
    leaf: int
    n: int
    dr_mean: float
    dr_se: float
    upper: float
    lower: float
    tau_hat_mean: float


@dataclass
class SubgroupModel:
    """A fitted subgroup partition with per-leaf DR bounds."""
    tree: DecisionTreeRegressor
    feature_names: list[str]
    bounds: dict[int, SubgroupBound]
    alpha: float
    n_tests: int
    min_leaf_for_bound: int
    calib_X: np.ndarray | None = None
    calib_psi: np.ndarray | None = None

    def assign(self, X: np.ndarray) -> np.ndarray:
        return self.tree.apply(np.asarray(X, float))

    def upper_for(self, X: np.ndarray) -> np.ndarray:
        """Per-row upper bound, +inf where the row's leaf was never certified."""
        leaves = self.assign(X)
        out = np.full(len(leaves), np.inf)
        for i, lf in enumerate(leaves):
            b = self.bounds.get(int(lf))
            if b is not None:
                out[i] = b.upper
        return out

    def upper_weighted(self, X_target: np.ndarray,
                       weights_fn) -> np.ndarray:
        """Per-row upper bound recomputed under covariate shift.

        The unweighted bound assumes the calibration fields and the fields being
        advised are drawn from the same distribution. Across regions they are
        not, so each calibration score is reweighted by the likelihood ratio
        ``w(x) = p_target(x) / p_source(x)`` and the leaf bound becomes a
        Hajek-weighted mean with a weighted standard error:

            mean_w = sum(w psi) / sum(w)
            var_w  = sum(w^2 (psi - mean_w)^2) / (sum w)^2

        Degrees of freedom come from the effective sample size
        ``ESS = (sum w)^2 / sum(w^2)``, not the raw count, because a leaf whose
        weight is concentrated on a handful of calibration fields carries far
        less information than its row count suggests. A leaf whose ESS falls
        below ``min_leaf_for_bound`` returns +inf and the field abstains, which
        is the behaviour that makes a transferred certificate fail safe.
        """
        X_target = np.asarray(X_target, float)
        out = np.full(len(X_target), np.inf)
        if self.calib_X is None or self.calib_psi is None:
            return out

        w_cal = np.asarray(weights_fn(self.calib_X), float)
        cal_leaves = self.tree.apply(self.calib_X)
        tgt_leaves = self.tree.apply(X_target)
        per_test_alpha = self.alpha / max(self.n_tests, 1)

        for lf in np.unique(tgt_leaves):
            m = cal_leaves == lf
            if m.sum() < 2:
                continue
            w = w_cal[m]
            psi = self.calib_psi[m]
            sw = w.sum()
            if sw <= 0:
                continue
            ess = sw ** 2 / max((w ** 2).sum(), 1e-12)
            if ess < self.min_leaf_for_bound:
                continue                      # too little effective information
            mean_w = float((w * psi).sum() / sw)
            var_w = float((w ** 2 * (psi - mean_w) ** 2).sum() / (sw ** 2))
            se_w = float(np.sqrt(max(var_w, 0.0)))
            df = max(ess - 1.0, 1.0)
            t = float(stats.t.ppf(1.0 - per_test_alpha, df=df))
            out[tgt_leaves == lf] = mean_w + t * se_w
        return out

    def leaf_table(self) -> pd.DataFrame:
        rows = [{
            "leaf": b.leaf, "n": b.n, "dr_mean": b.dr_mean, "dr_se": b.dr_se,
            "upper": b.upper, "lower": b.lower, "tau_hat_mean": b.tau_hat_mean,
        } for b in self.bounds.values()]
        return pd.DataFrame(rows).sort_values("upper").reset_index(drop=True)

    def rules(self, max_depth: int | None = None) -> str:
        return export_text(self.tree, feature_names=self.feature_names,
                           max_depth=max_depth or self.tree.get_depth(),
                           decimals=2)


def fit_subgroups(X_fit: np.ndarray, tau_fit: np.ndarray,
                  X_cal: np.ndarray, psi_cal: np.ndarray,
                  tau_cal: np.ndarray,
                  feature_names: list[str],
                  alpha: float,
                  n_tests: int = 1,
                  max_depth: int = 3,
                  min_samples_leaf: int = 300,
                  min_leaf_for_bound: int = 120,
                  seed: int = 0) -> SubgroupModel:
    """Distil a CATE model into a tree, then bound each leaf on held-out data.

    alpha is the *family* level
    it is divided by ``n_tests`` (leaves x doses)
    before the t quantile is taken, so the full table holds simultaneously.
    """
    X_fit = np.asarray(X_fit, float)
    X_cal = np.asarray(X_cal, float)
    tau_fit = np.asarray(tau_fit, float)
    psi_cal = np.asarray(psi_cal, float)
    tau_cal = np.asarray(tau_cal, float)

    tree = DecisionTreeRegressor(
        max_depth=max_depth, min_samples_leaf=min_samples_leaf,
        random_state=seed,
    ).fit(X_fit, tau_fit)

    per_test_alpha = alpha / max(n_tests, 1)
    leaves = tree.apply(X_cal)
    bounds: dict[int, SubgroupBound] = {}

    for lf in np.unique(leaves):
        m = leaves == lf
        n = int(m.sum())
        if n < min_leaf_for_bound:
            continue                      # refuse rather than bound on noise
        scores = psi_cal[m]
        mean = float(scores.mean())
        se = float(scores.std(ddof=1) / np.sqrt(n))
        t = float(stats.t.ppf(1.0 - per_test_alpha, df=n - 1))
        bounds[int(lf)] = SubgroupBound(
            leaf=int(lf), n=n, dr_mean=mean, dr_se=se,
            upper=mean + t * se, lower=mean - t * se,
            tau_hat_mean=float(tau_cal[m].mean()),
        )

    return SubgroupModel(tree=tree, feature_names=feature_names, bounds=bounds,
                         alpha=alpha, n_tests=n_tests,
                         min_leaf_for_bound=min_leaf_for_bound,
                         calib_X=X_cal, calib_psi=psi_cal)


def count_leaves(X: np.ndarray, tau: np.ndarray, max_depth: int,
                 min_samples_leaf: int, seed: int = 0) -> int:
    """Leaf count of the tree that would be grown - used to size the union bound
    before any bound is actually computed."""
    t = DecisionTreeRegressor(max_depth=max_depth,
                              min_samples_leaf=min_samples_leaf,
                              random_state=seed).fit(np.asarray(X, float),
                                                     np.asarray(tau, float))
    return int((t.tree_.children_left == -1).sum())
