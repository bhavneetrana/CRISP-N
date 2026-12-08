import { DEFAULT_PRICES, economics, type Prices } from "../lib/economics";
import { inr, pct } from "../lib/format";
import { Labelled, NumberInput, Stat } from "./ui";

/**
 * The gap between "safe" and "worth it".
 *
 * The tolerance is an equivalence margin from the agronomic literature - it
 * marks where a yield difference stops being statistically detectable. At
 * market prices that is far looser than where a cut stops paying, and this
 * panel shows by how much.
 */
export function EconomicsPanel({
  prices,
  onPrices,
  nRate,
  cmsr,
  predictedYield,
  tolerance,
}: {
  prices: Prices;
  onPrices: (p: Prices) => void;
  nRate: number;
  cmsr: number;
  predictedYield: number;
  tolerance: number;
}) {
  const e = economics(prices, nRate, cmsr, predictedYield, tolerance);

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-3">
        <Labelled label="Urea" unit="₹ / kg N">
          <NumberInput
            value={prices.ureaPerKgN}
            step={1}
            onChange={(v) => onPrices({ ...prices, ureaPerKgN: v ?? DEFAULT_PRICES.ureaPerKgN })}
          />
        </Labelled>
        <Labelled label="Paddy" unit="₹ / tonne">
          <NumberInput
            value={prices.paddyPerTonne}
            step={500}
            onChange={(v) =>
              onPrices({ ...prices, paddyPerTonne: v ?? DEFAULT_PRICES.paddyPerTonne })
            }
          />
        </Labelled>
      </div>

      <div className="grid grid-cols-2 gap-3">
        <Stat label="Urea saved" value={inr(e.ureaValue)} note={`${e.nSaved.toFixed(1)} kg N/ha`} />
        <Stat
          label="Yield at risk"
          value={inr(e.yieldAtRisk * prices.paddyPerTonne)}
          note={`up to ${e.yieldAtRisk.toFixed(2)} t/ha under the ${pct(tolerance, 0)} ceiling`}
          tone="bad"
        />
        <Stat
          label="Worst-case net"
          value={inr(e.worstCaseValue)}
          tone={e.privatelyWorthIt ? "good" : "bad"}
          note={e.privatelyWorthIt ? "pays for itself even at the ceiling" : "loses money at the ceiling"}
        />
        <Stat
          label="Break-even tolerance"
          value={pct(e.breakEvenTolerance, 2)}
          note={
            Number.isFinite(e.toleranceRatio)
              ? `${e.toleranceRatio.toFixed(1)}× tighter than the agronomic margin`
              : "—"
          }
        />
      </div>

      <p className="text-[12.5px] leading-relaxed text-ink-2">
        A cut can be perfectly safe in the meta-analysis sense and still lose the farmer
        money, because the agronomic tolerance marks where a yield difference stops being{" "}
        <em>detectable</em>, not where it stops <em>mattering</em>. The returns to lower
        nitrogen use fall largely to the subsidy bill and to avoided N₂O and leaching —
        public goods. That is an argument about who should fund the switch, not against
        making it.
      </p>
    </div>
  );
}
