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


def dr_policy_value(y: np.ndarray, treated: np.ndarray,
                    propensity: np.ndarray, mu0: np.ndarray, mu1: np.ndarray,
                    policy: np.ndarray, clip: float = 0.02) -> dict:
    """Doubly-robust value of a deterministic policy on observational data.

    Used when ground truth is unavailable, i.e. on the real survey. For a policy
    ``pi(x)`` in {0, 1} choosing which arm a field should receive,

        V(pi) = E[ mu_pi(x) + 1{T = pi(x)} / P(T = pi(x) | x) * (Y - mu_pi(x)) ]

    which is consistent if either the outcome models or the propensity model is
    correct. Here arm 1 is "keep full nitrogen" and arm 0 is "cut", so a policy
    of all zeros values a blanket cut and all ones values the status quo.

    Returns the value, its standard error and the effective sample size, because
    a DR value with a tiny effective sample is not a number to act on.
    """
    y = np.asarray(y, float)
    t = np.asarray(treated).astype(int)
    pi = np.asarray(policy).astype(int)
    e = np.clip(np.asarray(propensity, float), clip, 1.0 - clip)
    mu0 = np.asarray(mu0, float)
    mu1 = np.asarray(mu1, float)

    mu_pi = np.where(pi == 1, mu1, mu0)
    prob_pi = np.where(pi == 1, e, 1.0 - e)
    match = (t == pi).astype(float)

    scores = mu_pi + match / prob_pi * (y - mu_pi)
    n = len(scores)
    weights = match / prob_pi
    ess = float(weights.sum() ** 2 / max((weights ** 2).sum(), 1e-12))
    return {
        "value": float(scores.mean()),
        "se": float(scores.std(ddof=1) / np.sqrt(n)),
        "n": int(n),
        "effective_sample_size": ess,
    }


def break_even_tolerance(urea_price_per_kg_n: float = 28.0,
                         paddy_price_per_t: float = 23000.0,
                         mean_yield_t_ha: float = 6.5,
                         mean_n_rate_kg_ha: float = 140.0,
                         dose: float = 0.20) -> dict:
    """The tolerance at which a certified cut stops paying for itself.

    This is worth computing because it exposes a gap the agronomic framing
    hides. The 5% tolerance is an *equivalence margin* borrowed from the
    nano-urea meta-analysis: it marks where a yield difference stops being
    statistically detectable. It is not a profit threshold.

    At market paddy prices, 5% of a 6.5 t/ha crop is worth far more than the
    urea saved by a 20% cut. So a cut can be perfectly safe in the
    meta-analysis sense and still lose the farmer money. The private return and
    the public return diverge here: the gains from lower nitrogen use accrue
    largely to the subsidy bill and to avoided N2O and leaching, not to the
    farm's own margin.

    Returns the tolerance at which the two exactly balance, so a reader can see
    how much tighter a profit-driven certificate would have to be.
    """
    n_saved = mean_n_rate_kg_ha * dose
    urea_value = n_saved * urea_price_per_kg_n
    tol = urea_value / (paddy_price_per_t * mean_yield_t_ha)
    return {
        "dose": dose,
        "n_saved_kg_ha": n_saved,
        "urea_value_inr_ha": urea_value,
        "break_even_tolerance": tol,
        "break_even_tolerance_pct": 100 * tol,
        "agronomic_tolerance_pct": 5.0,
        "note": ("a profit-neutral certificate would need a tolerance about "
                 f"{5.0 / max(100 * tol, 1e-9):.1f}x tighter than the "
                 "agronomic equivalence margin"),
    }
