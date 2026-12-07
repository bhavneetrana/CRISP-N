/**
 * The certifier, running in the browser.
 *
 * This is a port of `CMSRCertifier.certify` and it is checked rather than
 * trusted: `scripts/verify_web_model.py` compares the exported model against
 * the Python implementation field for field, and the compiled bundle is then
 * re-checked against the same Python outputs. Both runs require zero CMSR
 * mismatches.
 *
 * The CATE learner is deliberately absent. It never enters a certificate - it
 * only discovers the field classes during fitting - so what ships is the yield
 * model (the denominator), each dose's class tree, and the doubly-robust bound
 * attached to every leaf.
 */
import type {
  Certificate,
  ClassTree,
  DesignSpec,
  FieldInput,
  GbmModel,
  Rung,
  Tier,
  WebModel,
} from "./types";

const isMissing = (v: unknown): boolean =>
  v === null || v === undefined || v === "" || (typeof v === "number" && Number.isNaN(v));

/**
 * Build the design vector exactly as `DesignSpec.transform` does: each numeric
 * column, optionally followed by its missing indicator, then one column per
 * known category level plus an `__other__` catch-all.
 *
 * A missing measurement is imputed to the training median *and* flags the
 * indicator, so the model is told the value was never recorded rather than
 * being handed a median dressed up as an observation.
 */
export function buildVector(spec: DesignSpec, row: FieldInput): number[] {
  const out: number[] = [];
  for (const c of spec.numeric) {
    const v = row[c];
    const missing = isMissing(v);
    out.push(missing ? spec.medians[c] : Number(v));
    if (spec.missing_flags.includes(c)) out.push(missing ? 1 : 0);
  }
  for (const c of spec.categorical) {
    const raw = row[c];
    const val = raw === null || raw === undefined ? "NA" : String(raw);
    const known = spec.categories[c];
    for (const lvl of known) out.push(val === lvl ? 1 : 0);
    out.push(known.includes(val) ? 0 : 1);
  }
  return out;
}

/** Sum of leaf values across every tree - LightGBM's raw regression score. */
export function gbmPredict(model: GbmModel, x: number[]): number {
  let total = 0;
  for (const tr of model.trees) {
    let n = tr.root;
    while (n >= 0) n = x[tr.f[n]] <= tr.t[n] ? tr.l[n] : tr.r[n];
    total += tr.v[-n - 1];
  }
  return total;
}

/** Walk an sklearn tree to the leaf node index. */
export function treeLeaf(t: ClassTree, x: number[]): number {
  let n = 0;
  while (t.children_left[n] !== -1) {
    n = x[t.feature[n]] <= t.threshold[n] ? t.children_left[n] : t.children_right[n];
  }
  return n;
}

/**
 * Issue a certificate.
 *
 * `tolerance` is exposed so the page can show how the decision responds to a
 * stricter or looser agronomic margin. Note what this does and does not change:
 * the *bounds* are fixed by the trained model, and only the threshold they are
 * compared against moves. The confidence level cannot be changed here at all -
 * it is baked into the bounds at fit time.
 */
export function certify(M: WebModel, row: FieldInput, tolerance?: number): Certificate {
  const tol = tolerance ?? M.certification.tolerance;
  const cap = M.certification.evidence_backed_cap;

  const yieldBase = Math.max(gbmPredict(M.yield_model, buildVector(M.yield_design, row)), 0.3);
  const x = buildVector(M.design, row);

  let running = -Infinity;
  let cmsr = 0;
  const ladder: Rung[] = [];

  for (const d of M.doses) {
    const leaf = treeLeaf(d.tree, x);
    const raw = d.bounds[String(leaf)];
    const up = raw === undefined ? Infinity : raw;
    // A deeper cut can never be bounded below a shallower one: the running
    // maximum restores monotonicity and makes the certified set a prefix.
    running = running === -Infinity ? up : Math.max(running, up);
    const rel = Number.isFinite(running) ? running / yieldBase : Infinity;
    const certified = rel <= tol;
    if (certified) cmsr = d.dose;
    ladder.push({
      dose: d.dose,
      upper: running,
      rel,
      certified,
      classEstimate: d.tree.value[leaf],
      leaf,
      n: d.leaf_n[String(leaf)],
      rules: d.rules,
    });
  }

  const abstain = ladder.every((r) => !Number.isFinite(r.upper));
  const tier: Tier = abstain
    ? "abstain"
    : cmsr <= 0
      ? "none"
      : cmsr <= cap
        ? "evidence-backed"
        : "experimental";

  return { cmsr, yieldBase, ladder, tier, abstain, tolerance: tol };
}

