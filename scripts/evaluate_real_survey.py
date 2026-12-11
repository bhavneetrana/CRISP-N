"""Empirical validation of CRISP-N on the real CIMMYT rice NUE survey.

Counterfactual yields do not exist in an observational survey, so coverage and
false certification CANNOT be computed here; they remain measurable only on the
semi-synthetic benchmark. What this script does measure on real data is what a
deployment would actually produce: how many fields get a certificate, how large
the certified reductions are, what the learned classes look like, whether the
nitrogen released lines up with the published regional estimate, and how the
covariate-shift gate behaves when a whole agro-region is held out.

Outputs (all under --outdir, default results/real/):

  real_eval.json                 every number below, machine-readable
  real_certification_summary.csv item 1 - certification rate and dose breakdown
  real_class_table.csv           item 2 - per-class size, N, yield, bound, CMSR
  real_class_rules.txt           item 2 - the printed decision-tree rules
  real_agronomic_check.csv       item 3 - strata breakdown vs the literature
  real_transfer_gate.csv         item 4 - LORO AUC, ESS, clipped share, abstain
  REAL_EVAL.md                   a short readable digest of all four

Every output records the data source. The script refuses to run on synthetic
data unless --allow-synthetic is passed, and when it does run that way it
stamps "synthetic" on every row, because a dry-run number must never be
mistaken for a survey result.

Usage:
    python scripts/evaluate_real_survey.py                 # real data, fails if absent
    python scripts/evaluate_real_survey.py --allow-synthetic --n-fields 6000
"""
from __future__ import annotations

import argparse
import json
import logging
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from crispn.certify.cmsr import CMSRCertifier  # noqa: E402
from crispn.data import schema as sch  # noqa: E402
from crispn.data.loader import load  # noqa: E402
from crispn.data.synthetic import SyntheticSpec  # noqa: E402
from crispn.pipeline import CATEGORICAL  # noqa: E402

log = logging.getLogger("real_eval")

# Published reference points the real run is checked against.
COGGINS_SURPLUS_KG_HA = 18.0   # Coggins et al. 2025, regional saveable N
ISLAM_SAFE_RETENTION = 0.75    # Islam et al. 2026, no detectable loss above this


# --------------------------------------------------------------- item 1
def certification_summary(res, r, n_rate: np.ndarray) -> tuple[dict, pd.DataFrame]:
    """Certification rate, mean reduction, nitrogen released, dose breakdown."""
    certified_any = r.cmsr > 0
    saved = r.nitrogen_saved(n_rate)
    head = {
        "fields_valid": int(len(r.cmsr)),
        "fields_certified": int(certified_any.sum()),
        "share_certified": float(certified_any.mean()),
        "share_abstain": float(r.abstain.mean()),
        # Mean reduction among certified fields, and over all fields. The two
        # differ a lot when the certified share is low, so both are reported.
        "mean_cmsr_certified": float(r.cmsr[certified_any].mean())
        if certified_any.any() else 0.0,
        "mean_cmsr_all": float(r.cmsr.mean()),
        "mean_n_released_kg_ha": float(saved.mean()),
        "mean_n_released_certified_kg_ha": float(saved[certified_any].mean())
        if certified_any.any() else 0.0,
        "mean_baseline_n_kg_ha": float(np.nanmean(n_rate)),
        # Islam et al. give evidence only for retaining >=75% of conventional N.
        "share_certificates_within_evidence": float(
            (r.cmsr[certified_any] <= 1 - ISLAM_SAFE_RETENTION).mean())
        if certified_any.any() else float("nan"),
    }
    rows = []
    for j, d in enumerate(r.doses):
        rows.append({
            "dose": float(d),
            "n_certified_at_dose": int(r.certified[:, j].sum()),
            "share_certified_at_dose": float(r.certified[:, j].mean()),
            "mean_group_upper_t_ha": float(np.nanmean(r.upper[:, j])),
            "mean_rel_upper": float(np.nanmean(r.rel_upper[:, j])),
            "is_cmsr_for_n_fields": int((np.isclose(r.cmsr, d)).sum()),
        })
    return head, pd.DataFrame(rows)


