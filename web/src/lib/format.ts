/** Display formatters.
 *
 * Kept out of the component files so each of those exports components only —
 * mixing the two breaks React Fast Refresh during development.
 */

export const pct = (v: number, d = 1) =>
  Number.isFinite(v) ? `${(100 * v).toFixed(d)}%` : "—";

export const num = (v: number, d = 2) => (Number.isFinite(v) ? v.toFixed(d) : "—");

export const inr = (v: number) =>
  Number.isFinite(v) ? `₹${Math.round(v).toLocaleString("en-IN")}` : "—";
