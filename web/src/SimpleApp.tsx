import { useMemo, useState } from "react";
import { Journey, Says, Scene, type Stop } from "./components/Journey";
import type { Mood } from "./components/Mascot";
import { BigSlider, Choice, SackRow, StepShell } from "./components/Steps";
import { certify } from "./lib/certifier";
import type { Certificate, FieldInput, WebModel } from "./lib/types";

/** Plain names for regions, so a reader does not have to decode an acronym. */
const REGION_LOOK: Record<string, { emoji: string; note: string }> = {
  "Eastern-IGP": { emoji: "🌧️", note: "East of the Ganga plain — lots of rain" },
  "Western-IGP": { emoji: "🚜", note: "West of the Ganga plain — more canals" },
  "Central-India": { emoji: "🏜️", note: "Middle of India — drier land" },
  "Bangladesh-Delta": { emoji: "🌊", note: "River delta — very wet" },
  "Nepal-Terai": { emoji: "⛰️", note: "Flat land below the hills" },
  "Southern-India": { emoji: "🌴", note: "The south — warm all year" },
};

const VARIETIES = [
  { id: "hybrid", emoji: "🌟", title: "Hybrid seed", note: "Bought new each year. Gives more rice." },
  { id: "improved", emoji: "🌾", title: "Improved seed", note: "The most common choice." },
  { id: "local", emoji: "🏡", title: "Local seed", note: "Saved from last year's crop." },
];

const SOIL_Qs = [
  { key: "soil_oc", emoji: "🪱", title: "Is your soil dark and rich?",
    yes: 1.2, no: 0.4, yesText: "Dark and soft", noText: "Pale and hard" },
  { key: "irrigation_count", emoji: "💧", title: "Do you water the field often?",
    yes: 7, no: 2, yesText: "Yes, many times", noText: "No, rain is enough" },
  { key: "n_splits", emoji: "🤲", title: "Do you spread urea in parts?",
    yes: 3, no: 1, yesText: "Yes, 3 times", noText: "No, all at once" },
];

/**
 * Is this field outside what the model has ever seen?
 *
 * The slider deliberately reaches past the training range. Inside it the model
 * interpolates and the answer is worth having; past it the model is guessing,
 * and the guided view says so rather than printing a confident number. The
 * expert view already raises this as a warning - this is the same fact, made
 * readable by a face.
 */
function isExtrapolating(model: WebModel, nRate: number): boolean {
  const r = model.ranges[model.treatment_column];
  return !!r && (nRate > r.max || nRate < r.min);
}

function moodFor(c: Certificate | null, extrapolating = false): Mood {
  if (!c) return "thinking";
  if (c.abstain || extrapolating) return "unsure";
  if (c.cmsr >= 0.2) return "happy";
  if (c.cmsr > 0) return "okay";
  return "sad";
}

