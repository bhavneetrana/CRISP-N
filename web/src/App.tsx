import { useEffect, useMemo, useState } from "react";
import { BatchPanel } from "./components/Batch";
import { CertificatePanel } from "./components/Certificate";
import { EconomicsPanel } from "./components/Economics";
import { EvidencePanel } from "./components/Evidence";
import { FieldForm } from "./components/FieldForm";
import { Header } from "./components/Header";
import { SensitivityChart } from "./components/Sensitivity";
import { Card, Tabs } from "./components/ui";
import { pct } from "./lib/format";
import type { Preset } from "./lib/presets";
import SimpleApp from "./SimpleApp";
import { certify, warningsFor } from "./lib/certifier";
import { DEFAULT_PRICES, type Prices } from "./lib/economics";
import type { FieldInput, WebModel } from "./lib/types";

type Tab = "certify" | "batch" | "evidence";
type View = "simple" | "expert";

const TABS: { id: Tab; label: string }[] = [
  { id: "certify", label: "Certify a field" },
  { id: "batch", label: "Batch CSV" },
  { id: "evidence", label: "Evidence" },
];

export default function App() {
  const [model, setModel] = useState<WebModel | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  // The guided view is the default: most people who open this link are not
  // agronomists, and the detailed panels are a poor first impression. The
  // expert view keeps every number for anyone who wants it.
  const [view, setView] = useState<View>("simple");
  const [tab, setTab] = useState<Tab>("certify");
  const [row, setRow] = useState<FieldInput>({});
  const [tolerance, setTolerance] = useState(0.05);
  const [prices, setPrices] = useState<Prices>(DEFAULT_PRICES);
  const [theme, setTheme] = useState<"light" | "dark">(() =>
    typeof window !== "undefined" &&
    window.matchMedia?.("(prefers-color-scheme: dark)").matches
      ? "dark"
      : "light",
  );

  useEffect(() => {
    document.documentElement.classList.toggle("dark", theme === "dark");
  }, [theme]);

  useEffect(() => {
    fetch(`${import.meta.env.BASE_URL}web_model.json`)
      .then((r) => {
        if (!r.ok) throw new Error(`HTTP ${r.status}`);
        return r.json() as Promise<WebModel>;
      })
      .then((m) => {
        setModel(m);
        setTolerance(m.certification.tolerance);
        setRow({
          region: m.provenance.regions[0],
          variety_type: "improved",
          [m.treatment_column]: Math.round(m.ranges[m.treatment_column]?.median ?? 140),
        });
      })
      .catch((e) => setLoadError(String(e)));
  }, []);

  const nRate = model ? Number(row[model.treatment_column]) || 0 : 0;
  const cert = useMemo(
    () => (model && nRate > 0 ? certify(model, row, tolerance) : null),
    [model, row, tolerance, nRate],
  );
  const warnings = useMemo(
    () => (model ? warningsFor(model, row) : []),
    [model, row],
  );

  if (loadError) {
    return (
      <div className="mx-auto max-w-lg p-8">
        <Card title="Could not load the model">
          <p className="text-[13px] text-ink-2">
            {loadError}. The page needs <code className="font-mono">web_model.json</code>{" "}
            served alongside it.
          </p>
        </Card>
      </div>
    );
  }

  if (model && view === "simple") {
    return <SimpleApp model={model} onExpert={() => setView("expert")} />;
  }

  return (
    <div className="min-h-full">
      <Header model={model} theme={theme} onTheme={setTheme} />

      <main className="mx-auto max-w-6xl px-5 py-6">
        <div className="flex flex-wrap items-center gap-3">
          <Tabs tabs={TABS} active={tab} onChange={setTab} />
          <button
            onClick={() => setView("simple")}
            className="rounded-full border border-line bg-sunken px-3.5 py-1.5 text-[12.5px] font-semibold text-ink-2 hover:text-ink"
          >
            ← Simple view
          </button>
        </div>

        {!model && <p className="mt-8 text-[13px] text-ink-2">Loading the certifier…</p>}

        {model && tab === "certify" && (
          <div className="mt-5 grid grid-cols-1 gap-5 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.1fr)]">
            <div className="space-y-5">
              <Card
                title="Field"
                hint="Leave a box empty and it is treated as not measured, not as average — the model carries an explicit missing indicator for every variable. Note that more detail does not reliably mean a deeper certificate: on the benchmark, filling in the soil fields makes the certified cut shallower about 43% of the time and deeper only 4%, because an unmeasured field falls into a broader, less responsive class. A detailed certificate is better matched to your field, not necessarily more generous."
              >
                <FieldForm
                  model={model}
                  row={row}
                  onChange={setRow}
                  onPreset={(p: Preset) => setRow(p.row)}
                />
              </Card>

              <Card
                title="Agronomic tolerance"
                hint="The yield loss you are willing to accept. Moving this changes only the threshold the bounds are compared against — the bounds themselves are fixed by the trained model, and the confidence level cannot be changed here at all."
              >
                <div className="flex items-center gap-4">
                  <input
                    type="range"
                    min={0.005}
                    max={0.10}
                    step={0.005}
                    value={tolerance}
                    onChange={(e) => setTolerance(Number(e.target.value))}
                    className="h-1.5 w-full cursor-pointer appearance-none rounded-full bg-line accent-[var(--color-accent)]"
                  />
                  <span className="tnum w-14 shrink-0 text-right text-[15px] font-bold">
                    {pct(tolerance, 1)}
                  </span>
                </div>
                <div className="mt-2 flex gap-2 text-[11.5px]">
                  {[0.005, 0.02, 0.05].map((t) => (
                    <button
                      key={t}
                      onClick={() => setTolerance(t)}
                      className="rounded-full border border-line bg-sunken px-2.5 py-1 text-ink-2 hover:text-ink"
                    >
                      {t === 0.05 ? "5% (default)" : t === 0.005 ? "0.5% (break-even)" : "2%"}
                    </button>
                  ))}
                </div>
              </Card>

              {cert && (
                <Card
                  title="Sensitivity to the nitrogen rate"
                  hint="The certified fraction and the certified amount disagree, and the disagreement matters: a field applying more nitrogen usually earns a shallower percentage cut while still releasing more kilograms."
                >
                  <SensitivityChart
                    model={model}
                    row={row}
                    tolerance={tolerance}
                    currentN={nRate}
                  />
                </Card>
              )}
            </div>

            <div className="space-y-5">
              {cert ? (
                <>
                  <Card title="Certificate" className="!pb-6">
                    <CertificatePanel
                      model={model}
                      cert={cert}
                      nRate={nRate}
                      warnings={warnings}
                    />
                  </Card>
                  <Card title="Is it worth it?">
                    <EconomicsPanel
                      prices={prices}
                      onPrices={setPrices}
                      nRate={nRate}
                      cmsr={cert.cmsr}
                      predictedYield={cert.yieldBase}
                      tolerance={tolerance}
                    />
                  </Card>
                </>
              ) : (
                <Card title="Certificate">
                  <p className="text-[13px] text-ink-2">
                    Enter a nitrogen rate to see a certificate.
                  </p>
                </Card>
              )}
            </div>
          </div>
        )}

        {model && tab === "batch" && (
          <div className="mt-5">
            <Card
              title="Certify many fields at once"
              hint={`Each row is certified at the current tolerance of ${pct(tolerance, 1)}. Change it on the Certify tab.`}
            >
              <BatchPanel model={model} tolerance={tolerance} />
            </Card>
          </div>
        )}

        {model && tab === "evidence" && (
          <div className="mt-5">
            <EvidencePanel model={model} />
          </div>
        )}
      </main>

      <footer className="mx-auto max-w-6xl px-5 pb-10 text-[12px] leading-relaxed text-ink-3">
        Research prototype, not an agronomic advisory service. A certificate is a
        statement about a class of fields at a stated confidence level, not a guarantee
        about any single harvest. Source, methodology and full results:{" "}
        <a
          className="text-ink-2 underline underline-offset-2 hover:text-accent"
          href="https://github.com/bhavneetrana/CRISP-N"
        >
          github.com/bhavneetrana/CRISP-N
        </a>
      </footer>
    </div>
  );
}
