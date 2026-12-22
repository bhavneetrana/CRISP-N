"""Draw the two figures of the paper from results/replicates.

    python paper/make_figures.py      # writes paper/fig_tree.pdf, paper/fig_size_guard.pdf

Figure 1 is one example survey (seed 5000, results/replicates/example_tree.json,
made by scripts/make_example_tree.py). Figure 2 is computed from the stored
replicate records.
"""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyBboxPatch

P = Path(__file__).resolve().parent
R = P.parent / "results" / "replicates"
GREEN, ORANGE, RED, GREY, DARK = "#2E6B57", "#D98A2B", "#9B2D20", "#6B6B6B", "#222222"

plt.rcParams.update({
    "font.family": ["Liberation Serif", "DejaVu Serif"], "pdf.fonttype": 42, "ps.fonttype": 42,
    "font.size": 9, "axes.labelsize": 9, "axes.titlesize": 9, "xtick.labelsize": 7,
    "ytick.labelsize": 7, "legend.fontsize": 8, "axes.spines.top": False,
    "axes.spines.right": False, "savefig.dpi": 400, "savefig.bbox": "tight",
    "xtick.direction": "out", "ytick.direction": "out", "axes.titleweight": "normal",
    "axes.titlelocation": "left",
})


def load(name):
    f = R / f"{name}.jsonl"
    return [json.loads(s) for s in f.read_text().splitlines()] if f.exists() else []


def mean_of(rows, pol, key):
    v = [r["policy"][pol][key] for r in rows if pol in r["policy"]]
    return float(np.mean(v)) if v else float("nan")


# ------------------------------------------------------------------- figure 1
def draw_tree():
    ex = json.load(open(R / "example_tree.json"))
    nodes = {n["id"]: n for n in ex["nodes"]}
    leaves = {int(k): v for k, v in ex["leaves"].items()}
    letters = {}

    def label(n):
        f, thr = n["feat"], n["thr"]
        if f == "soil_oc":
            return f"SOC\n> {thr:.2f}?"
        if f == "soil_ph":
            return f"Soil pH\n> {thr:.1f}?"
        if f.startswith("region="):
            name = f.split("=", 1)[1]
            letters.setdefault(name, "ABCDEF"[len(letters)])
            return f"Region\n{letters[name]}?"
        if f.startswith("variety_type="):
            return "Improved\nvariety?" if f.endswith("improved") else f"{f.split('=')[1].title()}\nvariety?"
        name = f.replace("_mm", "").replace("_", " ")
        return name + (f"\n> {thr:.0f}?" if thr >= 100 else f"\n> {thr:.2f}?")

    order, pos = [], {}

    def walk(i, depth):
        n = nodes[i]
        if n["left"] < 0:
            order.append(i)
            pos[i] = (depth, len(order) - 1)
            return len(order) - 1
        a, b = walk(n["left"], depth + 1), walk(n["right"], depth + 1)
        pos[i] = (depth, (a + b) / 2)
        return (a + b) / 2

    walk(0, 0)
    pos = {k: (1.55 * d, y) for k, (d, y) in pos.items()}
    depth = max(d for d, _ in pos.values())
    nl = len(order)
    fig, ax = plt.subplots(figsize=(3.5, 0.55 * nl + 0.55))
    ax.set_xlim(-0.6, depth + 4.7)
    ax.set_ylim(nl - 0.35, -1.1)
    ax.axis("off")
    for i, n in nodes.items():
        if n["left"] < 0:
            continue
        x, y = pos[i]
        for child, ans in ((n["left"], "no"), (n["right"], "yes")):
            cx, cy = pos[child]
            ax.plot([x + 0.46, x + 0.46, cx - 0.46 if nodes[child]["left"] >= 0 else cx - 0.05],
                    [y, cy, cy], color=GREY, lw=0.9, solid_capstyle="butt", zorder=1)
            ax.text(x + 0.52, cy - 0.04 if ans == "no" else cy + 0.04, ans, fontsize=6.5,
                    color=GREY, ha="left", va="bottom" if ans == "no" else "top")
        ax.add_patch(FancyBboxPatch((x - 0.46, y - 0.3), 0.92, 0.6, boxstyle="round,pad=0.02,rounding_size=0.06",
                                    fc="#EEF3F0", ec=GREY, lw=0.9, zorder=2))
        ax.text(x, y, label(n), fontsize=6.5, ha="center", va="center", color=DARK, zorder=3, linespacing=1.0)
    x0 = depth + 0.55
    heads = [("Certified\ncut", x0), ("With\nguard", x0 + 0.95), ("Upper\nbound", x0 + 1.85), ("True\nloss", x0 + 2.75), ("Field\nshare", x0 + 3.6)]
    for t, x in heads:
        ax.text(x + 0.3, -0.75, t, fontsize=7, ha="center", va="center", color=DARK, linespacing=1.0)
    for i in order:
        d, y = pos[i]
        v = leaves[i]
        ax.add_patch(FancyBboxPatch((x0 - 0.12, y - 0.27), 0.84, 0.54, boxstyle="round,pad=0.01,rounding_size=0.06",
                                    fc=GREEN if v["cut"] else "#BBBBBB", ec="none", zorder=2))
        ax.text(x0 + 0.3, y, f"{100 * v['cut']:.0f}%" if v["cut"] else "none", fontsize=8, ha="center",
                va="center", color="white", fontweight="bold", zorder=3)
        ax.text(x0 + 1.25, y, f"{100 * v['cut_guard2']:.0f}%" if v["cut_guard2"] else "none", fontsize=7,
                ha="center", va="center", color=GREEN if v["cut_guard2"] else GREY)
        ax.text(x0 + 2.15, y, f"{100 * v['bound']:.1f}%" if v["cut"] else "--", fontsize=7, ha="center", va="center", color=DARK)
        ax.text(x0 + 3.05, y, f"{100 * v['true']:.1f}%" if v["cut"] else "--", fontsize=7, ha="center", va="center", color=DARK)
        ax.text(x0 + 3.9, y, f"{100 * v['share']:.0f}%", fontsize=7, ha="center", va="center", color=DARK)
        ax.plot([pos[i][0] + 0.0, x0 - 0.04], [y, y], color=GREY, lw=0.0)
    return fig