export default function SimpleApp({
  model,
  onExpert,
}: {
  model: WebModel;
  onExpert: () => void;
}) {
  const [step, setStep] = useState(0);
  const [row, setRow] = useState<FieldInput>({
    region: model.provenance.regions[0],
    variety_type: "improved",
    [model.treatment_column]: Math.round(model.ranges[model.treatment_column]?.median ?? 140),
  });
  const [soilAnswered, setSoilAnswered] = useState(false);

  const nRate = Number(row[model.treatment_column]) || 0;
  const cert = useMemo(
    () => (nRate > 0 ? certify(model, row) : null),
    [model, row, nRate],
  );
  const extrapolating = isExtrapolating(model, nRate);
  const mood: Mood = step === 4 ? moodFor(cert, extrapolating) : "idle";

  const stops: Stop[] = [
    { id: "where", label: "Your farm", done: step > 0 },
    { id: "seed", label: "Your seed", done: step > 1 },
    { id: "urea", label: "Your urea", done: step > 2 },
    { id: "soil", label: "Your soil", done: step > 3 },
    { id: "answer", label: "Answer", done: false },
  ];

  const set = (k: string, v: number | string | null) => setRow({ ...row, [k]: v });
  const rng = model.ranges[model.treatment_column];

  return (
    <div className="min-h-full bg-[var(--color-canvas)]">
      <div className="relative">
        <Scene />
        <div className="relative mx-auto max-w-2xl px-5 pt-3 pb-5">
          <div className="flex items-start justify-between">
            <div>
              <h1 className="text-[19px] font-extrabold tracking-tight text-[#1c3a28] dark:text-[#cfe9d9]">
                The Urea Helper
              </h1>
              <p className="text-[12.5px] text-[#2f5a41] dark:text-[#9fb0a4]">
                Find out how much urea you can save
              </p>
            </div>
            <button
              onClick={onExpert}
              className="rounded-full border-2 border-[#2e9e5b]/40 bg-[var(--paper)] px-3 py-1.5 text-[12px] font-semibold text-[#2e7a4e] dark:text-[#5fd39a]"
            >
              Show the science
            </button>
          </div>
        </div>
      </div>

      <main className="mx-auto max-w-2xl px-5 pb-16">
        <Journey stops={stops} current={step} mood={mood} onJump={(i) => setStep(Math.min(i, 4))} />

        <div className="mt-4 rounded-3xl border-2 border-[#e2d5b8] bg-[var(--paper)] p-5 dark:border-[#3a3328]">
          {step === 0 && (
            <StepShell title="Where is your farm?" onNext={() => setStep(1)}>
              <Says>Hello! I am Kisan. I will help you save urea. First, where do you farm?</Says>
              <div className="mt-4 grid gap-2">
                {model.provenance.regions.map((r) => {
                  const look = REGION_LOOK[r] ?? { emoji: "📍", note: "" };
                  return (
                    <Choice
                      key={r}
                      active={row.region === r}
                      onClick={() => set("region", r)}
                      emoji={look.emoji}
                      title={r.replace(/-/g, " ")}
                      note={look.note}
                    />
                  );
                })}
              </div>
            </StepShell>
          )}

          {step === 1 && (
            <StepShell title="Which seed do you plant?" onBack={() => setStep(0)} onNext={() => setStep(2)}>
              <Says>Good! Now, which kind of rice seed do you use?</Says>
              <div className="mt-4 grid gap-2">
                {VARIETIES.map((v) => (
                  <Choice
                    key={v.id}
                    active={row.variety_type === v.id}
                    onClick={() => set("variety_type", v.id)}
                    emoji={v.emoji}
                    title={v.title}
                    note={v.note}
                  />
                ))}
              </div>
            </StepShell>
          )}

          {step === 2 && (
            <StepShell title="How much urea do you use now?" onBack={() => setStep(1)} onNext={() => setStep(3)}>
              <Says>
                Move the slider to show how much urea you put on one hectare each season.
              </Says>
              <div className="mt-4 rounded-2xl bg-[#f7f2e4] p-4 dark:bg-[#20231d]">
                <BigSlider
                  value={nRate}
                  min={Math.max(10, Math.round((rng?.min ?? 40) * 0.6))}
                  max={Math.round((rng?.max ?? 280) * 1.3)}
                  onChange={(v) => set(model.treatment_column, v)}
                  unit="kg per hectare"
                />
                {extrapolating && (
                  <p className="mt-2 rounded-xl bg-[#fff6e0] px-3 py-2 text-[12.5px] font-semibold text-[#8a6a1f] dark:bg-[#2a2415] dark:text-[#e0b341]">
                    That is outside anything I have seen before. I will answer, but I
                    will not be sure.
                  </p>
                )}
                <div className="mt-4">
                  <SackRow totalKg={nRate} removedKg={0} />
                </div>
              </div>
            </StepShell>
          )}

          {step === 3 && (
            <StepShell
              title="Tell me about your field"
              onBack={() => setStep(2)}
              onNext={() => setStep(4)}
              nextLabel="See my answer"
              skip={() => setStep(4)}
            >
              <Says>
                These three questions help me match you to the right kind of farm. You
                can skip them. Skipping does not always mean a smaller number — sometimes
                it makes the number bigger, because I group you with many other farms.
                That bigger number just fits your farm less well.
              </Says>
              <div className="mt-4 space-y-3">
                {SOIL_Qs.map((q) => (
                  <div key={q.key} className="rounded-2xl bg-[#f7f2e4] p-3 dark:bg-[#20231d]">
                    <p className="mb-2 text-[14px] font-bold text-ink">
                      <span className="mr-1.5" aria-hidden>{q.emoji}</span>
                      {q.title}
                    </p>
                    <div className="grid grid-cols-2 gap-2">
                      <Choice
                        active={row[q.key] === q.yes}
                        onClick={() => { set(q.key, q.yes); setSoilAnswered(true); }}
                        emoji="👍"
                        title={q.yesText}
                      />
                      <Choice
                        active={row[q.key] === q.no}
                        onClick={() => { set(q.key, q.no); setSoilAnswered(true); }}
                        emoji="👎"
                        title={q.noText}
                      />
                    </div>
                  </div>
                ))}
              </div>
            </StepShell>
          )}

          {step === 4 && cert && (
            <Answer
              model={model}
              cert={cert}
              nRate={nRate}
              extrapolating={extrapolating}
              soilAnswered={soilAnswered}
              onBack={() => setStep(3)}
              onRestart={() => setStep(0)}
              onExpert={onExpert}
            />
          )}
        </div>

        <p className="mt-5 text-center text-[11.5px] leading-relaxed text-ink-3">
          This is a school and research project, not real farm advice. Ask your farm
          officer before you change anything.
        </p>
      </main>
    </div>
  );
}

