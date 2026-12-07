"""Estimator-level metrics: how well is the effect itself recovered?"""
from __future__ import annotations

import numpy as np
import pandas as pd


def pehe(tau_hat: np.ndarray, tau_true: np.ndarray) -> float:
    """Root mean squared error on the conditional effect."""
    tau_hat = np.asarray(tau_hat, float)
    tau_true = np.asarray(tau_true, float)
    return float(np.sqrt(np.mean((tau_hat - tau_true) ** 2)))


def ate_bias(tau_hat: np.ndarray, tau_true: np.ndarray) -> float:
    return float(np.mean(tau_hat) - np.mean(tau_true))


def rank_quality(tau_hat: np.ndarray, tau_true: np.ndarray) -> float:
    """Spearman correlation - the property that actually matters for targeting.

    A model can be biased on the level yet still order fields correctly, and
    ordering is what decides who gets advised to cut.
    """
    from scipy.stats import spearmanr
    r = spearmanr(tau_hat, tau_true).statistic
    return float(r) if np.isfinite(r) else np.nan


def toc_curve(tau_hat: np.ndarray, tau_true: np.ndarray,
              n_points: int = 20) -> pd.DataFrame:
    """Targeting Operator Characteristic.

    Fields are ranked by predicted effect ascending (least responsive first,
    i.e. best cut candidates). At each prefix q the mean *true* effect is
    reported. A useful model keeps that curve well below the overall mean.
    """
    tau_hat = np.asarray(tau_hat, float)
    tau_true = np.asarray(tau_true, float)
    order = np.argsort(tau_hat)
    rows = []
    for q in np.linspace(0.05, 1.0, n_points):
        k = max(int(q * len(order)), 1)
        idx = order[:k]
        rows.append({"q": q, "n": k,
                     "true_mean_in_prefix": float(tau_true[idx].mean()),
                     "overall_true_mean": float(tau_true.mean())})
    df = pd.DataFrame(rows)
    df["lift"] = df["overall_true_mean"] - df["true_mean_in_prefix"]
    return df


def rate_score(tau_hat: np.ndarray, tau_true: np.ndarray) -> float:
    """Area under the TOC lift curve - one number for targeting ability."""
    t = toc_curve(tau_hat, tau_true)
    return float(np.trapezoid(t["lift"].to_numpy(), t["q"].to_numpy()))


def compare_learners(cates: dict[str, np.ndarray],
                     tau_true: np.ndarray) -> pd.DataFrame:
    rows = []
    for name, c in cates.items():
        rows.append({
            "learner": name,
            "ate_hat": float(np.mean(c)),
            "ate_true": float(np.mean(tau_true)),
            "ate_bias": ate_bias(c, tau_true),
            "pehe": pehe(c, tau_true),
            "spearman": rank_quality(c, tau_true),
            "rate": rate_score(c, tau_true),
        })
    return pd.DataFrame(rows).sort_values("pehe").reset_index(drop=True)