# ------------------------------------------------------------------- figure 2
def draw_size():
    main, stress, size = load("main"), load("stress"), load("size")
    fig, (a, b) = plt.subplots(1, 2, figsize=(3.5, 2.25), gridspec_kw=dict(wspace=0.5))
    xs, seq, nog, orc = [], [], [], []
    for m in (4000, 8000, 16000):
        rs = [r for r in size if r["n_survey"] == m]
        if rs:
            xs.append(m)
            seq.append(mean_of(rs, "sequential", "n_saved"))
            nog.append(mean_of(rs, "sequential_nogate", "n_saved"))
            orc.append(mean_of(rs, "oracle_class", "n_saved"))
    xs.append(31483)
    seq.append(mean_of(main, "sequential", "n_saved"))
    nog.append(mean_of(main, "sequential_nogate", "n_saved"))
    orc.append(mean_of(main, "oracle_class", "n_saved"))
    ix = np.arange(len(xs))
    a.plot(ix, orc, "s--", color=GREY, ms=3.5, lw=1.2)
    a.plot(ix, nog, "o:", color=GREEN, ms=3, lw=1, alpha=0.8, mfc="white")
    a.plot(ix, seq, "o-", color=GREEN, ms=3.5, lw=1.6)
    a.set_xticks(ix, [f"{x // 1000}k" for x in xs])
    a.set_xlim(-0.35, len(xs) - 1 + 0.45)
    a.set_ylim(0, 62)
    a.set_xlabel("Fields in the survey")
    a.set_ylabel("N released (kg/ha)")
    a.set_title("(a) Survey size", fontsize=9, pad=4)
    a.text(len(xs) - 1.05, orc[-1] + 3, "Oracle", color=GREY, fontsize=8, ha="right", va="bottom")
    a.text(len(xs) - 1.0, seq[-1] - 7, "CRISP-N", color=GREEN, fontsize=8, ha="right", va="top")
    ks = [0.0, 1.0, 1.5, 2.0]
    pol = ["sequential", "guard1", "guard1.5", "guard2"]
    series = [("no bias", [r for r in main], GREEN, "o", 0), ("$-0.3$", [r for r in stress if r["scenario"] == "hidden-0.3"], ORANGE, "D", 1),
              ("$-0.6$", [r for r in stress if r["scenario"] == "hidden-0.6"], RED, "^", 2)]
    ends = {}
    for name, rs, col, mk, _ in series:
        y = [100 * np.mean([r["policy"][p]["any_false"] for r in rs]) for p in pol]
        b.plot(ks, y, marker=mk, color=col, ms=3.5, lw=1.5)
        ends[name] = (y[-1], col)
    b.text(0.45, 104, "$-0.6$", color=RED, fontsize=8, ha="left", va="bottom")
    b.text(1.1, 31, "$-0.3$", color=ORANGE, fontsize=8, ha="left", va="bottom")
    b.text(0.45, 5, "no hidden bias", color=GREEN, fontsize=8, ha="left", va="bottom")
    b.axhline(10, color=DARK, ls=":", lw=0.9)
    b.set_xticks(ks, ["0", "1", "1.5", "2"])
    b.set_xlim(-0.15, 2.45)
    b.set_ylim(-4, 118)
    b.set_xlabel("Guard multiplier $k$")
    b.set_ylabel("Promise broken (%)")
    b.set_title("(b) Hidden bias", fontsize=9, pad=4)
    return fig


if __name__ == "__main__":
    for name, fn in (("fig_tree", draw_tree), ("fig_size_guard", draw_size)):
        f = fn()
        f.savefig(P / f"{name}.pdf")
        f.savefig(P / f"{name}.png", dpi=200)
        print("wrote", name)
