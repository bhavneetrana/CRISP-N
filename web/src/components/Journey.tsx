import { useEffect, useRef, useState } from "react";
import { Mascot, type Mood } from "./Mascot";

export interface Stop {
  id: string;
  label: string;
  done: boolean;
}

/**
 * The track Kisan walks along.
 *
 * The journey is the progress indicator: a child reads "how far along am I"
 * from where the character is standing, without having to decode a bar or a
 * step count. Walking is triggered by the step changing, and the character
 * faces the direction of travel so going back reads as going back.
 */
export function Journey({
  stops,
  current,
  mood,
  onJump,
}: {
  stops: Stop[];
  current: number;
  mood: Mood;
  onJump: (i: number) => void;
}) {
  const [walking, setWalking] = useState(false);
  const [flip, setFlip] = useState(false);
  const prev = useRef(current);

  useEffect(() => {
    if (prev.current === current) return;
    setFlip(current < prev.current);
    prev.current = current;
    setWalking(true);
    const t = setTimeout(() => setWalking(false), 900);
    return () => clearTimeout(t);
  }, [current]);

  const pos = stops.length > 1 ? (current / (stops.length - 1)) * 100 : 0;

  return (
    <div className="relative select-none pt-[104px] pb-2">
      {/* the walker */}
      <div
        className="pointer-events-none absolute bottom-7 z-10 transition-[left] duration-[900ms] ease-in-out"
        style={{ left: `calc(${pos}% - 28px)` }}
      >
        <Mascot mood={walking ? "walking" : mood} size={56} flip={flip} />
      </div>

      {/* the path */}
      <div className="relative mx-auto h-2 rounded-full bg-[#dcc9a8] dark:bg-[#3a3328]">
        <div
          className="absolute inset-y-0 left-0 rounded-full bg-[#9fd4a7] transition-[width] duration-[900ms] ease-in-out dark:bg-[#2f6b42]"
          style={{ width: `${pos}%` }}
        />
        {stops.map((s, i) => {
          const reached = i <= current;
          return (
            <button
              key={s.id}
              onClick={() => onJump(i)}
              aria-label={`Go to: ${s.label}`}
              aria-current={i === current ? "step" : undefined}
              className="absolute -top-1.5 flex -translate-x-1/2 flex-col items-center"
              style={{ left: `${stops.length > 1 ? (i / (stops.length - 1)) * 100 : 0}%` }}
            >
              <span
                className={`grid h-5 w-5 place-items-center rounded-full border-2 text-[10px] font-bold transition ${
                  reached
                    ? "border-[#2e9e5b] bg-[#2e9e5b] text-white"
                    : "border-[#c9b793] bg-[var(--color-surface)] text-ink-3"
                }`}
              >
                {s.done ? "✓" : i + 1}
              </span>
              <span
                className={`mt-1.5 hidden whitespace-nowrap text-[11px] font-semibold sm:block ${
                  i === current ? "text-ink" : "text-ink-3"
                }`}
              >
                {s.label}
              </span>
            </button>
          );
        })}
      </div>
    </div>
  );
}

/** A speech bubble, so the guidance comes from the character rather than the page. */
export function Says({ children, mood = "idle" }: { children: React.ReactNode; mood?: Mood }) {
  return (
    <div className="pop-in flex items-end gap-3">
      <div className="shrink-0">
        <Mascot mood={mood} size={64} />
      </div>
      <div className="relative mb-3 flex-1 rounded-2xl border-2 border-[#e2d5b8] bg-[#fffdf6] px-4 py-3 text-[14px] leading-relaxed text-[#3d3024] dark:border-[#3a3328] dark:bg-[#20231d] dark:text-[#e8efe9]">
        <span
          className="absolute -left-2 bottom-3 h-3 w-3 rotate-45 border-b-2 border-l-2 border-[#e2d5b8] bg-[#fffdf6] dark:border-[#3a3328] dark:bg-[#20231d]"
          aria-hidden
        />
        {children}
      </div>
    </div>
  );
}

/** Decorative sky, sun and field so the page reads as a place, not a form. */
export function Scene() {
  return (
    <svg
      viewBox="0 0 400 70"
      preserveAspectRatio="none"
      className="pointer-events-none absolute inset-x-0 top-0 h-[70px] w-full"
      aria-hidden
    >
      <rect width="400" height="70" fill="var(--sky)" />
      {/* Sun and clouds sit in the right half only: the heading occupies the
          left, and a cloud drifting behind it costs legibility for decoration. */}
      <g className="sun-rays">
        <circle cx="332" cy="46" r="10" fill="var(--sun)" />
      </g>
      <circle cx="332" cy="46" r="6.5" fill="var(--sun-core)" />
      <ellipse cx="228" cy="20" rx="20" ry="7" fill="var(--cloud)" />
      <ellipse cx="248" cy="16" rx="13" ry="6" fill="var(--cloud)" />
      <ellipse cx="300" cy="25" rx="16" ry="6" fill="var(--cloud)" />
      <path d="M0 52 Q100 42 200 52 Q300 62 400 50 L400 70 L0 70 Z" fill="var(--grass)" />
    </svg>
  );
}
