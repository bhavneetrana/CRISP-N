"""Replicated evaluation behind every table of the paper.

    python scripts/run_replicates.py main     --reps 100
    python scripts/run_replicates.py stress   --reps 30
    python scripts/run_replicates.py size     --reps 40
    python scripts/run_replicates.py v1       --reps 40
    python scripts/run_replicates.py transfer --reps 8

Seeds start at 5000. Seeds 1000-1099 were the development surveys on which the
overlap gate and the guard were designed; none of them enters a reported number.

One JSON line per replicate goes to results/replicates/<study>.jsonl; a rerun
skips replicates that are already there.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import warnings
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np
from lightgbm import LGBMClassifier
from sklearn.metrics import roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
warnings.filterwarnings("ignore")

from crispn.certify.shift_certifier import (  # noqa: E402
    DOSES,
    ShiftCertConfig,
    ShiftCertifier,
    _Nuisance,
    covariate_groups,
)
from crispn.data.preprocess import DesignSpec  # noqa: E402
from crispn.data.stress import SCENARIOS, Truth, draw  # noqa: E402

EPS = 0.05
COVARIATES = ["n_splits", "p_rate_kg_ha", "k_rate_kg_ha", "zn_applied",
              "irrigation_count", "transplanting_doy", "rainfall_mm", "soil_ph",
              "soil_oc", "soil_sand", "soil_clay", "soil_cec", "soil_n",
              "field_size_ha"]
OUT = ROOT / "results" / "replicates"
FIRST_SEED = 5000
GUARDS = (1.0, 1.5, 2.0)
STRICT = (0.01, 0.02, 0.03, 0.04)
MIN_GROUP = 50


def design(sv, cats=("region", "variety_type", "year")):
    spec = DesignSpec.fit(sv, COVARIATES, list(cats))
    keep = [i for i, c in enumerate(spec.names)
            if not c.startswith("year") and "__other__" not in c]
    return spec, keep, [spec.names[i] for i in keep]


def truth_table(dep, kind):
    f = Truth(dep, kind)
    n = dep["n_rate_kg_ha"].to_numpy()
    base = f(n)
    return n, base, {d: base - f((1 - d) * n) for d in DOSES}


def score_policy(cut, groups, n, base, loss, eps=EPS):
    """Score issued cuts. A certificate is one (group, cut) pair: it is false
    when the true mean loss of the fields that received it exceeds tolerance."""
    lost = np.zeros(len(cut))
    for d in DOSES:
        m = np.isclose(cut, d)
        lost[m] = loss[d][m]
    n_cert = n_false = 0
    worst = 0.0
    for g in np.unique(groups):
        for d in np.unique(cut[(groups == g) & (cut > 0)]):
            m = (groups == g) & (cut == d)
            if m.sum() < MIN_GROUP:
                continue
            rel = lost[m].mean() / base[m].mean()
            n_cert += 1
            n_false += int(rel > eps)
            worst = max(worst, rel)
    return dict(certified=float((cut > 0).mean()), cut=float(cut.mean()),
                n_saved=float((cut * n).mean()),
                loss=float(lost.sum() / base.sum()),
                harmed=float((lost / base > eps).mean()),
                n_cert=n_cert, n_false=n_false, worst=float(worst),
                any_false=bool(n_false > 0))


def prefix_cut(ok):
    """Deepest dose with every smaller dose passing too. ok: (fields, doses)."""
    run = np.cumprod(ok.astype(int), axis=1).sum(axis=1)
    return np.r_[0.0, DOSES][run]


def one_new(args):
    seed, scenario, n_survey, n_jobs = args
    t0 = time.time()
    sv, dep, kind = draw(seed, n_survey, 60000, scenario)
    spec, keep, names = design(sv)
    X, Xd = spec.transform(sv), spec.transform(dep)
    nS, y = sv["n_rate_kg_ha"].to_numpy(), sv["yield_t_ha"].to_numpy()
    cfg = ShiftCertConfig(seed=seed % 10_000, n_jobs=n_jobs)
    sh = ShiftCertifier(cfg).fit(X, nS, y, X[:, keep], names)
    n, base, loss = truth_table(dep, kind)
    g = sh.assign(Xd[:, keep])
    row = dict(seed=seed, scenario=scenario, n_survey=n_survey,
               n_classes=len(sh.classes_), policy={}, cells=[])
    C, Cd = X[:, keep], Xd[:, keep]
    raw = sh._cells(sh.scores_, sh.cal_class_, gate=False)
    P = row["policy"]
    P["point"] = score_policy(sh.issue(Cd, "point", raw), g, n, base, loss)
    for rule in ("marginal", "bonferroni", "sequential"):
        P[rule] = score_policy(sh.issue(Cd, rule), g, n, base, loss)
        P[rule + "_nogate"] = score_policy(
            sh.issue(Cd, rule, raw), g, n, base, loss)
    if (scenario == "base" and n_survey == 31483) or scenario.startswith("hidden-"):
        sh.benchmark_bias(X, nS, y, covariate_groups(spec.names), C)
        row["drivers"] = sh.drivers_
        for k in GUARDS:
            P[f"guard{k:g}"] = score_policy(
                sh.issue(Cd, guard=k), g, n, base, loss)
        # a constant stricter test tolerance, the simple alternative; the score
        # is linear in the tolerance, so nothing has to be refitted
        row["strict"] = {}
        for e in STRICT:
            s = {d: v + (EPS - e) * y[sh.cal_idx_] for d, v in sh.scores_.items()}
            cut = sh.issue(Cd, cells=sh._cells(s, sh.cal_class_))
            row["strict"][f"{e:g}"] = dict(
                promise=score_policy(cut, g, n, base, loss),
                own=score_policy(cut, g, n, base, loss, e))

    # truth per class, and the best any rule could do with these classes
    oracle = np.zeros(len(dep))
    for c in sh.classes_:
        m = g == c
        best = 0.0
        alive = True
        for d in DOSES:
            rel = loss[d][m].mean() / base[m].mean()
            eta = loss[d][m].mean() - EPS * base[m].mean()
            mean, se, df = raw[c, d]
            r = sh.ratio_cal_[d][sh.cal_class_ == c]
            row["cells"].append(dict(
                c=int(c), d=d, share=float(m.mean()), rel=float(rel),
                eta=float(eta), mean=float(mean), se=float(se), df=float(df),
                ess=float(r.sum() ** 2 / (r ** 2).sum()),
                bias=None if sh.bias_ is None else sh.bias_[c, d],
                ybar=float(base[m].mean())))
            alive = alive and rel <= EPS
            best = d if alive else best
        oracle[m] = best
    row["policy"]["oracle_class"] = score_policy(oracle, g, n, base, loss)

    row["mean_yield"], row["mean_n"] = float(base.mean()), float(n.mean())
    if scenario != "base" or n_survey != 31483:
        row["seconds"] = time.time() - t0
        return row

    # field-level baselines from a yield surface fitted to the whole survey
    nu = _Nuisance(cfg, with_ratio=False).fit(X, nS, y)
    mu0 = nu.mu(Xd, n)
    mud = np.column_stack([nu.mu(Xd, (1 - d) * n) for d in DOSES])
    row["policy"]["surface"] = score_policy(
        prefix_cut(mud >= (1 - EPS) * mu0[:, None]), g, n, base, loss)
    # split-conformal lower bound on ONE field's yield after the cut
    r = np.sort(-sh.resid_)
    q = r[min(int(np.ceil((len(r) + 1) * (1 - cfg.alpha))) - 1, len(r) - 1)]
    row["conformal_q"] = float(q)
    row["policy"]["conformal_field"] = score_policy(
        prefix_cut(mud - q >= (1 - EPS) * mu0[:, None]), g, n, base, loss)
    for frac in (0.25,):
        row["policy"]["blanket25"] = score_policy(
            np.full(len(dep), frac), g, n, base, loss)
    row["seconds"] = time.time() - t0
    return row


def one_v1(args):
    """The earlier certifier (reference-rate bands), scored on the same draws."""
    seed, scenario, n_survey, n_jobs = args
    import torch
    torch.set_num_threads(n_jobs)
    from crispn.causal import nuisance as v1nu
    from crispn.certify import cmsr as v1mod
    for kw in (v1mod.LGBM_KW, v1nu.LGBM_KW):
        kw["n_jobs"] = n_jobs
    t0 = time.time()
    sv, dep, kind = draw(seed, n_survey, 60000, scenario)
    n, base, loss = truth_table(dep, kind)
    c = v1mod.CMSRCertifier(learner="dragonnet", seed=0,
                            with_individual_bounds=False)
    c.fit(sv, COVARIATES, ["region", "variety_type", "year"])
    r = c.certify(dep)
    X = c.design_.transform(dep)
    g = np.zeros(len(dep), int)
    miss = total = 0
    for d in r.doses:
        m = c.models_[d]
        lf = m.subgroups.assign(X)
        sel = np.isclose(r.cmsr, d)
        g[sel] = lf[sel]
        for leaf, b in m.subgroups.bounds.items():
            total += 1
            miss += int(loss[d][lf == leaf].mean() > b.upper)
    return dict(seed=seed, scenario=scenario, n_survey=n_survey,
                policy={"v1": score_policy(r.cmsr, g, n, base, loss)},
                cells_total=total, cells_missed=miss, seconds=time.time() - t0)


def one_transfer(args):
    """Hold one region out; certify it three ways."""
    seed, region, m_local, n_jobs = args
    t0 = time.time()
    sv, dep, kind = draw(seed, 31483, 60000, "base")
    cats = ("variety_type", "year")
    src = sv[sv.region != region].reset_index(drop=True)
    tgt = sv[sv.region == region].reset_index(drop=True)
    dt = dep[dep.region == region].reset_index(drop=True)
    spec, keep, names = design(src, cats)
    X, Xt, Xd = (spec.transform(a) for a in (src, tgt, dt))
    nS, yS = src["n_rate_kg_ha"].to_numpy(), src["yield_t_ha"].to_numpy()
    cfg = ShiftCertConfig(seed=seed % 10_000, n_jobs=n_jobs)
    sh = ShiftCertifier(cfg).fit(X, nS, yS, X[:, keep], names)
    n, base, loss = truth_table(dt, kind)
    g = sh.assign(Xd[:, keep])
    row = dict(seed=seed, region=region, policy={})
    row["policy"]["naive"] = score_policy(
        sh.issue(Xd[:, keep]), g, n, base, loss)

    # shift gate: calibration fields against target fields, outcomes unused
    B = sh.cal_idx_
    Zs = np.column_stack([X[B], nS[B]])
    Zt = np.column_stack([Xt, tgt["n_rate_kg_ha"]])
    Z = np.vstack([Zs, Zt])
    lab = np.r_[np.zeros(len(Zs)), np.ones(len(Zt))]
    fold = np.random.default_rng(seed).permutation(len(lab)) % 5
    p = np.zeros(len(lab))
    for k in range(5):
        p[fold == k] = LGBMClassifier(
            random_state=0, n_jobs=n_jobs, **cfg.ratio_kw).fit(
            Z[fold != k], lab[fold != k]).predict_proba(Z[fold == k])[:, 1]
    auc = roc_auc_score(lab, p)
    w = np.clip(p / (1 - p), 1e-6, None)[:len(Zs)] * len(Zs) / len(Zt)
    w = np.clip(w, 0, 50)
    cells = sh._cells(sh.scores_, sh.cal_class_, w)
    cut = sh.issue(Xd[:, keep], cells=cells) if auc <= 0.95 else np.zeros(len(dt))
    row["auc"] = float(auc)
    row["policy"]["weighted"] = score_policy(cut, g, n, base, loss)

    # local calibration: m labelled fields from the target region, one class
    rng = np.random.default_rng(seed + 5)
    loc = rng.permutation(len(tgt))[:m_local]
    sv2 = np.r_[np.zeros(len(X)), np.ones(m_local)]
    XX = np.column_stack([np.vstack([X, Xt[loc]]), sv2])
    nn = np.r_[nS, tgt["n_rate_kg_ha"].to_numpy()[loc]]
    yy = np.r_[yS, tgt["yield_t_ha"].to_numpy()[loc]]
    L = ShiftCertifier(cfg)
    A, Bl = np.arange(len(X)), len(X) + np.arange(m_local)
    L.scores_, L.resid_ = L._scores(XX, nn, yy, A, Bl)
    L.classes_ = np.array([1])
    L.cells_ = L._cells(L.scores_, np.ones(m_local, int))
    best = L.certify_classes()[1]
    row["policy"]["local"] = score_policy(
        np.full(len(dt), best), np.ones(len(dt)), n, base, loss)
    row["region_rel_loss_25"] = float(loss[0.25].mean() / base.mean())
    row["seconds"] = time.time() - t0
    return row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("study", choices=["main", "stress", "size", "v1", "transfer"])
    ap.add_argument("--reps", type=int, default=50)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--local", type=int, default=2000)
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{a.study}.jsonl"
    done = [json.loads(s) for s in path.read_text().splitlines()] if path.exists() else []
    seeds = [FIRST_SEED + i for i in range(a.reps)]
    n = 31483
    if a.study == "main":
        jobs, fn = [(s, "base", n, 1) for s in seeds], one_new
    elif a.study == "v1":
        jobs, fn = [(s, "base", n, 1) for s in seeds], one_v1
    elif a.study == "stress":
        jobs = [(s, sc, n, 1) for s in seeds for sc in SCENARIOS if sc != "base"]
        fn = one_new
    elif a.study == "size":
        jobs = [(s, "base", m, 1) for s in seeds for m in (4000, 8000, 16000)]
        fn = one_new
    else:
        regions = ["Eastern-IGP", "Western-IGP", "Central-India",
                   "Bangladesh-Delta", "Nepal-Terai", "Southern-India"]
        jobs = [(s, r, a.local, 1) for s in seeds for r in regions]
        fn = one_transfer
    key = ((lambda r: (r["seed"], r["region"])) if a.study == "transfer"
           else (lambda r: (r["seed"], r["scenario"], r["n_survey"])))
    have = {key(r) for r in done}
    jobs = [j for j in jobs if (j[:2] if a.study == "transfer" else j[:3]) not in have]
    with ProcessPoolExecutor(a.workers) as ex, path.open("a") as fh:
        for f in as_completed([ex.submit(fn, j) for j in jobs]):
            fh.write(json.dumps(f.result()) + "\n")
            fh.flush()


if __name__ == "__main__":
    main()
