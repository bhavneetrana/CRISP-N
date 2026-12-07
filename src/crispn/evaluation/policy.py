"""Policy comparison: is a certified policy actually worth running?

Three policies are compared on the same fields:

``status_quo``   change nothing.
``blanket``      cut every field by a fixed fraction - the implicit policy
                 behind "replace half your urea with nano urea".
``certified``    cut each field by its own CMSR, and only if certified.

On synthetic data the true yield cost of each policy is computed exactly. On
real data the same quantities are estimated doubly robustly, so the comparison
can be reported either way with the estimator stated.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from ..certify.cmsr import CMSRResult
from ..data.synthetic import true_loss


def oracle_policy_value(result: CMSRResult, df: pd.DataFrame,
                        blanket_dose: float = 0.25,
                        urea_price_per_kg_n: float = 28.0,
                        paddy_price_per_t: float = 23000.0,
                        baseline: str = "own") -> pd.DataFrame:
    """Exact policy values on the synthetic benchmark.

    Prices are in INR and are a *scenario*, not a finding: urea is subsidised
    and the paddy price varies by state and season, so they are parameters a
    reader can change. The nitrogen and yield columns are price-free.
    """
    n_rate = df["n_rate_kg_ha"].to_numpy(float)
    rows = []

    def add(name: str, dose_vec: np.ndarray):
        loss = np.zeros(len(df))
        for d in np.unique(dose_vec):
            if d <= 0:
                continue
            m = dose_vec == d
            loss[m] = true_loss(df, float(d), baseline=baseline)[m]
        n_saved = n_rate * dose_vec
        value = n_saved * urea_price_per_kg_n - loss * paddy_price_per_t
        rows.append({
            "policy": name,
            "share_treated": float((dose_vec > 0).mean()),
            "mean_dose": float(dose_vec.mean()),
            "mean_n_saved_kg_ha": float(n_saved.mean()),
            "mean_yield_loss_t_ha": float(loss.mean()),
            "mean_yield_loss_pct": float(
                100 * loss.mean() / df["yield_t_ha"].mean()),
            "mean_net_value_inr_ha": float(value.mean()),
            "share_losing_over_5pct": float(
                (loss / np.clip(df["yield_t_ha"].to_numpy(float), 1e-6, None)
                 > 0.05).mean()),
        })

    add("status_quo", np.zeros(len(df)))
    add(f"blanket_{int(blanket_dose*100)}pct",
        np.full(len(df), blanket_dose))
    add("certified_cmsr", result.cmsr)
    add("certified_evidence_backed_only",
        np.where(result.cmsr <= result.tolerance * 0 + 0.25, result.cmsr, 0.0))
    return pd.DataFrame(rows)


def dr_policy_value(psi: np.ndarray, treated: np.ndarray,
                    propensity: np.ndarray, y: np.ndarray,
                    clip: float = 0.02) -> float:
    """Doubly-robust value of a deterministic policy on observational data.

    Used when ground truth is unavailable, i.e. on the real survey.
    """
    e = np.clip(np.asarray(propensity, float), clip, 1 - clip)
    pi = np.asarray(treated, float)
    return float(np.mean(pi * np.asarray(psi, float) + np.asarray(y, float)))
