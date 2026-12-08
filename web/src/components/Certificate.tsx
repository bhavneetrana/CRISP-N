import { nanoBounds } from "../lib/certifier";
import type { Certificate as Cert, WebModel } from "../lib/types";
import { num, pct } from "../lib/format";
import { Card } from "./ui";

function verdict(c: Cert) {
  if (c.abstain)
    return {
      head: "No certificate issued — the method abstains.",
      body:
        "The bound could not be computed for this field class, so no claim is made in either direction. " +
        "This is not advice to keep the current rate; it means the data cannot answer the question.",
    };
  if (c.cmsr <= 0)
    return {
      head: "No reduction can be certified.",
      body: `Even the smallest tested cut has an upper bound on yield loss above the ${pct(c.tolerance, 0)} tolerance for this field class.`,
    };
  return {
    head: `Up to ${Math.round(100 * c.cmsr)}% of granular urea can be withdrawn within tolerance.`,
    body:
      c.tier === "evidence-backed"
        ? "Evidence-backed: this depth retains at least 75% of conventional nitrogen, the range where trial meta-analysis found no detectable yield penalty."
        : "Experimental: the statistics support this depth, but it goes beyond the 75% retention band where field trials provide a base. Treat it as a research setting, not extension advice.",
  };
}

export function DoseLadder({ cert }: { cert: Cert }) {
  const tol = cert.tolerance;
  return (
    <div className="space-y-1.5">
      {cert.ladder.map((r) => {
        const frac = Number.isFinite(r.rel) ? Math.min(r.rel / (tol * 2), 1) : 1;
        return (
          <div
            key={r.dose}
            className={`grid grid-cols-[46px_1fr_18px] items-center gap-3 rounded-xl border px-3 py-2.5 ${
              r.certified ? "border-accent/50 bg-accent-soft/40" : "border-line bg-sunken opacity-70"
            }`}
          >
            <div className="tnum text-[14px] font-bold">{Math.round(100 * r.dose)}%</div>
            <div>
              <div className="h-1.5 overflow-hidden rounded-full bg-line">
                <div
                  className={`h-full rounded-full ${r.certified ? "bg-accent" : "bg-bad"}`}
                  style={{ width: `${(100 * frac).toFixed(1)}%` }}
                />
              </div>
              <div className="mt-1 font-mono text-[11px] leading-snug text-ink-2">
                {Number.isFinite(r.rel)
                  ? `bound ${num(r.upper, 3)} t/ha = ${pct(r.rel, 2)} of yield · class estimate ${num(r.classEstimate, 3)} · n=${r.n ?? "—"}`
                  : "bound unavailable — abstains"}
              </div>
            </div>
            <div className="text-center text-[15px]">{r.certified ? "✓" : "·"}</div>
          </div>
        );
      })}
    </div>
  );
}

export function CertificatePanel({
  model,
  cert,
  nRate,
  warnings,
}: {
  model: WebModel;
  cert: Cert;
  nRate: number;
  warnings: string[];
}) {
  const v = verdict(cert);
  const [lo, hi] = nanoBounds(model, cert.cmsr);
  const ceiling = cert.cmsr > 0 ? cert.tolerance : 0;
  const focal = cert.ladder.find((r) => r.dose === cert.cmsr) ?? cert.ladder[0];

  const kv = [
    ["Urea withdrawn", `${num(nRate * cert.cmsr, 1)} kg N/ha`],
    ["Urea retained", `${num(nRate * (1 - cert.cmsr), 1)} kg N/ha`],
    ["Predicted yield", `${num(cert.yieldBase, 2)} t/ha`],
    ["Confidence", pct(1 - model.certification.alpha, 0)],
  ];

  return (
    <div className="space-y-5">
      <div className="flex items-center gap-5 rounded-2xl border border-line bg-sunken p-4">
        <div className="tnum text-[46px] font-bold leading-none tracking-tighter">
          {Math.round(100 * cert.cmsr)}
          <span className="ml-0.5 text-[19px] font-normal text-ink-2">%</span>
        </div>
        <div>
          <p className="text-[14.5px] font-semibold leading-snug">{v.head}</p>
          <p className="mt-1 text-[12.5px] leading-relaxed text-ink-2">{v.body}</p>
        </div>
      </div>

      <div className="grid grid-cols-2 overflow-hidden rounded-xl border border-line">
        {kv.map(([k, val], i) => (
          <div
            key={k}
            className={`bg-surface px-3.5 py-2.5 ${i % 2 === 0 ? "border-r" : ""} ${i < 2 ? "border-b" : ""} border-line`}
          >
            <div className="text-[10.5px] font-semibold uppercase tracking-wider text-ink-3">
              {k}
            </div>
            <div className="tnum mt-0.5 text-[15px] font-semibold">{val}</div>
          </div>
        ))}
      </div>

      <Card
        title="Dose ladder"
        hint="Each rung is tested at a Bonferroni-corrected level, so the whole ladder holds simultaneously. Bounds are forced to increase with dose, which is why the certified set is a prefix."
        className="!p-0 !border-0 !bg-transparent"
      >
        <DoseLadder cert={cert} />
      </Card>

      <div>
        <h3 className="mb-1 text-[12px] font-semibold uppercase tracking-wider text-ink-2">
          Nano-urea substitution
        </h3>
        <p className="mb-2.5 text-[12.5px] leading-relaxed text-ink-2">
          Only the granular cut is certified. The nano-urea contribution is a bounded
          scenario from trial meta-analysis, never an estimate from this data — the
          surveys predate the product.
        </p>
        <div className="grid grid-cols-2 gap-px overflow-hidden rounded-xl border border-line bg-line sm:grid-cols-4">
          {[
            ["Evidence tier", cert.cmsr > 0 ? cert.tier.replace("-", " ") : "no cut certified"],
            ["N retained", `${num(nRate * (1 - cert.cmsr), 1)} kg/ha`],
            ["Worst case", cert.cmsr > 0 ? pct(-ceiling + lo, 1) : "—"],
            ["Best case", cert.cmsr > 0 ? pct(-ceiling + hi, 1) : "—"],
          ].map(([k, val]) => (
            <div key={k} className="bg-surface px-3.5 py-2.5">
              <div className="text-[10.5px] font-semibold uppercase tracking-wider text-ink-3">
                {k}
              </div>
              <div className="tnum mt-0.5 text-[14px] font-semibold">{val}</div>
            </div>
          ))}
        </div>
      </div>

      {warnings.length > 0 && (
        <div>
          <h3 className="mb-1.5 text-[12px] font-semibold uppercase tracking-wider text-warn">
            Caveats
          </h3>
          <ul className="list-disc space-y-1 pl-5 text-[12.5px] leading-relaxed text-warn">
            {warnings.map((w) => (
              <li key={w}>{w}</li>
            ))}
          </ul>
        </div>
      )}

      <details className="rounded-xl border border-line bg-sunken px-3.5 py-2.5">
        <summary className="cursor-pointer text-[12px] font-semibold uppercase tracking-wider text-ink-3">
          Your field's class
        </summary>
        <p className="mt-2 text-[12.5px] leading-relaxed text-ink-2">
          The certificate applies to this class of fields, not to this field alone.
          These are the splits that define the classes at this dose.
        </p>
        <pre className="mt-2 overflow-x-auto rounded-lg bg-canvas p-3 font-mono text-[10.5px] leading-relaxed text-ink-2">
          {focal.rules}
        </pre>
      </details>
    </div>
  );
}
