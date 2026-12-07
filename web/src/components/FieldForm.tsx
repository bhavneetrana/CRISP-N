import type { FieldInput, WebModel } from "../lib/types";
import { Button, Details, Labelled, NumberInput, Select } from "./ui";

/** Only three inputs are needed to get a certificate; the rest sharpen it. */
const SOIL = [
  { key: "soil_ph", label: "pH", step: 0.1 },
  { key: "soil_oc", label: "Organic C", unit: "%", step: 0.01 },
  { key: "soil_cec", label: "CEC", step: 0.1 },
  { key: "soil_sand", label: "Sand", unit: "%", step: 1 },
  { key: "soil_clay", label: "Clay", unit: "%", step: 1 },
  { key: "soil_n", label: "Soil N", step: 0.1 },
];

const SEASON = [
  { key: "rainfall_mm", label: "Rainfall", unit: "mm", step: 10 },
  { key: "irrigation_count", label: "Irrigations", step: 1 },
  { key: "n_splits", label: "N splits", step: 1 },
  { key: "p_rate_kg_ha", label: "P₂O₅", unit: "kg/ha", step: 1 },
  { key: "k_rate_kg_ha", label: "K₂O", unit: "kg/ha", step: 1 },
  { key: "field_size_ha", label: "Field size", unit: "ha", step: 0.1 },
  { key: "transplanting_doy", label: "Transplant day", step: 1 },
  { key: "zn_applied", label: "Zinc (0/1)", step: 1 },
];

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

export function FieldForm({
  model,
  row,
  onChange,
  onPreset,
}: {
  model: WebModel;
  row: FieldInput;
  onChange: (row: FieldInput) => void;
  onPreset: (p: Preset) => void;
}) {
  const set = (k: string, v: number | string | null) => onChange({ ...row, [k]: v });
  const n = (k: string) => (row[k] === null || row[k] === undefined ? null : Number(row[k]));

  const grid = (
    items: { key: string; label: string; unit?: string; step: number }[],
  ) => (
    <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
      {items.map((f) => (
        <Labelled key={f.key} label={f.label} unit={f.unit}>
          <NumberInput value={n(f.key)} step={f.step} onChange={(v) => set(f.key, v)} />
        </Labelled>
      ))}
    </div>
  );

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
        <Labelled label="Region">
          <Select
            value={String(row.region ?? "")}
            onChange={(v) => set("region", v)}
            options={model.provenance.regions.map((r) => ({ value: r, label: r }))}
          />
        </Labelled>
        <Labelled label="Variety">
          <Select
            value={String(row.variety_type ?? "improved")}
            onChange={(v) => set("variety_type", v)}
            options={[
              { value: "improved", label: "Improved" },
              { value: "hybrid", label: "Hybrid" },
              { value: "local", label: "Local" },
            ]}
          />
        </Labelled>
      </div>

      <Labelled label="Nitrogen currently applied" unit="kg N / ha">
        <NumberInput
          value={n("n_rate_kg_ha")}
          min={1}
          max={499}
          onChange={(v) => set("n_rate_kg_ha", v)}
        />
      </Labelled>

      <Details summary="Soil (optional)">{grid(SOIL)}</Details>
      <Details summary="Season & management (optional)">{grid(SEASON)}</Details>

      <div className="rounded-xl border border-line bg-sunken p-3">
        <div className="mb-2 text-[10.5px] font-semibold uppercase tracking-wider text-ink-3">
          Try an example
        </div>
        <div className="space-y-1.5">
          {presetsFor(model).map((p) => (
            <button
              key={p.name}
              onClick={() => onPreset(p)}
              className="w-full rounded-lg border border-line bg-surface px-3 py-2 text-left transition hover:border-accent"
            >
              <div className="text-[13px] font-semibold text-ink">{p.name}</div>
              <div className="text-[11.5px] leading-snug text-ink-2">{p.note}</div>
            </button>
          ))}
        </div>
      </div>

      <Button
        variant="ghost"
        onClick={() =>
          onChange({
            region: model.provenance.regions[0],
            variety_type: "improved",
            n_rate_kg_ha: Math.round(model.ranges[model.treatment_column]?.median ?? 140),
          })
        }
      >
        Clear all measurements
      </Button>
    </div>
  );
}
