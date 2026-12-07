/** Minimal CSV read/write for batch certification. No dependency needed. */
import type { FieldInput } from "./types";

/** Split a line on commas, honouring double-quoted fields. */
function splitLine(line: string): string[] {
  const out: string[] = [];
  let cur = "";
  let quoted = false;
  for (let i = 0; i < line.length; i++) {
    const ch = line[i];
    if (quoted) {
      if (ch === '"' && line[i + 1] === '"') {
        cur += '"';
        i++;
      } else if (ch === '"') quoted = false;
      else cur += ch;
    } else if (ch === '"') quoted = true;
    else if (ch === ",") {
      out.push(cur);
      cur = "";
    } else cur += ch;
  }
  out.push(cur);
  return out.map((s) => s.trim());
}

export interface ParsedCsv {
  rows: FieldInput[];
  headers: string[];
  skipped: number;
}

/**
 * Parse a CSV into field inputs.
 *
 * Unrecognised columns are ignored rather than rejected, so a survey export can
 * be dropped in whole. An empty cell stays `null`, which the certifier reads as
 * "not measured" - not as a zero and not as the average.
 */
export function parseCsv(text: string, numericColumns: string[]): ParsedCsv {
  const lines = text.split(/\r?\n/).filter((l) => l.trim().length > 0);
  if (lines.length < 2) return { rows: [], headers: [], skipped: 0 };

  const headers = splitLine(lines[0]);
  const numeric = new Set(numericColumns);
  const rows: FieldInput[] = [];
  let skipped = 0;

  for (let i = 1; i < lines.length; i++) {
    const cells = splitLine(lines[i]);
    if (cells.length !== headers.length) {
      skipped++;
      continue;
    }
    const row: FieldInput = {};
    headers.forEach((h, j) => {
      const raw = cells[j];
      if (raw === "" || raw.toLowerCase() === "na" || raw.toLowerCase() === "nan") {
        row[h] = null;
      } else if (numeric.has(h) || !Number.isNaN(Number(raw))) {
        const n = Number(raw);
        row[h] = Number.isNaN(n) ? raw : n;
      } else {
        row[h] = raw;
      }
    });
    rows.push(row);
  }
  return { rows, headers, skipped };
}

export function toCsv(rows: Record<string, unknown>[]): string {
  if (rows.length === 0) return "";
  const headers = Object.keys(rows[0]);
  const esc = (v: unknown) => {
    const s = v === null || v === undefined ? "" : String(v);
    return /[",\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
  };
  return [
    headers.join(","),
    ...rows.map((r) => headers.map((h) => esc(r[h])).join(",")),
  ].join("\n");
}

/**
 * Hand the user a file.
 *
 * Downloads started by script are refused in some embedded viewers, so the
 * caller is told whether this worked and can fall back to showing the text.
 */
export function downloadCsv(filename: string, csv: string): boolean {
  try {
    const blob = new Blob([csv], { type: "text/csv;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    return true;
  } catch {
    return false;
  }
}
