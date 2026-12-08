import { useMemo } from "react";
import { sensitivity } from "../lib/certifier";
import type { FieldInput, WebModel } from "../lib/types";
import { num } from "../lib/format";

/**
 * How the certificate responds to the field's own nitrogen rate.
 *
 * Two series, because they disagree and the disagreement is the point: the
 * certified *fraction* usually falls as a field applies more nitrogen, while
 * the certified *amount* in kg/ha keeps rising. A farmer cares about the
 * kilograms; a percentage alone is misleading.
 */
export function SensitivityChart({
  model,
  row,
  tolerance,
  currentN,
}: {
  model: WebModel;
  row: FieldInput;
  tolerance: number;
  currentN: number;
}) {
  const data = useMemo(
    () => sensitivity(model, row, tolerance),
    [model, row, tolerance],
  );

  const W = 560;
  const H = 190;
  const P = { l: 40, r: 44, t: 14, b: 28 };
  const xs = data.map((d) => d.n);
  const x0 = Math.min(...xs);
  const x1 = Math.max(...xs);
  const maxCut = Math.max(0.5, ...data.map((d) => d.cmsr));
  const maxKg = Math.max(1, ...data.map((d) => d.withdrawn));

  const px = (n: number) => P.l + ((n - x0) / (x1 - x0)) * (W - P.l - P.r);
  const pyCut = (v: number) => H - P.b - (v / maxCut) * (H - P.t - P.b);
  const pyKg = (v: number) => H - P.b - (v / maxKg) * (H - P.t - P.b);

  const stepPath = (acc: (d: (typeof data)[0]) => number, py: (v: number) => number) => {
    let d = "";
    data.forEach((pt, i) => {
      const X = px(pt.n);
      const Y = py(acc(pt));
      if (i === 0) d += `M ${X} ${Y}`;
      else d += ` L ${X} ${py(acc(data[i - 1]))} L ${X} ${Y}`;
    });
    return d;
  };

  const here = data.reduce((best, d) =>
    Math.abs(d.n - currentN) < Math.abs(best.n - currentN) ? d : best,
  );

  return (
    <div>
      <svg viewBox={`0 0 ${W} ${H}`} className="w-full" role="img"
        aria-label="Certified reduction against applied nitrogen rate">
        {[0, 0.25, 0.5, 0.75, 1].map((f) => (
          <g key={f}>
            <line
              x1={P.l} x2={W - P.r}
              y1={pyCut(f * maxCut)} y2={pyCut(f * maxCut)}
              stroke="var(--color-line)" strokeWidth="1"
            />
            <text x={P.l - 6} y={pyCut(f * maxCut) + 3} textAnchor="end"
              className="fill-[var(--color-ink-3)] text-[9px]">
              {Math.round(100 * f * maxCut)}%
            </text>
            <text x={W - P.r + 6} y={pyKg(f * maxKg) + 3}
              className="fill-[var(--color-ink-3)] text-[9px]">
              {Math.round(f * maxKg)}
            </text>
          </g>
        ))}

        <line x1={px(here.n)} x2={px(here.n)} y1={P.t} y2={H - P.b}
          stroke="var(--color-ink-3)" strokeWidth="1" strokeDasharray="3 3" />

        <path d={stepPath((d) => d.withdrawn, pyKg)} fill="none"
          stroke="var(--color-ink-3)" strokeWidth="1.6" strokeDasharray="5 3" />
        <path d={stepPath((d) => d.cmsr, pyCut)} fill="none"
          stroke="var(--color-accent)" strokeWidth="2.2" />

        <circle cx={px(here.n)} cy={pyCut(here.cmsr)} r="4" fill="var(--color-accent)" />

        {[x0, (x0 + x1) / 2, x1].map((n) => (
          <text key={n} x={px(n)} y={H - 8} textAnchor="middle"
            className="fill-[var(--color-ink-3)] text-[9px]">
            {Math.round(n)}
          </text>
        ))}
      </svg>

      <div className="mt-1 flex flex-wrap items-center justify-between gap-2 text-[11.5px] text-ink-2">
        <span className="flex items-center gap-1.5">
          <span className="inline-block h-0.5 w-4 bg-accent" /> certified cut (%)
        </span>
        <span className="flex items-center gap-1.5">
          <span className="inline-block h-0.5 w-4 border-t-2 border-dashed border-ink-3" />{" "}
          nitrogen released (kg/ha)
        </span>
        <span className="tnum">
          at {Math.round(here.n)} kg/ha → {Math.round(100 * here.cmsr)}% ={" "}
          {num(here.withdrawn, 1)} kg
        </span>
      </div>
    </div>
  );
}
