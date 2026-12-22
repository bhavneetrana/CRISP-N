> **Superseded.** This folder holds the first version's reference run. Its numbers
> are not the current results. The current results are in `results/replicates/`
> and `docs/RESULTS.md`.

# Reference run

A complete pipeline run, committed so the numbers in `docs/RESULTS.md` and the
README can be checked without waiting for a rerun.

```bash
python scripts/run_pipeline.py --learner dragonnet
python scripts/make_figures.py --artifacts results --out results/figures
```

| | |
|---|---|
| Data | semi-synthetic benchmark, 31,483 fields, 6 regions, seed 20261207 |
| Learner | DragonNet |
| Tolerance / confidence | 5% / 90%, simultaneous across 30 tests |
| Runtime | 808 s on 2 CPU cores |

The benchmark is used because it is the only setting where the true per-field
effect is known, and therefore the only setting where coverage and false
certification are measurable rather than assumed. Run with `--data real` to
apply the identical pipeline to the CIMMYT survey — every table has the same
shape, minus the ground-truth columns.

## Headlines

- **81.7%** of fields certified, mean cut **16.1%**, releasing **23.5 kg N/ha**
- Class coverage **100%** against a 90% target; class false certification
  **8.3%** against a 10% budget; **9.1%** over-issued versus the oracle frontier
- Individual bounds are **8.7–18.2×** wider than class bounds — the reason
  certification is per class
- Against a blanket 25% cut, certification keeps **67%** of the nitrogen saving
  while cutting the share of fields losing >5% yield from **26.6% to 8.9%**
- Naive cross-region transfer fails **silently** in 2 of 6 regions (42% and 25%
  class false certification); with the overlap gate the certifier abstains
  instead

## Files

| File | Contents |
|---|---|
| `report.json` | every number the run produced, in one place |
| `cmsr_frontier.csv` | distribution of the certified frontier |
| `cmsr_by_dose.csv` | point estimate, class bound and individual bound per dose |
| `group_coverage.csv` | coverage of the class bound against known truth |
| `individual_coverage.csv` | the individual-vs-class width ratio |
| `learner_comparison.csv` | PEHE, bias, Spearman and RATE for every learner |
| `policy_value.csv` | certified vs blanket vs status quo |
| `transfer_leave_one_region_out.csv` | transfer, unweighted and shift-weighted |
| `confounding_sweep.csv` | degradation as unconfoundedness fails |
| `certifier_diagnostics.csv` | arm sizes, trimming, realised vs nominal gap |
| `decision_rules.txt` | the field classes as readable decision-tree rules |
| `nano_advice_sample.csv` | nano-urea substitution advice for 500 fields |

## Figures

| Figure | Shows |
|---|---|
| `figures/fig_frontier.png` | where the certified frontier lands |
| `figures/fig_bounds.png` | a guarantee costs more than a point estimate |
| `figures/fig_width_ratio.png` | why certification is per field class |
| `figures/fig_policy.png` | nitrogen saved against farmers harmed |
| `figures/fig_learners.png` | estimator quality, causal versus predictive |
| `figures/fig_confounding.png` | how fast the guarantee degrades |
| `figures/fig_transfer.png` | cross-region transfer, weighted and not |

## A note on the two transfer files

`transfer_leave_one_region_out.csv` is from the original pipeline run, whose
covariate-shift gate was shown the `region` one-hots. That made the domain
classifier separate held-out from calibration fields perfectly (AUC 1.000) and
the gate refuse all six regions, so its `weighted=True` rows record a refusal
rather than a measurement.

`transfer_gate_comparison.csv` is the corrected run. The gate is fitted on the
agronomic covariates only, and the file carries both behaviours side by side so
the difference is auditable. Table V of the paper reads from this file. The
unweighted (`gate off`) columns agree across the two files; only the gated ones
changed.

Interpretation, caveats and the inconvenient findings are in
[`../docs/RESULTS.md`](../docs/RESULTS.md).
