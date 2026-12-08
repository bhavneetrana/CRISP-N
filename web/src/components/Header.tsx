import type { WebModel } from "../lib/types";
import { pct } from "../lib/format";
import { Chip } from "./ui";

export function Header({
  model,
  theme,
  onTheme,
}: {
  model: WebModel | null;
  theme: "light" | "dark";
  onTheme: (t: "light" | "dark") => void;
}) {
  const p = model?.provenance;
  const c = model?.certification;
  return (
    <header className="sticky top-0 z-10 border-b border-line bg-surface/95 backdrop-blur">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-5 py-3.5">
        <div className="flex items-center gap-3">
          <span className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-accent text-[20px] font-extrabold text-white dark:text-[#08130d]">
            N
          </span>
          <div>
            <h1 className="text-[18px] font-bold leading-tight tracking-tight">CRISP-N</h1>
            <p className="text-[12px] text-ink-2">
              Certified maximum safe reduction of granular urea in rice
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-1.5">
          {p && c ? (
            <>
              <Chip tone={p.data_source === "synthetic" ? "warn" : "good"}>
                {p.data_source === "synthetic" ? "synthetic benchmark" : "survey data"}
              </Chip>
              <Chip>{p.rows.toLocaleString()} fields</Chip>
              <Chip>{pct(1 - c.alpha, 0)} confidence</Chip>
              <Chip>{c.union_bound_tests} simultaneous tests</Chip>
              <Chip>runs in your browser</Chip>
            </>
          ) : (
            <Chip>loading model…</Chip>
          )}
          <button
            onClick={() => onTheme(theme === "dark" ? "light" : "dark")}
            aria-label="Toggle colour theme"
            className="ml-1 rounded-full border border-line bg-sunken px-2.5 py-1 text-[12px] text-ink-2 hover:text-ink"
          >
            {theme === "dark" ? "☾" : "☀"}
          </button>
        </div>
      </div>
    </header>
  );
}
