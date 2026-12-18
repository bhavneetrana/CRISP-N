"""Summarise results/replicates/*.jsonl into the numbers quoted in the paper.

Every figure in the paper's tables comes from this script, from the stored
per-survey records (seeds 5000 and up; the development seeds 1000-1039 are
never read here).
"""
import json
import sys
from collections import defaultdict
from math import sqrt
from pathlib import Path

R = Path(__file__).resolve().parents[1] / "results" / "replicates"


def load(name):
    p = R / f"{name}.jsonl"
    return [json.loads(s) for s in p.read_text().splitlines()] if p.exists() else []


def wilson(k, n, z=1.645):
    if n == 0:
        return (float("nan"),) * 2
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


def policy_table(rows, pols=None):
    out = {}
    names = pols or sorted({k for r in rows for k in r["policy"]})
    for p in names:
        rs = [r["policy"][p] for r in rows if p in r["policy"]]
        if not rs:
            continue
        n = len(rs)
        nf = sum(x["any_false"] for x in rs)
        lo, hi = wilson(nf, n)
        out[p] = dict(
            surveys=n,
            surveys_false=nf, fwer=nf / n, fwer_hi=hi,
            false_certs=sum(x["n_false"] for x in rs),
            certs=sum(x["n_cert"] for x in rs),
            cut=sum(x["cut"] for x in rs) / n,
            n_saved=sum(x["n_saved"] for x in rs) / n,
            loss=sum(x["loss"] for x in rs) / n,
            harmed=sum(x["harmed"] for x in rs) / n,
            certified=sum(x["certified"] for x in rs) / n,
            worst=max(x["worst"] for x in rs),
        )
    return out


LABELS = [
    ("blanket25", "Blanket 25% cut"), ("surface", "Yield surface, per field"),
    ("conformal_field", "Conformal, per field"),
    ("point", "Point estimate, our classes"),
    ("marginal", "Uncorrected bound, our classes"),
    ("bonferroni", "Union bound, our classes"),
    ("sequential_nogate", "CRISP-N without overlap gate"), ("sequential", "**CRISP-N**"),
    ("guard2", "CRISP-N with guard, k = 2"), ("oracle_class", "Oracle, our classes"),
]
SCEN = [("quadratic", "Quadratic plateau"), ("linear", "Linear plateau"),
        ("heavy", "Heavy-tailed noise"), ("hidden+0.3", "Hidden skill +0.3"),
        ("hidden+0.6", "Hidden skill +0.6"), ("hidden-0.3", "Hidden skill -0.3"),
        ("hidden-0.6", "Hidden skill -0.6")]


def row_md(*cells):
    return "| " + " | ".join(str(c) for c in cells) + " |"


def md_tables(res):
    m, n = res["main"], res["n_main"]
    out = [f"**Main study: {n} new surveys of 31,483 fields** (error budget 10%)", "",
           row_md("Policy", "Surveys with a false certificate", "N released (kg/ha)",
                  "Mean yield loss (%)", "Fields losing >5% (%)"),
           row_md(*["---"] * 5)]
    for k, lab in LABELS:
        if k in m:
            v = m[k]
            out.append(row_md(lab, f"{v['surveys_false']} of {v['surveys']}",
                              f"{v['n_saved']:.1f}", f"{100 * v['loss']:.1f}",
                              f"{100 * v['harmed']:.1f}"))
    out += ["", "**Stress tests** (surveys with a false certificate; N in kg/ha)",
            "", row_md("Scenario", "Surveys", "Point", "CRISP-N", "Guard k = 2",
                      "N CRISP-N", "N guard"), row_md(*["---"] * 7)]
    for k, lab in SCEN:
        t = res["stress"].get(k)
        if not t:
            continue
        g = t.get("guard2")
        out.append(row_md(
            lab, t["sequential"]["surveys"], t["point"]["surveys_false"],
            t["sequential"]["surveys_false"], g["surveys_false"] if g else "-",
            f"{t['sequential']['n_saved']:.1f}", f"{g['n_saved']:.1f}" if g else "-"))
    out += ["", "**Hidden-bias guard** (surveys with a false certificate / N released)",
            "", row_md("Guard k", "No hidden bias", "Hidden skill -0.3",
                       "Hidden skill -0.6"), row_md(*["---"] * 4)]
    for k, lab in (("sequential", "0 (none)"), ("guard1", "1"), ("guard1.5", "1.5"),
                   ("guard2", "2")):
        cells = []
        for t in (m, res["stress"].get("hidden-0.3", {}),
                  res["stress"].get("hidden-0.6", {})):
            v = t.get(k)
            cells.append(f"{v['surveys_false']} of {v['surveys']} / {v['n_saved']:.1f}"
                         if v else "-")
        out.append(row_md(lab, *cells))
    for key, title in (("size", "**Survey size**"),
                       ("transfer", "**Transfer to an unseen region**")):
        if res.get(key):
            out += ["", title, ""] + res[key]
    return "\n".join(out) + "\n"


