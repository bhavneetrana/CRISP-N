"""Fill paper.tex.in with numbers computed from results/replicates/*.jsonl.

Every number in the paper's text and tables is produced here from the stored
per-survey records (seeds 5000 and up). Nothing is typed in by hand except the
design constants of the study (error budget, tolerance, dose ladder).

    python paper/build.py        # writes paper/CRISP-N_Paper.tex and paper/values.json
"""
import json
from pathlib import Path

import numpy as np
from scipy import stats

P = Path(__file__).resolve().parent
R = P.parent / "results" / "replicates"
EPS, ALPHA = 0.05, 0.10
DOSES = [0.1, 0.2, 0.25, 0.3, 0.4, 0.5]


def load(name):
    f = R / f"{name}.jsonl"
    rows = [json.loads(s) for s in f.read_text().splitlines()] if f.exists() else []
    return sorted(rows, key=lambda r: (r["seed"], r.get("scenario", ""), r.get("n_survey", 0), r.get("region", "")))


main, v1, stress, size, tr = (load(f) for f in ("main", "v1", "stress", "size", "transfer"))
V = {}


def agg(rows, rule, key="policy"):
    p = [r[key][rule] for r in rows if rule in r[key]]
    if not p:
        return None
    m = lambda k: float(np.mean([q[k] for q in p]))
    return dict(R=len(p), false=sum(q["any_false"] for q in p), cert=100 * m("certified"),
                cut=100 * m("cut"), N=m("n_saved"), loss=100 * m("loss"), harm=100 * m("harmed"),
                worst=100 * max(q["worst"] for q in p), nf=sum(q["n_false"] for q in p),
                nc=sum(q["n_cert"] for q in p))


def put(name, a):
    if a is None:
        return
    for k, v in a.items():
        V[f"{name}.{k}"] = str(v) if isinstance(v, int) else f"{v:.1f}"


def upper95(k, n):
    """One-sided 95% Clopper-Pearson upper limit for k events in n, in per cent."""
    return 100 * (1.0 if k >= n else float(stats.beta.ppf(0.95, k + 1, n - k)))


# ---------------------------------------------------------------- main study
A = {n: agg(main, r) for n, r in dict(
    blanket="blanket25", surface="surface", conf="conformal_field", point="point",
    marg="marginal", bonf="bonferroni", seq="sequential", nog="sequential_nogate",
    g1="guard1", g15="guard1.5", g2="guard2", oracle="oracle_class").items()}
for n, a in A.items():
    put(n, a)
V["main.R"] = str(len(main))
V["seq.up"] = f"{upper95(A['seq']['false'], len(main)):.0f}"
V["nog.up"] = f"{upper95(A['nog']['false'], len(main)):.0f}"
V["seq.eff"] = f"{100 * A['seq']['N'] / A['oracle']['N']:.0f}"
V["g2.eff"] = f"{100 * A['g2']['N'] / A['oracle']['N']:.0f}"
V["g2.rel"] = f"{100 * A['g2']['N'] / A['seq']['N']:.0f}"
V["conf.q"] = f"{np.mean([r['conformal_q'] for r in main]):.2f}"
V["yield.mean"] = f"{np.mean([r['mean_yield'] for r in main]):.2f}"
V["tol.tha"] = f"{EPS * np.mean([r['mean_yield'] for r in main]):.2f}"
V["seq.worst2"] = f"{A['seq']['worst']:.1f}"

s40 = {r["seed"] for r in v1}
if v1:
    a40 = agg([r for r in main if r["seed"] in s40], "sequential")
    put("seq40", a40)
    av = agg(v1, "v1")
    put("v1", av)
    V["v1.missS"] = str(sum(r["cells_missed"] > 0 for r in v1))
    V["v1.cells"] = str(sum(r["cells_total"] for r in v1))
    V["v1.cellsmiss"] = str(sum(r["cells_missed"] for r in v1))
else:
    av = dict(R=0, false=0, cert=0, cut=0, N=0, loss=0, harm=0)
    V.update({"seq40.N": "??", "seq40.false": "??", "v1.R": "0", "v1.N": "??", "v1.missS": "??"})


def row(label, a, bold=False, star=""):
    f = lambda s: f"\\textbf{{{s}}}" if bold else s
    return " & ".join([f(label) + star, f"{f(str(a['false']))} of {a['R']}",
                       *(f(f"{a[k]:.1f}") for k in ("cert", "cut", "N", "loss", "harm"))]) + r" \\"


V["table.main"] = "\n".join([
    row(r"Blanket 25\%", A["blanket"]), row("Yield surface, per field", A["surface"]),
    row("Conformal, per field", A["conf"]), row("Point estimate, our classes", A["point"]),
    row("Uncorrected bound, our classes", A["marg"]), row("Union bound, our classes", A["bonf"]),
    row("Reference bands", av, star="$^{*}$"), row("CRISP-N without overlap gate", A["nog"]),
    row("CRISP-N", A["seq"], True), row("CRISP-N with guard, $k=2$", A["g2"]),
    r"\midrule", row("Oracle, our classes", A["oracle"])])

