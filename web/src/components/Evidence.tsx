import type { WebModel } from "../lib/types";
import { Card, Stat } from "./ui";

/** Measured on the benchmark, the only setting where the truth is known. */
const VALIDATION = [
  { label: "Fields certified", value: "81.7%", note: "mean cut 16.1%, releasing 23.5 kg N/ha", tone: "good" as const },
  { label: "Class coverage", value: "100%", note: "against a 90% target — conservative, as theory predicts" },
  { label: "False certification", value: "8.3%", note: "class level, against a 10% budget" },
  { label: "Over-issued vs oracle", value: "9.1%", note: "just inside the error budget" },
  { label: "Individual vs class bound", value: "8.7–18.2×", note: "why certification is per class, not per field", tone: "bad" as const },
  { label: "vs a blanket 25% cut", value: "26.6% → 8.9%", note: "share of fields losing more than 5% yield", tone: "good" as const },
];

export function EvidencePanel({ model }: { model: WebModel }) {
  const p = model.provenance;
  const c = model.certification;
  return (
    <div className="space-y-5">
      <Card
        title="How it was validated"
        hint={`From the committed reference run: ${p.rows.toLocaleString()} fields across ${p.regions.length} regions, tolerance ${(100 * c.tolerance).toFixed(0)}%, ${(100 * (1 - c.alpha)).toFixed(0)}% confidence simultaneous across ${c.union_bound_tests} tests.`}
      >
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {VALIDATION.map((v) => (
            <Stat key={v.label} {...v} />
          ))}
        </div>
      </Card>

      <Card title="What this model is">
        <dl className="grid grid-cols-1 gap-x-6 gap-y-2 text-[13px] sm:grid-cols-2">
          {[
            ["Data source", p.data_source === "synthetic" ? "semi-synthetic benchmark" : "survey data"],
            ["Fields", p.rows.toLocaleString()],
            ["Regions", p.regions.join(", ")],
            ["Learner", p.learner],
            ["Doses tested", model.doses.map((d) => `${Math.round(100 * d.dose)}%`).join(" · ")],
            ["Trained", new Date(p.trained_at).toISOString().slice(0, 10)],
          ]
            .filter(([, v]) => v !== "")
            .map(([k, v]) => (
              <div key={k} className="flex justify-between gap-4 border-b border-line py-1.5">
                <dt className="text-ink-3">{k}</dt>
                <dd className="text-right font-medium">{v}</dd>
              </div>
            ))}
        </dl>
      </Card>

      <Card title="Three things this does not claim">
        <ul className="list-disc space-y-2 pl-5 text-[13px] leading-relaxed text-ink-2">
          <li>
            <strong className="text-ink">That nano urea raises yield.</strong> The surveys
            run 2016–2021 and the product launched in 2021, so nothing here can estimate
            its effect. Only the granular cut is certified.
          </li>
          <li>
            <strong className="text-ink">That any single field is safe.</strong> The
            guarantee is about a class of fields. Individual members can still exceed the
            tolerance, and the reference run measures how often: 11.2% at field level
            against 8.3% at class level.
          </li>
          <li>
            <strong className="text-ink">That causal methods beat predictive ones.</strong>{" "}
            On this benchmark they do not — a plain yield surface recovers the true effect
            to within 0.4%. What the causal machinery buys is a valid bound, not a better
            point estimate.
          </li>
        </ul>
      </Card>
    </div>
  );
}