/**
 * Plausible relative yield contribution of foliar nano urea, by the depth of
 * the granular cut it is meant to compensate.
 *
 * Never estimated from this data: the surveys run 2016-2021 and commercial
 * nano urea launched in 2021. Inside the >=75% retention band the trial
 * meta-analysis equivalence interval is used as published; below it the bounds
 * widen toward the observed full-replacement penalty, because that is the only
 * evidence available at those depths - and it is bad evidence.
 */
export function nanoBounds(M: WebModel, dose: number): [number, number] {
  const n = M.nano;
  const retention = 1 - dose;
  const [lo, hi] = n.retained_75_ci;
  if (retention >= n.safe_retention_threshold) return [lo, hi];
  const frac = Math.min(
    Math.max((n.safe_retention_threshold - retention) / n.safe_retention_threshold, 0),
    1,
  );
  return [lo + frac * (n.full_replacement_mean - lo), hi * (1 - frac)];
}

/** Things a reader should know before acting on a certificate. */
export function warningsFor(M: WebModel, row: FieldInput): string[] {
  const w: string[] = [];
  const p = M.provenance;

  if (p.data_source === "synthetic") {
    w.push(
      "Trained on the semi-synthetic benchmark, not on survey data. These numbers demonstrate the method rather than describe real fields.",
    );
  }
  if (!p.regions.includes(String(row.region))) {
    w.push(`Region "${row.region}" was not in training, so this certificate is extrapolated.`);
  }
  for (const c of M.design.numeric) {
    const v = row[c];
    if (isMissing(v)) continue;
    const r = M.ranges[c];
    if (r && (Number(v) < r.min || Number(v) > r.max)) {
      w.push(
        `${c} = ${v} is outside the central 98% of training values (${r.min.toFixed(2)} to ${r.max.toFixed(2)}).`,
      );
    }
  }
  const rn = M.ranges[M.treatment_column];
  const nv = Number(row[M.treatment_column]);
  if (rn && (nv < rn.min || nv > rn.max)) {
    w.push(
      `Nitrogen rate ${nv} kg/ha is outside the central 98% of training rates (${rn.min.toFixed(0)}–${rn.max.toFixed(0)}).`,
    );
  }
  const supplied = M.design.numeric.filter((c) => !isMissing(row[c])).length;
  if (supplied < 3) {
    w.push(
      "Few measurements supplied, so the certificate rests mostly on regional averages. Expect a conservative result.",
    );
  }
  return w;
}

export interface SensitivityPoint {
  n: number;
  cmsr: number;
  withdrawn: number;
  abstain: boolean;
}

/**
 * Sweep the field's nitrogen rate and recertify at each step.
 *
 * Useful because the certified fraction and the certified *amount* do not move
 * together: a field applying more nitrogen often earns a shallower percentage
 * cut while still releasing more kilograms.
 */
export function sensitivity(
  M: WebModel,
  row: FieldInput,
  tolerance?: number,
  steps = 40,
): SensitivityPoint[] {
  const r = M.ranges[M.treatment_column];
  const lo = r ? Math.max(r.min * 0.8, 20) : 40;
  const hi = r ? r.max * 1.1 : 280;
  const out: SensitivityPoint[] = [];
  for (let i = 0; i < steps; i++) {
    const n = lo + ((hi - lo) * i) / (steps - 1);
    const c = certify(M, { ...row, [M.treatment_column]: n }, tolerance);
    out.push({ n, cmsr: c.cmsr, withdrawn: n * c.cmsr, abstain: c.abstain });
  }
  return out;
}
