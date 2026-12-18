"""One example survey (seed 5000, base scenario): the class tree and its certificates.

Writes results/replicates/example_tree.json, which the paper's Figure 1 draws.
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
import run_replicates as rr  # noqa: E402

from crispn.certify.shift_certifier import (  # noqa: E402
    ShiftCertConfig,
    ShiftCertifier,
    covariate_groups,
)
from crispn.data.stress import draw  # noqa: E402

SEED, ALPHA, EPS = 5000, 0.10, 0.05


def main():
    sv, dep, kind = draw(SEED, 31483, 60000, "base")
    spec, keep, names = rr.design(sv)
    X = spec.transform(sv)
    Xd = spec.transform(dep)
    nS, y = sv["n_rate_kg_ha"].to_numpy(), sv["yield_t_ha"].to_numpy()
    cfg = ShiftCertConfig(seed=SEED % 10_000, n_jobs=2)
    sh = ShiftCertifier(cfg).fit(X, nS, y, X[:, keep], names)
    sh.benchmark_bias(X, nS, y, covariate_groups(spec.names), X[:, keep])
    n, base, loss = rr.truth_table(dep, kind)
    g = sh.assign(Xd[:, keep])
    t = sh.tree_.tree_
    nodes = [dict(id=i, left=int(t.children_left[i]), right=int(t.children_right[i]),
                  feat=None if t.children_left[i] < 0 else names[t.feature[i]],
                  thr=float(t.threshold[i])) for i in range(t.node_count)]
    cut0 = sh.certify_classes("sequential")
    cut2 = sh.certify_classes("sequential", guard=2.0)
    leaves = {}
    for c in sh.classes_:
        m = g == c
        d0, d2 = cut0[int(c)], cut2[int(c)]
        yb = y[sh.cal_idx_][sh.cal_class_ == c].mean()

        def true_rel(d, m=m):
            return float(loss[d][m].mean() / base[m].mean()) if d else 0.0

        def bound(d, c=c, yb=yb):
            if not d:
                return 0.0
            mean, se, df = sh.cells_[c, d]
            q = stats.t.ppf(1 - ALPHA / len(sh.classes_), df)
            return float((mean + q * se) / yb + EPS)

        leaves[int(c)] = dict(
            share=float(m.mean()), cut=float(d0), cut_guard2=float(d2),
            true=true_rel(d0), true_guard2=true_rel(d2),
            bound=bound(d0), bound_guard2=bound(d2),
            meanN=float(np.mean(n[m])), drivers=sh.drivers_)
    out = ROOT / "results" / "replicates" / "example_tree.json"
    out.write_text(json.dumps(dict(seed=SEED, nodes=nodes, leaves=leaves,
                                   col_names=names), indent=1))
    print(json.dumps(leaves, indent=1))


if __name__ == "__main__":
    main()
