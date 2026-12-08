/** Example fields, chosen to show the interesting cases.
 *
 * In their own module so the component file exports components only, which
 * is what React Fast Refresh needs.
 */
import type { FieldInput, WebModel } from "./types";

export interface Preset {
  name: string;
  note: string;
  row: FieldInput;
}

export function presetsFor(M: WebModel): Preset[] {
  const r = M.provenance.regions;
  const pick = (want: string) => (r.includes(want) ? want : r[0]);
  return [
    {
      name: "Heavy applier, poor soil",
      note: "high nitrogen on low organic carbon — the hardest case to certify",
      row: {
        region: pick("Eastern-IGP"),
        variety_type: "hybrid",
        n_rate_kg_ha: 185,
        soil_oc: 0.42,
        soil_ph: 7.1,
        soil_cec: 12,
        rainfall_mm: 1180,
        irrigation_count: 3,
        n_splits: 2,
      },
    },
    {
      name: "Rich soil, moderate rate",
      note: "high organic carbon supplies its own nitrogen, so cuts cost less",
      row: {
        region: pick("Western-IGP"),
        variety_type: "improved",
        n_rate_kg_ha: 150,
        soil_oc: 1.15,
        soil_ph: 7.6,
        soil_cec: 24,
        rainfall_mm: 760,
        irrigation_count: 6,
        n_splits: 3,
      },
    },
    {
      name: "Barely any detail",
      note: "only the three required inputs — see how much the certificate suffers",
      row: {
        region: pick("Central-India"),
        variety_type: "local",
        n_rate_kg_ha: 120,
      },
    },
  ];
}