def size_md(rows):
    out = [row_md("Fields", "Surveys", "CRISP-N: false / N released",
                  "Without gate: false / N", "Oracle N"), row_md(*["---"] * 5)]
    for mm in (4000, 8000, 16000):
        rs = [r for r in rows if r["n_survey"] == mm]
        if not rs:
            continue
        t = policy_table(rs, ["sequential", "sequential_nogate", "oracle_class"])
        a, b, c = t["sequential"], t["sequential_nogate"], t["oracle_class"]
        out.append(row_md(
            f"{mm:,}", a["surveys"], f"{a['surveys_false']} / {a['n_saved']:.1f}",
            f"{b['surveys_false']} / {b['n_saved']:.1f}", f"{c['n_saved']:.1f}"))
    return out


def transfer_md(rows):
    out = [row_md("Strategy", "Transfers", "With a false certificate",
                  "Fields certified (%)", "N released (kg/ha)"), row_md(*["---"] * 5)]
    t = policy_table(rows, ["naive", "weighted", "local"])
    for k, lab in (("naive", "Source certificates as they are"),
                   ("weighted", "Reweighting and refusal (AUC gate 0.95)"),
                   ("local", "Local sample of 2,000 fields")):
        v = t[k]
        out.append(row_md(lab, v["surveys"], v["surveys_false"],
                          f"{100 * v['certified']:.1f}", f"{v['n_saved']:.1f}"))
    return out


def patch_block(path, text):
    s = path.read_text()
    a, b = "<!-- results:start -->", "<!-- results:end -->"
    i, j = s.index(a) + len(a), s.index(b)
    path.write_text(s[:i] + "\n" + text + s[j:])


def main():
    res = {}
    main_rows = load("main")
    res["main"] = policy_table(main_rows)
    st = load("stress")
    by = defaultdict(list)
    for r in st:
        by[r["scenario"]].append(r)
    res["stress"] = {sc: policy_table(rs) for sc, rs in by.items()}
    res["n_main"] = len(main_rows)
    res["n_stress"] = {k: len(v) for k, v in by.items()}
    sz, tr, v1 = load("size"), load("transfer"), load("v1")
    res["size"] = size_md(sz) if sz else []
    res["transfer"] = transfer_md(tr) if tr else []
    if v1:
        res["v1"] = policy_table(v1, ["v1"])["v1"]
        res["v1"]["cells_missed"] = sum(r["cells_missed"] for r in v1)
        res["v1"]["cells_total"] = sum(r["cells_total"] for r in v1)
    out = R / "summary.json"
    out.write_text(json.dumps(res, indent=1))
    md = md_tables(res)
    (R / "SUMMARY.md").write_text(md)
    if "--write-docs" in sys.argv:
        root = R.parents[1]
        for f in (root / "README.md", root / "docs" / "RESULTS.md"):
            patch_block(f, md)
    if "-q" not in sys.argv:
        print(md)


if __name__ == "__main__":
    main()
