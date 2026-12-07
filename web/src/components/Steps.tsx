import type { ReactNode } from "react";

/** A big, obvious choice card. Sized for a thumb and for a young reader. */
export function Choice({
  active,
  onClick,
  emoji,
  title,
  note,
}: {
  active: boolean;
  onClick: () => void;
  emoji: string;
  title: string;
  note?: string;
}) {
  return (
    <button
      onClick={onClick}
      aria-pressed={active}
      className={`flex w-full items-center gap-3 rounded-2xl border-2 px-4 py-3 text-left transition ${
        active
          ? "border-[#2e9e5b] bg-[#e7f6ec] dark:bg-[#1b3326]"
          : "border-[#e2d5b8] bg-[var(--paper)] hover:border-[#9fd4a7] dark:border-[#3a3328]"
      }`}
    >
      <span className="text-[26px] leading-none" aria-hidden>
        {emoji}
      </span>
      <span className="min-w-0">
        <span className="block text-[15px] font-bold text-ink">{title}</span>
        {note && <span className="block text-[12.5px] leading-snug text-ink-2">{note}</span>}
      </span>
    </button>
  );
}

function Sack({ faded }: { faded: boolean }) {
  return (
    <svg width="20" height="24" viewBox="0 0 20 24" aria-hidden
      style={{ opacity: faded ? 0.22 : 1 }}>
      <path d="M5 6 Q10 3 15 6 L17 20 Q17 22 15 22 L5 22 Q3 22 3 20 Z"
        fill={faded ? "#9aa79d" : "#e0b96a"} />
      <path d="M5 6 Q10 3 15 6 L15 8 Q10 5.5 5 8 Z" fill={faded ? "#8d9a92" : "#c99d4c"} />
      <circle cx="10" cy="14" r="3" fill={faded ? "#7d8a82" : "#8a6a2c"} opacity=".55" />
    </svg>
  );
}

/**
 * Urea drawn as sacks, with the certified cut faded out.
 *
 * A percentage is an abstraction; ten sacks with two greyed out is not. This
 * is the one place the whole result becomes concrete, so it is worth the pixels.
 */
export function SackRow({ totalKg, removedKg }: { totalKg: number; removedKg: number }) {
  const perSack = 10;
  const total = Math.max(1, Math.round(totalKg / perSack));
  const removed = Math.round(removedKg / perSack);
  // The caption repeats the exact kilograms as well as the sack count. Drawing
  // three sacks for 28 kg and captioning it "3 sacks" invites the obvious
  // objection that three tens are thirty - naming both keeps the picture a
  // picture and the number a number.
  return (
    <div>
      <div className="flex flex-wrap gap-1">
        {Array.from({ length: total }, (_, i) => (
          <Sack key={i} faded={i >= total - removed} />
        ))}
      </div>
      <p className="mt-1.5 text-[12px] text-ink-2">
        One sack is about {perSack} kg.{" "}
        {removed > 0
          ? `Put back ${Math.round(removedKg)} kg — roughly ${removed} ${removed === 1 ? "sack" : "sacks"}.`
          : "Keep them all for now."}
      </p>
    </div>
  );
}

export function StepShell({
  title,
  children,
  onBack,
  onNext,
  nextLabel = "Next",
  nextDisabled,
  skip,
}: {
  title: string;
  children: ReactNode;
  onBack?: () => void;
  onNext?: () => void;
  nextLabel?: string;
  nextDisabled?: boolean;
  skip?: () => void;
}) {
  return (
    <div className="pop-in">
      <h2 className="mb-3 text-[20px] font-extrabold tracking-tight text-ink">{title}</h2>
      {children}
      <div className="mt-5 flex items-center gap-3">
        {onBack && (
          <button
            onClick={onBack}
            className="rounded-xl border-2 border-[#e2d5b8] px-4 py-2.5 text-[14px] font-semibold text-ink-2 hover:text-ink dark:border-[#3a3328]"
          >
            ← Back
          </button>
        )}
        {skip && (
          <button
            onClick={skip}
            className="rounded-xl px-3 py-2.5 text-[14px] font-semibold text-ink-2 underline underline-offset-4 hover:text-ink"
          >
            Skip this
          </button>
        )}
        <div className="flex-1" />
        {onNext && (
          <button
            onClick={onNext}
            disabled={nextDisabled}
            className="rounded-xl bg-[#2e9e5b] px-6 py-2.5 text-[15px] font-bold text-white transition hover:brightness-110 disabled:opacity-40"
          >
            {nextLabel} →
          </button>
        )}
      </div>
    </div>
  );
}

/** A labelled slider that shows its value in words a child can read. */
export function BigSlider({
  value,
  min,
  max,
  step = 1,
  onChange,
  unit,
}: {
  value: number;
  min: number;
  max: number;
  step?: number;
  onChange: (v: number) => void;
  unit: string;
}) {
  return (
    <div>
      <div className="mb-2 flex items-baseline gap-2">
        <span className="tnum text-[38px] font-extrabold leading-none text-[#2e9e5b]">
          {Math.round(value)}
        </span>
        <span className="text-[14px] font-semibold text-ink-2">{unit}</span>
      </div>
      <input
        type="range"
        min={min}
        max={max}
        step={step}
        value={value}
        onChange={(e) => onChange(Number(e.target.value))}
        className="h-3 w-full cursor-pointer appearance-none rounded-full bg-[#e2d5b8] accent-[#2e9e5b] dark:bg-[#3a3328]"
      />
      <div className="mt-1 flex justify-between text-[11.5px] text-ink-3">
        <span>{min} (a little)</span>
        <span>{max} (a lot)</span>
      </div>
    </div>
  );
}