# --------------------------------------------------------------- item 2
def class_table(res, r, df: pd.DataFrame, focal: float) -> pd.DataFrame:
    """Per-class size, baseline N, yield, conformal bound and issued CMSR."""
    j = list(r.doses).index(focal)
    n_rate = df[sch.TREATMENT].to_numpy(float)
    yield_obs = df[sch.OUTCOME].to_numpy(float)
    rows = []
    for g in np.unique(r.leaf):
        m = r.leaf == g
        cm = r.cmsr[m]
        rows.append({
            "class": int(g),
            "n_fields": int(m.sum()),
            "share_of_fields": float(m.mean()),
            "mean_baseline_n_kg_ha": float(np.nanmean(n_rate[m])),
            "mean_yield_t_ha": float(np.nanmean(yield_obs[m])),
            "mean_predicted_yield_t_ha": float(np.nanmean(r.y_base[m])),
            f"upper_bound_t_ha_at_{focal:g}": float(np.nanmean(r.upper[m, j])),
            f"rel_upper_at_{focal:g}": float(np.nanmean(r.rel_upper[m, j])),
            "cmsr_mode": float(pd.Series(cm).mode().iloc[0]) if len(cm) else np.nan,
            "mean_cmsr": float(cm.mean()),
            "share_abstain": float(r.abstain[m].mean()),
            "mean_n_released_kg_ha": float(np.nanmean(n_rate[m] * cm)),
        })
    return pd.DataFrame(rows).sort_values("mean_cmsr", ascending=False)


