"""Generate IEEE-formatted LaTeX tables from a real-survey evaluation run.

Reads the JSON written by scripts/evaluate_real_survey.py and emits LaTeX, so
that every number in the manuscript comes from a run log rather than from
retyping. Nothing here computes a result; it only formats what the run wrote.

    python scripts/build_table8_latex.py                      # all tables
    python scripts/build_table8_latex.py --table certification
    python scripts/build_table8_latex.py --rules hline -o docs/table8.tex

If the run was a dry run on generated data the tables are still produced, but
the caption carries a DRY RUN marker and the file cannot be mistaken for a
survey result. Pass --strict to refuse non-real sources outright.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_JSON = ROOT / "results" / "real" / "real_eval.json"

SPECIAL = {"&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#", "_": r"\_",
           "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}",
           "^": r"\textasciicircum{}"}


def tex(s) -> str:
    """Escape LaTeX specials. Percent signs appear in nearly every cell here."""
    return "".join(SPECIAL.get(ch, ch) for ch in str(s))


def _check_escaped(text: str, where: str) -> None:
    """A bare % comments out the rest of the line, swallowing a closing brace.

    This produced a document that would not compile, so it is checked rather
    than left to the next person to debug in a LaTeX log.
    """
    if re.search(r"(?<!\\)%", text):
        raise ValueError(f"unescaped '%' in {where}: {text!r}")


def table(caption: str, label: str, spec: str, header: list[str],
          rows: list[list[str]], rules: str, note: str = "") -> str:
    _check_escaped(caption, "caption")
    if note:
        _check_escaped(note, "note")
    if rules == "booktabs":
        top, mid, bot = r"\toprule", r"\midrule", r"\bottomrule"
    else:
        top = mid = bot = r"\hline"
    out = [r"\begin{table}[t]", r"\caption{" + caption + "}",
           r"\label{" + label + "}", r"\centering",
           r"\begin{tabular}{" + spec + "}", top,
           " & ".join(r"\textbf{" + h + "}" for h in header) + r" \\", mid]
    out += [" & ".join(r) + r" \\" for r in rows]
    out.append(bot)
    out.append(r"\end{tabular}")
    if note:
        out.append(r"\vspace{2pt}")
        out.append(r"{\footnotesize " + note + "}")
    out.append(r"\end{table}")
    return "\n".join(out)


def pct(x, nd=1) -> str:
    return "---" if x is None else tex(f"{float(x) * 100:.{nd}f}%")


def num(x, nd=1) -> str:
    return "---" if x is None else f"{float(x):.{nd}f}"


def t_certification(b: dict, rules: str, dry: str) -> str:
    c, m = b["certification"], b["meta"]
    rows = [
        [r"Fields evaluated", f"{c['fields_valid']:,}"],
        [r"Fields certified", f"{c['fields_certified']:,} ({pct(c['share_certified'])})"],
        [r"Mean reduction, certified fields", pct(c["mean_cmsr_certified"])],
        [r"Mean reduction, all fields", pct(c["mean_cmsr_all"])],
        [r"Mean baseline N rate", num(c["mean_baseline_n_kg_ha"]) + " kg/ha"],
        [r"Nitrogen released", num(c["mean_n_released_kg_ha"]) + " kg/ha"],
        [r"Certificates within evidence range",
         pct(c["share_certificates_within_evidence"])],
        [r"Abstentions", pct(c["share_abstain"])],
    ]
    note = ("Coverage and false certification are not reported: an "
            "observational survey carries no counterfactual yield, so neither "
            "is computable. Source: " + tex(m["source"]) + ".")
    return table(dry + "Real-survey certification results", "tab:real-cert",
                 "lr", ["Measure", "Value"], rows, rules, note)


def t_doses(b: dict, rules: str, dry: str) -> str:
    rows = [[pct(d["dose"], 0), f"{d['is_cmsr_for_n_fields']:,}",
             pct(d["share_certified_at_dose"]), num(d["mean_group_upper_t_ha"], 3)]
            for d in b["dose_breakdown"]]
    return table(dry + "Certificates across the dose grid, real survey",
                 "tab:real-doses", "lrrr",
                 ["Dose", "Fields at this CMSR", "Certified", "Bound (t/ha)"],
                 rows, rules)


def t_classes(b: dict, rules: str, dry: str) -> str:
    focal = b["meta"]["focal_dose"]
    ub = f"upper_bound_t_ha_at_{focal:g}"
    rows = [[str(c["class"]), f"{c['n_fields']:,}",
             num(c["mean_baseline_n_kg_ha"]), num(c["mean_yield_t_ha"], 2),
             num(c.get(ub), 3), pct(c["mean_cmsr"])]
            for c in b["classes"]]
    return table(dry + "Learned field classes at a "
                 + tex(f"{focal:.0%}") + " reduction",
                 "tab:real-classes", "lrrrrr",
                 ["Class", "Fields", "N (kg/ha)", "Yield (t/ha)",
                  "$U_{g,d}$", "CMSR"], rows, rules)


def t_gate(b: dict, rules: str, dry: str) -> str:
    rows = []
    for g in b["transfer_gate"]:
        if g.get("status") != "ok":
            rows.append([tex(g["held_out_region"]), f"{g.get('n_fields', 0):,}",
                         "---", "---", "---", tex(g.get("status", ""))])
            continue
        rows.append([
            tex(g["held_out_region"]), f"{g['n_fields']:,}",
            num(g.get("domain_auc_max"), 3),
            num(g.get("ess_frac_min"), 3),
            num(g.get("share_clipped_max"), 2),
            f"{g.get('doses_gated', 0)}/{g.get('n_doses', 0)}",
        ])
    return table(dry + "Covariate-shift gate, leave-one-region-out",
                 "tab:real-gate", "lrrrrr",
                 ["Held-out region", "Fields", "AUC", "ESS frac.",
                  "Clipped", "Doses gated"], rows, rules,
                 note="AUC and clipped share are the maximum over the dose "
                      "grid, ESS fraction the minimum. A dose is gated when "
                      "its AUC exceeds 0.95. A clipped share of 1.00 makes "
                      "every weight equal, so the ESS fraction reads 1.00 "
                      "there even though the weighting has failed; the two "
                      "columns are read together.")


BUILDERS = {"certification": t_certification, "doses": t_doses,
            "classes": t_classes, "gate": t_gate}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--json", type=Path, default=DEFAULT_JSON)
    ap.add_argument("--table", default="all",
                    choices=["all", *BUILDERS])
    ap.add_argument("--rules", default="booktabs", choices=["booktabs", "hline"])
    ap.add_argument("--strict", action="store_true",
                    help="exit non-zero unless the run used real survey data")
    ap.add_argument("-o", "--out", type=Path)
    a = ap.parse_args()

    if not a.json.exists():
        print(f"no evaluation output at {a.json}\n"
              f"run: python scripts/evaluate_real_survey.py", file=sys.stderr)
        return 1
    b = json.loads(a.json.read_text())
    source = b["meta"]["source"]
    if source != "real":
        if a.strict:
            print(f"source is '{source}', not real; refusing (--strict)",
                  file=sys.stderr)
            return 2
        print(f"warning: source is '{source}'; captions marked DRY RUN",
              file=sys.stderr)
    dry = "" if source == "real" else "DRY RUN (generated data) --- "

    wanted = list(BUILDERS) if a.table == "all" else [a.table]
    parts = []
    for name in wanted:
        if name == "gate" and not b.get("transfer_gate"):
            continue
        parts.append(BUILDERS[name](b, a.rules, dry))
    body = ("% generated by scripts/build_table8_latex.py from "
            f"{a.json.name}\n% source: {source}  "
            f"generated: {b['meta']['generated_utc']}\n"
            + ("% requires \\usepackage{booktabs}\n" if a.rules == "booktabs"
               else "")
            + "\n\n".join(parts) + "\n")
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(body)
        print(f"wrote {a.out}")
    else:
        print(body)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
