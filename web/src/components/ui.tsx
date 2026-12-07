import type { ReactNode } from "react";

export const pct = (v: number, d = 1) =>
  Number.isFinite(v) ? `${(100 * v).toFixed(d)}%` : "—";
export const num = (v: number, d = 2) => (Number.isFinite(v) ? v.toFixed(d) : "—");
export const inr = (v: number) =>
  Number.isFinite(v) ? `₹${Math.round(v).toLocaleString("en-IN")}` : "—";

export function Card({
  title,
  hint,
  children,
  className = "",
}: {
  title?: string;
  hint?: ReactNode;
  children: ReactNode;
  className?: string;
}) {
  return (
    <section
      className={`rounded-2xl border border-line bg-surface p-5 ${className}`}
    >
      {title && <h2 className="text-[15px] font-semibold tracking-tight">{title}</h2>}
      {hint && <p className="mt-1 mb-4 text-[12.5px] leading-relaxed text-ink-2">{hint}</p>}
      {children}
    </section>
  );
}

export function Chip({
  children,
  tone = "plain",
}: {
  children: ReactNode;
  tone?: "plain" | "warn" | "good";
}) {
  const tones = {
    plain: "border-line text-ink-2",
    warn: "border-warn text-warn",
    good: "border-accent text-accent",
  };
  return (
    <span
      className={`whitespace-nowrap rounded-full border bg-sunken px-2.5 py-1 text-[11.5px] ${tones[tone]}`}
    >
      {children}
    </span>
  );
}

export function Stat({
  label,
  value,
  note,
  tone = "plain",
}: {
  label: string;
  value: ReactNode;
  note?: ReactNode;
  tone?: "plain" | "good" | "bad";
}) {
  const colour =
    tone === "good" ? "text-accent" : tone === "bad" ? "text-bad" : "text-ink";
  return (
    <div className="rounded-xl border border-line bg-sunken px-3.5 py-3">
      <div className="text-[10.5px] font-semibold uppercase tracking-wider text-ink-3">
        {label}
      </div>
      <div className={`tnum mt-0.5 text-[21px] font-bold tracking-tight ${colour}`}>
        {value}
      </div>
      {note && <div className="mt-0.5 text-[11.5px] leading-snug text-ink-2">{note}</div>}
    </div>
  );
}

export function Labelled({
  label,
  unit,
  children,
}: {
  label: ReactNode;
  unit?: string;
  children: ReactNode;
}) {
  return (
    <label className="block text-[12px] text-ink-2">
      <span>
        {label} {unit && <span className="text-ink-3">{unit}</span>}
      </span>
      <div className="mt-1">{children}</div>
    </label>
  );
}

const control =
  "w-full rounded-lg border border-line bg-canvas px-2.5 py-2 text-[14px] text-ink " +
  "outline-none focus:border-accent focus:ring-2 focus:ring-accent/30";

export function NumberInput({
  value,
  onChange,
  placeholder = "—",
  step = 1,
  min,
  max,
}: {
  value: number | null;
  onChange: (v: number | null) => void;
  placeholder?: string;
  step?: number;
  min?: number;
  max?: number;
}) {
  return (
    <input
      type="number"
      className={`${control} tnum`}
      value={value ?? ""}
      step={step}
      min={min}
      max={max}
      placeholder={placeholder}
      onChange={(e) => onChange(e.target.value === "" ? null : Number(e.target.value))}
    />
  );
}

export function Select({
  value,
  onChange,
  options,
}: {
  value: string;
  onChange: (v: string) => void;
  options: { value: string; label: string }[];
}) {
  return (
    <select className={control} value={value} onChange={(e) => onChange(e.target.value)}>
      {options.map((o) => (
        <option key={o.value} value={o.value}>
          {o.label}
        </option>
      ))}
    </select>
  );
}

export function Button({
  children,
  onClick,
  variant = "primary",
  type = "button",
  disabled,
}: {
  children: ReactNode;
  onClick?: () => void;
  variant?: "primary" | "ghost";
  type?: "button" | "submit";
  disabled?: boolean;
}) {
  const styles =
    variant === "primary"
      ? "bg-accent text-white dark:text-[#07130d] font-semibold hover:brightness-110"
      : "bg-sunken text-ink-2 border border-line hover:text-ink";
  return (
    <button
      type={type}
      onClick={onClick}
      disabled={disabled}
      className={`w-full rounded-xl px-4 py-2.5 text-[14px] transition disabled:opacity-50 ${styles}`}
    >
      {children}
    </button>
  );
}

export function Tabs<T extends string>({
  tabs,
  active,
  onChange,
}: {
  tabs: { id: T; label: string }[];
  active: T;
  onChange: (id: T) => void;
}) {
  return (
    <div
      role="tablist"
      className="inline-flex gap-1 rounded-xl border border-line bg-sunken p-1"
    >
      {tabs.map((t) => (
        <button
          key={t.id}
          role="tab"
          aria-selected={active === t.id}
          onClick={() => onChange(t.id)}
          className={`rounded-lg px-3.5 py-1.5 text-[13px] transition ${
            active === t.id
              ? "bg-surface font-semibold text-ink shadow-sm"
              : "text-ink-2 hover:text-ink"
          }`}
        >
          {t.label}
        </button>
      ))}
    </div>
  );
}

export function Details({ summary, children }: { summary: string; children: ReactNode }) {
  return (
    <details className="group rounded-xl border border-line bg-sunken px-3.5 py-2.5">
      <summary className="cursor-pointer list-none text-[12px] font-semibold uppercase tracking-wider text-ink-3 marker:hidden">
        <span className="inline-block w-4 transition group-open:rotate-90">›</span>
        {summary}
      </summary>
      <div className="mt-3">{children}</div>
    </details>
  );
}