# --------------------------------------------------------------- item 3
def agronomic_check(res, r, df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Breakdown by region, irrigation and soil nitrogen, against the literature.

    The question is not whether the method is accurate here - that cannot be
    known without counterfactuals - but whether it is conservative in the
    places agronomy says it should be: nitrogen-limited and unirrigated fields
    should receive smaller cuts, or none.
    """
    n_rate = df[sch.TREATMENT].to_numpy(float)
    out = []

    def add(kind: str, label: str, mask: np.ndarray) -> None:
        if mask.sum() < 30:
            return
        cm = r.cmsr[mask]
        out.append({
            "stratum_kind": kind,
            "stratum": label,
            "n_fields": int(mask.sum()),
            "share_certified": float((cm > 0).mean()),
            "mean_cmsr": float(cm.mean()),
            "mean_baseline_n_kg_ha": float(np.nanmean(n_rate[mask])),
            "mean_n_released_kg_ha": float(np.nanmean(n_rate[mask] * cm)),
            "share_abstain": float(r.abstain[mask].mean()),
        })

    if sch.REGION in df.columns:
        for reg in sorted(df[sch.REGION].dropna().unique()):
            add("region", str(reg), (df[sch.REGION] == reg).to_numpy())

    if "irrigation_count" in df.columns:
        irr = df["irrigation_count"].to_numpy(float)
        # Unirrigated is a proxy for rainfed; the survey has no rainfed flag.
        add("water", "unirrigated (proxy for rainfed)", irr <= 0)
        add("water", "irrigated 1-3", (irr > 0) & (irr <= 3))
        add("water", "irrigated 4+", irr > 3)

    if "soil_n" in df.columns:
        sn = df["soil_n"].to_numpy(float)
        q1, q2 = np.nanquantile(sn, [1 / 3, 2 / 3])
        add("soil nitrogen", "low tercile (N-limited)", sn <= q1)
        add("soil nitrogen", "middle tercile", (sn > q1) & (sn <= q2))
        add("soil nitrogen", "high tercile", sn > q2)

    tab = pd.DataFrame(out)
    verdict: dict = {
        "coggins_reference_kg_ha": COGGINS_SURPLUS_KG_HA,
        "our_mean_n_released_kg_ha": float(np.nanmean(n_rate * r.cmsr)),
        "islam_safe_retention": ISLAM_SAFE_RETENTION,
    }
    verdict["released_vs_coggins_ratio"] = (
        verdict["our_mean_n_released_kg_ha"] / COGGINS_SURPLUS_KG_HA)

    # Does the certifier actually hold back where agronomy says it should?
    def cmp(kind: str, low: str, high: str, key: str) -> None:
        sub = tab[tab["stratum_kind"] == kind].set_index("stratum")
        if low in sub.index and high in sub.index:
            verdict[key] = {
                "low": float(sub.loc[low, "mean_cmsr"]),
                "high": float(sub.loc[high, "mean_cmsr"]),
                "conservative_as_expected":
                    bool(sub.loc[low, "mean_cmsr"] <= sub.loc[high, "mean_cmsr"]),
            }

    cmp("soil nitrogen", "low tercile (N-limited)", "high tercile", "soil_n_contrast")
    cmp("water", "unirrigated (proxy for rainfed)", "irrigated 4+", "water_contrast")
    return tab, verdict


# --------------------------------------------------------------- item 4
def transfer_gate(res, df: pd.DataFrame, learner: str, seed: int) -> pd.DataFrame:
    """Leave-one-region-out: gate AUC, ESS, clipped share and the decision."""
    rows = []
    for region in sorted(df[sch.REGION].dropna().unique()):
        tr = df[df[sch.REGION] != region]
        te = df[df[sch.REGION] == region]
        if len(te) < 500 or len(tr) < 3000:
            rows.append({"held_out_region": str(region), "n_fields": int(len(te)),
                         "status": "skipped: too few fields"})
            continue
        try:
            cert = CMSRCertifier(learner=learner, seed=seed).fit(
                tr, res.confounders, CATEGORICAL)
        except RuntimeError as exc:
            rows.append({"held_out_region": str(region), "n_fields": int(len(te)),
                         "status": f"fit failed: {exc}"})
            continue
        unw = cert.certify(te, weighted=False)
        wtd = cert.certify(te, weighted=True)
        diag = getattr(cert, "shift_diagnostics_", {}) or {}
        row = {
            "held_out_region": str(region),
            "n_fields": int(len(te)),
            "status": "ok",
            "share_certified_gate_off": float((unw.cmsr > 0).mean()),
            "mean_cmsr_gate_off": float(unw.cmsr.mean()),
            "share_certified_gate_on": float((wtd.cmsr > 0).mean()),
            "mean_cmsr_gate_on": float(wtd.cmsr.mean()),
            "share_abstain_gate_on": float(wtd.abstain.mean()),
        }
        if diag:
            row.update({
                "domain_auc_mean": float(np.nanmean(
                    [d["domain_auc"] for d in diag.values()])),
                "domain_auc_max": float(np.nanmax(
                    [d["domain_auc"] for d in diag.values()])),
                "ess_min": float(np.nanmin(
                    [d.get("ess", np.nan) for d in diag.values()])),
                "ess_frac_min": float(np.nanmin(
                    [d.get("ess_frac", np.nan) for d in diag.values()])),
                "share_clipped_max": float(np.nanmax(
                    [d["share_clipped"] for d in diag.values()])),
                "doses_gated": int(sum(not d["overlap_ok"] for d in diag.values())),
                "n_doses": int(len(diag)),
            })
        rows.append(row)
    return pd.DataFrame(rows)


# --------------------------------------------------------------- driver
def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", default="real", choices=["real", "synthetic"])
    ap.add_argument("--allow-synthetic", action="store_true",
                    help="permit a dry run on generated data; every output is "
                         "stamped synthetic")
    ap.add_argument("--learner", default="dragonnet")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--focal-dose", type=float, default=0.25)
    ap.add_argument("--n-fields", type=int, default=None,
                    help="subsample, for a quick dry run")
    ap.add_argument("--skip-transfer", action="store_true")
    ap.add_argument("--outdir", type=Path, default=ROOT / "results" / "real")
    a = ap.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    if a.data == "synthetic" and not a.allow_synthetic:
        log.error("refusing to produce 'real survey' outputs from generated "
                  "data; pass --allow-synthetic for a clearly stamped dry run")
        return 2

    spec = SyntheticSpec(n_fields=a.n_fields) if (
        a.data == "synthetic" and a.n_fields) else None
    try:
        res = load(prefer=a.data, spec=spec)
    except FileNotFoundError as exc:
        log.error("%s", exc)
        log.error("Place the survey CSV in data/raw/ and run again. The file "
                  "is at hdl:11529/10549105 and needs its licence accepted "
                  "on the CIMMYT repository first.")
        return 1

    if res.source != "real" and not a.allow_synthetic:
        log.error("loader returned source=%s, not real; aborting", res.source)
        return 1

    df = res.frame
    if a.n_fields and len(df) > a.n_fields:
        df = df.sample(a.n_fields, random_state=a.seed).reset_index(drop=True)

    print(res.describe())
    a.outdir.mkdir(parents=True, exist_ok=True)
    stamp = {"source": res.source,
             "path": str(res.path) if res.path else None,
             "rows_evaluated": int(len(df)),
             "learner": a.learner, "seed": a.seed,
             "focal_dose": a.focal_dose,
             "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    if res.source != "real":
        stamp["warning"] = ("DRY RUN on generated data - these are not survey "
                            "results and must not be reported as such")

    t0 = time.time()
    cert = CMSRCertifier(learner=a.learner, seed=a.seed).fit(
        df, res.confounders, CATEGORICAL)
    r = cert.certify(df, weighted=False)
    n_rate = df[sch.TREATMENT].to_numpy(float)

    head, dose_tab = certification_summary(res, r, n_rate)
    classes = class_table(res, r, df, a.focal_dose)
    agro, verdict = agronomic_check(res, r, df)
    rules = cert.rules(a.focal_dose)

    gate = pd.DataFrame()
    if not a.skip_transfer:
        log.info("leave-one-region-out transfer (this is the slow part)")
        gate = transfer_gate(res, df, a.learner, a.seed)

    head["wall_clock_s"] = round(time.time() - t0, 1)

    for frame, name in ((dose_tab, "real_certification_summary.csv"),
                        (classes, "real_class_table.csv"),
                        (agro, "real_agronomic_check.csv"),
                        (gate, "real_transfer_gate.csv")):
        if len(frame):
            frame.insert(0, "source", res.source)
            frame.to_csv(a.outdir / name, index=False)

    (a.outdir / "real_class_rules.txt").write_text(
        f"source: {res.source}\nfocal dose: {a.focal_dose}\n\n{rules}\n")

    blob = {"meta": stamp, "certification": head,
            "dose_breakdown": dose_tab.to_dict("records"),
            "classes": classes.to_dict("records"),
            "agronomic": agro.to_dict("records"),
            "literature_check": verdict,
            "transfer_gate": gate.to_dict("records") if len(gate) else []}
    (a.outdir / "real_eval.json").write_text(json.dumps(blob, indent=2, default=float))

    write_digest(a.outdir / "REAL_EVAL.md", blob, rules)

    print(f"\n{'=' * 64}\nsource: {res.source}  rows: {len(df):,}  "
          f"certified: {head['share_certified']:.1%}  "
          f"N released: {head['mean_n_released_kg_ha']:.1f} kg/ha\n"
          f"wrote {a.outdir}\n{'=' * 64}")
    if res.source != "real":
        print("DRY RUN - generated data. Do not report these as survey results.")
    return 0


def write_digest(path: Path, blob: dict, rules: str) -> None:
    m, c, v = blob["meta"], blob["certification"], blob["literature_check"]
    L = [f"# Real-survey evaluation ({m['source']})", ""]
    if m.get("warning"):
        L += [f"> **{m['warning']}**", ""]
    L += [f"Rows evaluated: {m['rows_evaluated']:,} · learner {m['learner']} · "
          f"seed {m['seed']} · generated {m['generated_utc']}", "",
          "Coverage and false certification are absent by design: an "
          "observational survey has no counterfactual yield, so neither is "
          "computable here.", "",
          "## 1. Certification", "",
          f"- Valid fields: {c['fields_valid']:,}",
          f"- Certified: {c['fields_certified']:,} ({c['share_certified']:.1%})",
          f"- Mean reduction among certified: {c['mean_cmsr_certified']:.1%}",
          f"- Nitrogen released: {c['mean_n_released_kg_ha']:.1f} kg N/ha "
          f"(mean over all fields)",
          f"- Mean baseline N: {c['mean_baseline_n_kg_ha']:.1f} kg N/ha",
          f"- Certificates within the evidence-backed range (cut <= 25%): "
          f"{c['share_certificates_within_evidence']:.1%}", "",
          "## 3. Against the literature", "",
          f"- Coggins et al. put the regional saveable surplus at about "
          f"{v['coggins_reference_kg_ha']:.0f} kg N/ha; this run releases "
          f"{v['our_mean_n_released_kg_ha']:.1f} kg N/ha "
          f"({v['released_vs_coggins_ratio']:.2f}x).",
          ]
    for key, label in (("soil_n_contrast", "Low vs high soil nitrogen"),
                       ("water_contrast", "Unirrigated vs irrigated")):
        if key in v:
            d = v[key]
            ok = "holds back as expected" if d["conservative_as_expected"] \
                else "DOES NOT hold back - inspect this"
            L.append(f"- {label}: mean CMSR {d['low']:.1%} vs {d['high']:.1%} "
                     f"- {ok}.")
    L += ["", "## 2. Learned classes", "", "```", rules.strip(), "```", ""]
    if blob["transfer_gate"]:
        L += ["## 4. Covariate-shift gate, leave-one-region-out", "",
              "ESS is only informative while the weights are unclipped: when "
              "the clipped share reaches 1.00 every weight sits on the same "
              "bound, so they are equal and the ESS fraction reads 1.00 even "
              "though the weighting has failed. Read the two columns "
              "together.", "",
              "| Region | n | AUC (max) | ESS frac (min) | Clipped (max) | "
              "Doses gated | Certified, gate on |", "|---|---|---|---|---|---|---|"]
        for g in blob["transfer_gate"]:
            if g.get("status") != "ok":
                L.append(f"| {g['held_out_region']} | {g.get('n_fields', 0):,} | "
                         f"— | — | — | — | {g.get('status', '')} |")
                continue
            L.append(
                f"| {g['held_out_region']} | {g['n_fields']:,} | "
                f"{g.get('domain_auc_max', float('nan')):.3f} | "
                f"{g.get('ess_frac_min', float('nan')):.3f} | "
                f"{g.get('share_clipped_max', float('nan')):.2f} | "
                f"{g.get('doses_gated', 0)}/{g.get('n_doses', 0)} | "
                f"{g['share_certified_gate_on']:.1%} |")
    path.write_text("\n".join(L) + "\n")


if __name__ == "__main__":
    raise SystemExit(main())
