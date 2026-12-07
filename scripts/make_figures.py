#!/usr/bin/env python3
"""Render the paper figures from the artifacts of a completed pipeline run.

Reads only CSVs, so it never refits anything: the figures and the tables are
guaranteed to show the same numbers.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

INK = "#1b2420"
GOOD = "#2e8b63"
BAD = "#c25a44"
MUTED = "#8a9a90"
plt.rcParams.update({
    "figure.dpi": 140, "savefig.dpi": 200, "font.size": 9,
    "axes.edgecolor": MUTED, "axes.labelcolor": INK, "text.color": INK,
    "xtick.color": INK, "ytick.color": INK, "axes.spines.top": False,
    "axes.spines.right": False, "savefig.bbox": "tight",
    "figure.facecolor": "white",
})


def _read(d: Path, name: str) -> pd.DataFrame | None:
    p = d / name
    return pd.read_csv(p) if p.exists() else None


def frontier(d: Path, out: Path) -> str | None:
    df = _read(d, "cmsr_frontier.csv")
    if df is None:
        return None
    fig, ax = plt.subplots(figsize=(5.2, 3.0))
    labels = ["none" if c == 0 else f"{int(100*c)}%" for c in df["cmsr"]]
    colors = [MUTED if c == 0 else GOOD for c in df["cmsr"]]
    ax.bar(labels, 100 * df["share"], color=colors, width=.68)
    for x, v in zip(labels, 100 * df["share"], strict=False):
        ax.text(x, v + 1.1, f"{v:.1f}%", ha="center", fontsize=8)
    ax.set_xlabel("certified maximum safe reduction")
    ax.set_ylabel("share of fields (%)")
    ax.set_title("Where the certified frontier lands", loc="left", fontsize=10)
    ax.set_ylim(0, 100 * df["share"].max() + 9)
    fig.savefig(out / "fig_frontier.png")
    plt.close(fig)
    return "fig_frontier.png"


def bounds_vs_tolerance(d: Path, out: Path) -> str | None:
    df = _read(d, "cmsr_by_dose.csv")
    if df is None:
        return None
    fig, ax = plt.subplots(figsize=(5.4, 3.1))
    x = 100 * df["dose"]
    ax.plot(x, 100 * df["rel_upper"], "o-", color=BAD, lw=1.6,
            label="upper bound on loss")
    ax.plot(x, 100 * df["tau_hat_t_ha"] / (df["group_upper_t_ha"]
            / df["rel_upper"]).replace(0, pd.NA),
            "s--", color=MUTED, lw=1.3, label="point estimate")
    ax.axhline(5.0, color=GOOD, lw=1.4, ls=":", label="tolerance (5%)")
    ax.set_xlabel("granular urea withdrawn (%)")
    ax.set_ylabel("yield loss (% of predicted yield)")
    ax.set_title("A guarantee costs more than a point estimate",
                 loc="left", fontsize=10)
    ax.legend(frameon=False, fontsize=8)
    fig.savefig(out / "fig_bounds.png")
    plt.close(fig)
    return "fig_bounds.png"


def width_ratio(d: Path, out: Path) -> str | None:
    df = _read(d, "individual_coverage.csv")
    if df is None:
        return None
    fig, ax = plt.subplots(figsize=(5.2, 3.0))
    x = 100 * df["dose"]
    ax.bar(x, df["width_ratio"], width=3.4, color=BAD, alpha=.85)
    for xi, v in zip(x, df["width_ratio"], strict=False):
        ax.text(xi, v + .3, f"{v:.1f}x", ha="center", fontsize=8)
    ax.axhline(1.0, color=GOOD, lw=1.2)
    ax.set_xlabel("granular urea withdrawn (%)")
    ax.set_ylabel("individual bound / class bound")
    ax.set_title("Why certification is per field class", loc="left", fontsize=10)
    ax.set_ylim(0, df["width_ratio"].max() + 2.6)
    fig.savefig(out / "fig_width_ratio.png")
    plt.close(fig)
    return "fig_width_ratio.png"


def policy(d: Path, out: Path) -> str | None:
    df = _read(d, "policy_value.csv")
    if df is None:
        return None
    df = df[df["policy"] != "status_quo"]
    fig, ax = plt.subplots(figsize=(5.6, 3.1))
    idx = range(len(df))
    w = .38
    ax.bar([i - w / 2 for i in idx], df["mean_n_saved_kg_ha"], width=w,
           color=GOOD, label="N saved (kg/ha)")
    ax2 = ax.twinx()
    ax2.bar([i + w / 2 for i in idx], 100 * df["share_losing_over_5pct"],
            width=w, color=BAD, label="fields losing >5% (%)")
    ax2.spines["right"].set_visible(True)
    ax.set_xticks(list(idx))
    ax.set_xticklabels([p.replace("_", "\n") for p in df["policy"]], fontsize=7.5)
    ax.set_ylabel("nitrogen saved (kg/ha)", color=GOOD)
    ax2.set_ylabel("fields losing >5% yield (%)", color=BAD)
    ax.set_title("Certification keeps most of the saving and far less of the harm",
                 loc="left", fontsize=10)
    fig.savefig(out / "fig_policy.png")
    plt.close(fig)
    return "fig_policy.png"


def learners(d: Path, out: Path) -> str | None:
    df = _read(d, "learner_comparison.csv")
    if df is None or "pehe" not in df:
        return None
    df = df.sort_values("pehe")
    fig, ax = plt.subplots(figsize=(5.8, 3.2))
    colors = [MUTED if k == "predictive" else GOOD for k in df["kind"]]
    ax.barh(df["learner"], df["pehe"], color=colors)
    ax.invert_yaxis()
    ax.set_xlabel("PEHE (lower is better)")
    ax.set_title("Estimator quality — green causal, grey predictive",
                 loc="left", fontsize=10)
    fig.savefig(out / "fig_learners.png")
    plt.close(fig)
    return "fig_learners.png"


def confounding(d: Path, out: Path) -> str | None:
    df = _read(d, "confounding_sweep.csv")
    if df is None or df.empty:
        return None
    fig, ax = plt.subplots(figsize=(5.2, 3.0))
    ax.plot(df["hidden_confounding"], 100 * df["group_coverage"], "o-",
            color=GOOD, label="class coverage")
    if "class_fcr" in df:
        ax.plot(df["hidden_confounding"], 100 * df["class_fcr"], "s--",
                color=BAD, label="false certification")
    ax.axhline(90, color=MUTED, ls=":", lw=1.2)
    ax.set_xlabel("strength of unmeasured confounding")
    ax.set_ylabel("%")
    ax.set_title("How fast the guarantee degrades", loc="left", fontsize=10)
    ax.legend(frameon=False, fontsize=8)
    fig.savefig(out / "fig_confounding.png")
    plt.close(fig)
    return "fig_confounding.png"


def transfer(d: Path, out: Path) -> str | None:
    df = _read(d, "transfer_leave_one_region_out.csv")
    if df is None or df.empty or "weighted" not in df:
        return None
    piv = df.pivot_table(index="held_out_region", columns="weighted",
                         values="mean_cmsr")
    fig, ax = plt.subplots(figsize=(5.8, 3.2))
    piv.plot(kind="bar", ax=ax, color=[MUTED, GOOD], width=.74)
    ax.set_xlabel("held-out region")
    ax.set_ylabel("mean certified cut")
    ax.set_title("Cross-region transfer, unweighted vs shift-weighted",
                 loc="left", fontsize=10)
    ax.legend(["unweighted", "shift-weighted"], frameon=False, fontsize=8)
    plt.setp(ax.get_xticklabels(), rotation=22, ha="right", fontsize=7.5)
    fig.savefig(out / "fig_transfer.png")
    plt.close(fig)
    return "fig_transfer.png"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--artifacts", default="artifacts")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    d = Path(a.artifacts)
    out = Path(a.out or d / "figures")
    out.mkdir(parents=True, exist_ok=True)

    made = []
    for fn in (frontier, bounds_vs_tolerance, width_ratio, policy, learners,
               confounding, transfer):
        try:
            name = fn(d, out)
            if name:
                made.append(name)
        except Exception as exc:                 # noqa: BLE001
            print(f"  skipped {fn.__name__}: {exc}")
    print(f"wrote {len(made)} figures to {out}")
    for m in made:
        print("  ", m)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
