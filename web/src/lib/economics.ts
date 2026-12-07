/**
 * Who actually gains from a certified cut.
 *
 * The 5% tolerance is an *equivalence margin* borrowed from the nano-urea
 * meta-analysis: it marks where a yield difference stops being statistically
 * detectable. It is not a profit threshold, and at market prices the two are
 * far apart. This module makes that gap visible instead of leaving it implicit.
 */

export interface Prices {
  /** INR per kg of nitrogen (urea is subsidised, so this is low) */
  ureaPerKgN: number;
  /** INR per tonne of paddy */
  paddyPerTonne: number;
}

export const DEFAULT_PRICES: Prices = { ureaPerKgN: 28, paddyPerTonne: 23000 };

export interface Economics {
  nSaved: number;
  ureaValue: number;
  yieldAtRisk: number;
  worstCaseValue: number;
  breakEvenTolerance: number;
  toleranceRatio: number;
  privatelyWorthIt: boolean;
}

export function economics(
  prices: Prices,
  nRate: number,
  cmsr: number,
  predictedYield: number,
  tolerance: number,
): Economics {
  const nSaved = nRate * cmsr;
  const ureaValue = nSaved * prices.ureaPerKgN;
  // The certificate caps the loss at `tolerance`; that ceiling is the exposure.
  const yieldAtRisk = cmsr > 0 ? tolerance * predictedYield : 0;
  const worstCaseValue = ureaValue - yieldAtRisk * prices.paddyPerTonne;
  const breakEven =
    predictedYield > 0 ? ureaValue / (prices.paddyPerTonne * predictedYield) : 0;
  return {
    nSaved,
    ureaValue,
    yieldAtRisk,
    worstCaseValue,
    breakEvenTolerance: breakEven,
    toleranceRatio: breakEven > 0 ? tolerance / breakEven : Infinity,
    privatelyWorthIt: worstCaseValue > 0,
  };
}
