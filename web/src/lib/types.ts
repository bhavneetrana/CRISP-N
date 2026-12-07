/** Shapes of the exported model file, written by scripts/export_web_model.py. */

export interface DesignSpec {
  numeric: string[];
  categorical: string[];
  missing_flags: string[];
  categories: Record<string, string[]>;
  medians: Record<string, number>;
  names: string[];
  width: number;
}

/** A LightGBM tree flattened into arrays. A child of `-k-1` points at leaf `k`. */
export interface GbmTree {
  f: number[];
  t: number[];
  l: number[];
  r: number[];
  v: number[];
  root: number;
}

export interface GbmModel {
  trees: GbmTree[];
}

/** An sklearn decision tree; `-1` as a child marks a leaf. */
export interface ClassTree {
  children_left: number[];
  children_right: number[];
  feature: number[];
  threshold: number[];
  value: number[];
}

export interface DoseModel {
  dose: number;
  tree: ClassTree;
  /** leaf node index -> doubly-robust upper bound on yield loss, t/ha */
  bounds: Record<string, number>;
  leaf_n: Record<string, number>;
  alpha_family: number;
  n_fit: number;
  n_cal: number;
  overlap: Record<string, number>;
  gap_error: number;
  rules: string;
}

export interface Provenance {
  data_source: "real" | "synthetic";
  rows: number;
  regions: string[];
  varieties: string[];
  years: number[];
  learner: string;
  seed: number;
  tolerance: number;
  alpha: number;
  union_bound_tests: number;
  dose_grid: number[];
  trained_at: string;
  notes: string[];
}

export interface WebModel {
  format: number;
  design: DesignSpec;
  yield_design: DesignSpec;
  yield_model: GbmModel;
  treatment_column: string;
  doses: DoseModel[];
  certification: {
    tolerance: number;
    alpha: number;
    evidence_backed_cap: number;
    union_bound_tests: number;
  };
  nano: {
    retained_75_ci: [number, number];
    full_replacement_mean: number;
    safe_retention_threshold: number;
  };
  provenance: Provenance;
  ranges: Record<string, { min: number; max: number; median: number }>;
}

/** A field as the user describes it. `null` means "not measured". */
export type FieldInput = Record<string, number | string | null>;

export interface Rung {
  dose: number;
  /** monotone upper bound on yield loss, t/ha; Infinity means abstain */
  upper: number;
  /** upper / predicted yield */
  rel: number;
  certified: boolean;
  /** the class's own mean estimated loss, from the tree leaf */
  classEstimate: number;
  leaf: number;
  n: number | undefined;
  rules: string;
}

export type Tier = "evidence-backed" | "experimental" | "none" | "abstain";

export interface Certificate {
  cmsr: number;
  yieldBase: number;
  ladder: Rung[];
  tier: Tier;
  abstain: boolean;
  tolerance: number;
}
