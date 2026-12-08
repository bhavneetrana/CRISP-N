import { useRef, useState } from "react";
import { certify } from "../lib/certifier";
import { downloadCsv, parseCsv, toCsv } from "../lib/csv";
import type { FieldInput, WebModel } from "../lib/types";
import { num, pct } from "../lib/format";
import { Button, Stat } from "./ui";

interface Result {
  n: number;
  skipped: number;
  rows: Record<string, unknown>[];
  meanCmsr: number;
  shareAny: number;
  totalN: number;
  shareAbstain: number;
}

/**
 * Certify a whole survey at once.
 *
 * Everything happens in the browser - the file is never uploaded anywhere,
 * which matters because field records carry locations that identify
 * smallholdings.
 */
export function BatchPanel({ model, tolerance }: { model: WebModel; tolerance: number }) {
  const [res, setRes] = useState<Result | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);
  const fileRef = useRef<HTMLInputElement>(null);

  const handle = async (file: File) => {
    setError(null);
    setCopied(false);
    try {
      const text = await file.text();
      const parsed = parseCsv(text, [...model.design.numeric, model.treatment_column]);
      if (parsed.rows.length === 0) {
        setError("No usable rows found. The file needs a header row and at least one record.");
        return;
      }
      const missing = ["region", model.treatment_column].filter(
        (c) => !parsed.headers.includes(c),
      );
      if (missing.length) {
        setError(
          `Missing required column(s): ${missing.join(", ")}. ` +
            `Found: ${parsed.headers.slice(0, 12).join(", ")}${parsed.headers.length > 12 ? "…" : ""}`,
        );
        return;
      }

      const out = parsed.rows.map((row: FieldInput, i) => {
        const c = certify(model, row, tolerance);
        const nRate = Number(row[model.treatment_column]) || 0;
        return {
          row: i + 1,
          region: row.region ?? "",
          variety_type: row.variety_type ?? "",
          n_rate_kg_ha: nRate,
          cmsr: c.cmsr,
          n_withdrawn_kg_ha: Number((nRate * c.cmsr).toFixed(2)),
          n_retained_kg_ha: Number((nRate * (1 - c.cmsr)).toFixed(2)),
          predicted_yield_t_ha: Number(c.yieldBase.toFixed(3)),
          bound_rel: Number.isFinite(c.ladder[0]?.rel) ? Number(c.ladder[0].rel.toFixed(4)) : "",
          evidence_tier: c.tier,
          abstained: c.abstain,
        };
      });

      const cmsrs = out.map((r) => r.cmsr);
      setRes({
        n: out.length,
        skipped: parsed.skipped,
        rows: out,
        meanCmsr: cmsrs.reduce((a, b) => a + b, 0) / cmsrs.length,
        shareAny: cmsrs.filter((c) => c > 0).length / cmsrs.length,
        totalN: out.reduce((a, r) => a + r.n_withdrawn_kg_ha, 0),
        shareAbstain: out.filter((r) => r.abstained).length / out.length,
      });
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not read that file.");
    }
  };

  const csv = res ? toCsv(res.rows) : "";

  return (
    <div className="space-y-4">
      <div
        onDragOver={(e) => e.preventDefault()}
        onDrop={(e) => {
          e.preventDefault();
          const f = e.dataTransfer.files?.[0];
          if (f) void handle(f);
        }}
        className="rounded-2xl border-2 border-dashed border-line bg-sunken p-7 text-center"
      >
        <p className="text-[13.5px] font-semibold">Drop a CSV of fields here</p>
        <p className="mx-auto mt-1 max-w-md text-[12px] leading-relaxed text-ink-2">
          Needs a <code className="font-mono">region</code> column and{" "}
          <code className="font-mono">{model.treatment_column}</code>. Everything else is
          optional and unknown columns are ignored, so a survey export can go in whole.
          Empty cells are read as <em>not measured</em>, never as zero.
        </p>
        <div className="mx-auto mt-3 max-w-[220px]">
          <Button onClick={() => fileRef.current?.click()}>Choose a file</Button>
        </div>
        <input
          ref={fileRef}
          type="file"
          accept=".csv,text/csv"
          className="hidden"
          onChange={(e) => {
            const f = e.target.files?.[0];
            if (f) void handle(f);
          }}
        />
        <p className="mt-3 text-[11.5px] text-ink-3">
          Processed entirely in your browser. Nothing is uploaded.
        </p>
      </div>

      {error && (
        <p className="rounded-xl border border-bad/40 bg-bad/10 px-3.5 py-2.5 text-[12.5px] text-bad">
          {error}
        </p>
      )}

      {res && (
        <>
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
            <Stat label="Fields" value={res.n.toLocaleString()} note={res.skipped ? `${res.skipped} malformed rows skipped` : "all rows parsed"} />
            <Stat label="Given a cut" value={pct(res.shareAny, 1)} note={`mean ${pct(res.meanCmsr, 1)}`} tone="good" />
            <Stat label="Nitrogen released" value={`${num(res.totalN, 0)} kg`} note="summed across all fields" />
            <Stat label="Abstained" value={pct(res.shareAbstain, 1)} note="no claim made either way" />
          </div>

          <div className="flex gap-3">
            <Button
              onClick={() => {
                if (!downloadCsv("crispn_certificates.csv", csv)) {
                  void navigator.clipboard?.writeText(csv).then(() => setCopied(true));
                }
              }}
            >
              Download results CSV
            </Button>
            <Button
              variant="ghost"
              onClick={() => {
                void navigator.clipboard?.writeText(csv).then(() => setCopied(true));
              }}
            >
              {copied ? "Copied" : "Copy CSV"}
            </Button>
          </div>

          <div className="overflow-x-auto rounded-xl border border-line">
            <table className="w-full text-[12px]">
              <thead className="bg-sunken text-left text-ink-3">
                <tr>
                  {["#", "region", "N rate", "CMSR", "withdrawn", "tier"].map((h) => (
                    <th key={h} className="px-3 py-2 font-semibold uppercase tracking-wider">
                      {h}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {res.rows.slice(0, 25).map((r) => (
                  <tr key={String(r.row)} className="border-t border-line">
                    <td className="px-3 py-1.5 text-ink-3">{String(r.row)}</td>
                    <td className="px-3 py-1.5">{String(r.region)}</td>
                    <td className="tnum px-3 py-1.5">{num(Number(r.n_rate_kg_ha), 0)}</td>
                    <td className="tnum px-3 py-1.5 font-semibold">
                      {pct(Number(r.cmsr), 0)}
                    </td>
                    <td className="tnum px-3 py-1.5">{num(Number(r.n_withdrawn_kg_ha), 1)}</td>
                    <td className="px-3 py-1.5 text-ink-2">{String(r.evidence_tier)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            {res.rows.length > 25 && (
              <p className="border-t border-line px-3 py-2 text-[11.5px] text-ink-3">
                Showing 25 of {res.rows.length.toLocaleString()} — the download has all of them.
              </p>
            )}
          </div>
        </>
      )}
    </div>
  );
}