# ----------------------------------------------- calibration of the bounds
# Rebuild the certificates from the stored cells; the count of false ones must
# agree with the per-policy records.
def certify(r, gate):
    cuts = {}
    G = len({c["c"] for c in r["cells"]})
    for g in sorted({c["c"] for c in r["cells"]}):
        best = None
        for c in sorted((c for c in r["cells"] if c["c"] == g), key=lambda c: c["d"]):
            if gate and c["ess"] < 150:
                break
            if c["mean"] + stats.t.ppf(1 - ALPHA / G, c["df"]) * c["se"] > 0:
                break
            best = c
        if best:
            cuts[g] = best
    return cuts


def tally(rows, gate):
    by = {}
    for r in rows:
        for c in certify(r, gate).values():
            by.setdefault(c["d"], []).append(c["rel"] > EPS)
    return by


for gate, tag in ((True, "g"), (False, "n")):
    by = tally(main, gate)
    nf = sum(sum(v) for v in by.values())
    assert nf == (A["seq"] if gate else A["nog"])["nf"], (gate, nf)
    deep = [x for d, v in by.items() if d > 0.35 for x in v]
    shal = [x for d, v in by.items() if d < 0.35 for x in v]
    V[f"{tag}.deep.n"], V[f"{tag}.deep.false"] = str(len(deep)), str(sum(deep))
    V[f"{tag}.shal.n"], V[f"{tag}.shal.false"] = str(len(shal)), str(sum(shal))
z_all, z_adm = {}, {}
refused, cells_n = {}, {}
for r in main:
    for c in r["cells"]:
        z = (c["mean"] - c["eta"]) / c["se"]
        z_all.setdefault(c["d"], []).append(z)
        cells_n[c["d"]] = cells_n.get(c["d"], 0) + 1
        if c["ess"] >= 150:
            z_adm.setdefault(c["d"], []).append(z)
        else:
            refused[c["d"]] = refused.get(c["d"], 0) + 1
sd = lambda zs, d: float(np.std(zs[d], ddof=1))
V["z.lo"] = f"{min(sd(z_all, d) for d in (.1, .2, .25, .3)):.2f}"
V["z.hi"] = f"{max(sd(z_all, d) for d in (.1, .2, .25, .3)):.2f}"
V["z.40"], V["z.50"] = f"{sd(z_all, .4):.2f}", f"{sd(z_all, .5):.2f}"
V["za.lo"] = f"{min(sd(z_adm, d) for d in DOSES):.2f}"
V["za.hi"] = f"{max(sd(z_adm, d) for d in DOSES):.2f}"
V["za.40"], V["za.50"] = f"{sd(z_adm, .4):.2f}", f"{sd(z_adm, .5):.2f}"
V["ref.40"] = f"{100 * refused.get(.4, 0) / cells_n[.4]:.0f}"
V["ref.50"] = f"{100 * refused.get(.5, 0) / cells_n[.5]:.0f}"
V["ref.low"] = f"{100 * sum(refused.get(d, 0) for d in (.1, .2, .25, .3)) / sum(cells_n[d] for d in (.1, .2, .25, .3)):.0f}"
for _n in ("surface", "seq"):
    V[_n + ".per"] = f"{A[_n]['nc'] / A[_n]['R']:.0f}"
    V[_n + ".rate"] = f"{100 * A[_n]['nf'] / A[_n]['nc']:.0f}"

# --------------------------------------------------------------- stress tests
names = [("quadratic", "Quadratic plateau"), ("linear", "Linear plateau"),
         ("heavy", "Heavy-tailed noise"), ("hidden+0.3", "Hidden skill $+0.3$"),
         ("hidden+0.6", "Hidden skill $+0.6$"), ("hidden-0.3", "Hidden skill $-0.3$"),
         ("hidden-0.6", "Hidden skill $-0.6$")]
rows, ok = [], []
S = {}
for k, lbl in names:
    rs = [r for r in stress if r["scenario"] == k]
    if not rs:
        continue
    p, s, g2 = agg(rs, "point"), agg(rs, "sequential"), agg(rs, "guard2")
    S[k] = dict(point=p, seq=s, g2=g2, g1=agg(rs, "guard1"), g15=agg(rs, "guard1.5"), nog=agg(rs, "sequential_nogate"))
    gf, gn = (str(g2["false"]), f"{g2['N']:.1f}") if g2 else ("--", "--")
    rows.append(f"{lbl} & {p['false']} & {s['false']} & {gf} & {s['N']:.1f} & {gn} \\\\")
    if k == "hidden+0.3":
        rows.insert(-1, r"\midrule")
    if k in ("quadratic", "linear", "heavy"):
        ok.append(s["false"])