function Answer({
  model,
  cert,
  nRate,
  extrapolating,
  soilAnswered,
  onBack,
  onRestart,
  onExpert,
}: {
  model: WebModel;
  cert: Certificate;
  nRate: number;
  extrapolating: boolean;
  soilAnswered: boolean;
  onBack: () => void;
  onRestart: () => void;
  onExpert: () => void;
}) {
  const cut = cert.cmsr;
  const kg = nRate * cut;
  const sure = Math.round(100 * (1 - model.certification.alpha));
  const unsure = cert.abstain || extrapolating;
  const mood = moodFor(cert, extrapolating);

  const headline = cert.abstain
    ? "I do not know."
    : extrapolating
      ? "I am not sure."
      : cut >= 0.2
        ? "Good news!"
        : cut > 0
          ? "A small saving."
          : "Please do not cut.";

  const says = cert.abstain
    ? "I cannot answer for a field like yours. I would rather say nothing than guess wrong."
    : extrapolating
      ? "No farm I learned from used this much urea. My answer here is a guess, so please do not trust it."
      : cut > 0
        ? `You can take away ${Math.round(kg)} kg of urea. I am ${sure} out of 100 sure your rice will still grow well.`
        : "For a field like yours, less urea may cost you rice. Keep what you use now.";

  return (
    <div className="pop-in">
      <Says mood={mood}>{says}</Says>

      <div className="mt-4 rounded-2xl border-2 border-[#2e9e5b]/30 bg-[#f1f9f3] p-5 text-center dark:bg-[#17251d]">
        <p className="text-[15px] font-bold text-ink">{headline}</p>
        <div className="my-2 flex items-baseline justify-center gap-1">
          <span
            className={`tnum text-[56px] font-extrabold leading-none ${unsure ? "text-ink-3" : "text-[#2e9e5b]"}`}
          >
            {cert.abstain ? "?" : Math.round(100 * cut)}
          </span>
          {!cert.abstain && (
            <span className={`text-[22px] font-bold ${unsure ? "text-ink-3" : "text-[#2e9e5b]"}`}>
              %
            </span>
          )}
        </div>
        <p className="text-[13.5px] text-ink-2">
          {cert.abstain ? "no answer" : extrapolating ? "a guess, not an answer" : "less urea"}
        </p>
      </div>

      {!unsure && cut > 0 && (
        <div className="mt-4 rounded-2xl bg-[#f7f2e4] p-4 dark:bg-[#20231d]">
          <SackRow totalKg={nRate} removedKg={kg} />
        </div>
      )}

      <div className="mt-4 space-y-2.5 text-[13.5px] leading-relaxed text-ink-2">
        {unsure ? (
          <p className="rounded-xl bg-[#fff6e0] px-3 py-2 text-[#8a6a1f] dark:bg-[#2a2415] dark:text-[#e0b341]">
            <strong>Why I am unsure.</strong> I only learned from farms using between{" "}
            {Math.round(model.ranges[model.treatment_column]?.min ?? 0)} and{" "}
            {Math.round(model.ranges[model.treatment_column]?.max ?? 0)} kg. Yours is
            outside that, so I am guessing. Move the slider back inside and ask me again.
          </p>
        ) : (
          <p>
            <strong className="text-ink">What this means.</strong> Out of 100 answers like
            this one, about {sure} are right. It is a good answer, not a promise.
          </p>
        )}
        <p>
          <strong className="text-ink">It is about farms like yours</strong>, not only your
          one farm. Rain and pests can still surprise us, and no computer can see those
          coming.
        </p>
        {!soilAnswered && (
          <p>
            <strong className="text-ink">You skipped the field questions.</strong> This
            answer is for a wide group of farms rather than for yours. Going back and
            answering may raise the number or lower it — what it does is make the answer
            fit your farm.
          </p>
        )}
        {model.provenance.data_source === "synthetic" && (
          <p className="rounded-xl bg-[#fff6e0] px-3 py-2 text-[#8a6a1f] dark:bg-[#2a2415] dark:text-[#e0b341]">
            <strong>Practice mode.</strong> This helper learned from made-up practice
            fields, so use it to learn how it works — not to change a real farm.
          </p>
        )}
      </div>

      <div className="mt-5 flex flex-wrap items-center gap-3">
        <button
          onClick={onBack}
          className="rounded-xl border-2 border-[#e2d5b8] px-4 py-2.5 text-[14px] font-semibold text-ink-2 hover:text-ink dark:border-[#3a3328]"
        >
          ← Back
        </button>
        <button
          onClick={onRestart}
          className="rounded-xl bg-[#2e9e5b] px-5 py-2.5 text-[15px] font-bold text-white hover:brightness-110"
        >
          Try another field
        </button>
        <button
          onClick={onExpert}
          className="text-[13px] font-semibold text-ink-2 underline underline-offset-4 hover:text-ink"
        >
          Show the science
        </button>
      </div>
    </div>
  );
}