V["table.stress"] = "\n".join(rows)
V["stress.R"] = str(len([r for r in stress if r["scenario"] == "linear"]))
V["stress.sum"] = str(sum(ok))
V["stress.tot"] = str(3 * int(V["stress.R"]))
V["stress.nog"] = str(sum(S[k]["nog"]["false"] for k in ("quadratic", "linear", "heavy")))
for tag, k in (("hm3", "hidden-0.3"), ("hm6", "hidden-0.6")):
    for key in ("seq", "g1", "g15", "g2", "point", "nog"):
        V[f"{tag}.{key}.false"] = str(S[k][key]["false"])
        V[f"{tag}.{key}.N"] = f"{S[k][key]['N']:.1f}"
for tag, k in (("hp3", "hidden+0.3"), ("hp6", "hidden+0.6")):
    V[f"{tag}.false"] = str(S[k]["seq"]["false"])
    V[f"{tag}.N"] = f"{S[k]['seq']['N']:.1f}"
    V[f"{tag}.oracle"] = f"{agg([r for r in stress if r['scenario'] == k], 'oracle_class')['N']:.1f}"

# strict-tolerance alternative: promise 5% but test at a smaller tolerance
T = {}
for sc, rs in (("base", main), ("hidden-0.3", [r for r in stress if r["scenario"] == "hidden-0.3"]),
               ("hidden-0.6", [r for r in stress if r["scenario"] == "hidden-0.6"])):
    for e in ("0.01", "0.02", "0.03", "0.04"):
        rr = [r for r in rs if "strict" in r]
        p = [r["strict"][e]["promise"] for r in rr]
        T[sc, e] = dict(R=len(p), false=sum(q["any_false"] for q in p),
                        N=float(np.mean([q["n_saved"] for q in p])))

# --------------------------------------------------------------------- transfer
if tr:
    lab = [("naive", "Source certificates as they are"), ("weighted", "Reweighting and refusal"),
           ("local", "Local sample of 2{,}000 fields")]
    V["tr.R"], V["tr.S"] = str(len(tr)), str(len({r["seed"] for r in tr}))
    out = []
    for k, l in lab:
        a = agg(tr, k)
        put(k, a)
        out.append(f"{l} & {a['false']} of {a['R']} & {a['cert']:.1f} & {a['N']:.1f} \\\\")
    V["table.transfer"] = "\n".join(out)
    V["tr.refused"] = str(sum(r["auc"] > .95 for r in tr))
    kept = [r for r in tr if r["auc"] <= .95]
    V["tr.kept"] = str(len(kept))
    V["tr.keptfalse"] = str(sum(r["policy"]["weighted"]["any_false"] for r in kept))
else:
    V.update({k: "??" for k in ("tr.R", "tr.S", "table.transfer", "tr.refused", "tr.kept", "tr.keptfalse",
                                "naive.false", "weighted.false", "local.false", "local.N")})

# ------------------------------------------------------------------ survey size
for m in (4000, 8000, 16000):
    rs = [r for r in size if r["n_survey"] == m]
    if not rs:
        V.update({f"size{m}.{k}": "??" for k in ("N", "eff", "false", "nofalse", "worst", "noN")})
        continue
    s, o, ng = agg(rs, "sequential"), agg(rs, "oracle_class"), agg(rs, "sequential_nogate")
    put(f"size{m}", s)
    V[f"size{m}.eff"] = f"{100 * s['N'] / o['N']:.0f}"
    V[f"size{m}.nofalse"], V[f"size{m}.noN"] = str(ng["false"]), f"{ng['N']:.1f}"
    V["size.R"] = str(len(rs))
V.setdefault("size.R", "??")

# --------------------------------------------------------------------- economics
yb = float(np.mean([r["mean_yield"] for r in main]))
V["econ.save"] = f"{round(A['seq']['N'] * 28, -1):,.0f}".replace(",", "{,}")
V["econ.loss"] = f"{round(A['seq']['loss'] / 100 * yb * 23000, -1):,.0f}".replace(",", "{,}")
V["econ.save2"] = f"{round(A['g2']['N'] * 28, -1):,.0f}".replace(",", "{,}")
V["econ.loss2"] = f"{round(A['g2']['loss'] / 100 * yb * 23000, -1):,.0f}".replace(",", "{,}")

exec((P / "texts.py").read_text())     # sentences that depend on the results

tex = (P / "paper.tex.in").read_text()
import re
missing = sorted(set(re.findall(r"<<([^>]+)>>", tex)) - set(V))
assert not missing, missing
for k, v in V.items():
    tex = tex.replace(f"<<{k}>>", v)
(P / "CRISP-N_Paper.tex").write_text(tex)
(P / "values.json").write_text(json.dumps(V, indent=1))
print("ok;", len(V), "values;", "unfilled '??':", sorted(k for k, v in V.items() if "??" in str(v)))
