# Results

All figures below come from one run on the semi-synthetic benchmark
(31,483 fields, 6 regions, seed 20261207, `hidden_confounding = 0`), reproducible
with:

```bash
python scripts/run_pipeline.py --learner dragonnet
```

The benchmark is used for the headline numbers because it is the only setting
where the true per-field effect is known, and therefore the only setting where
coverage and false certification are *measurable* rather than assumed. Run with
`--data real` to apply the same pipeline to the CIMMYT survey; the structure of
every table is identical, minus the ground-truth columns.

Tolerance 5%, confidence 90%, simultaneous across **30 tests** (6 doses × the
4-6 classes discovered at each).

---

## 1. The certified frontier

| Certified cut | Fields | Share |
|---|---|---|
| none | 5,748 | 18.3% |
| 10% | 3,879 | 12.3% |
| 20% | 16,452 | 52.3% |
| 25% | 4,889 | 15.5% |
| 30% | 515 | 1.6% |
| 40% / 50% | 0 | 0% |

**81.7% of fields receive a certificate**, with a mean certified cut of 16.1%,
releasing **23.5 kg N/ha** on average from a mean application of 140 kg N/ha.

For reference, Coggins et al. (2025) estimated that South Asian rice could save
around 18 kg N/ha without compromising yield, using predictive Random Forests
and no confidence statement. CRISP-N certifies a comparable 23.5 kg N/ha, but
as a bound that holds simultaneously across the whole recommendation table at
90%. The agreement on magnitude is itself reassuring; the difference is that
this number comes with a stated error rate and an explicit list of the fields it
does *not* apply to.

Nothing is certified at 40% or 50%. That is the method declining to extrapolate:
the 50% contrast retains only 1,768 control fields after 4,323 are trimmed for
poor overlap, and the resulting bound (1.22 t/ha, 18.9% of yield) is nowhere
near tolerance.

## 2. Per-dose bounds

| Dose | Point estimate (t/ha) | Class bound (t/ha) | Bound as % of yield | Certified |
|---|---|---|---|---|
| 10% | 0.037 | 0.232 | 3.7% | 81.7% |
| 20% | 0.169 | 0.295 | 4.7% | 69.4% |
| 25% | 0.187 | 0.407 | 6.5% | 17.2% |
| 30% | 0.267 | 0.445 | 7.1% | 1.6% |
| 40% | 0.394 | 0.629 | 9.9% | 0% |
| 50% | 0.620 | 1.217 | 18.9% | 0% |

The gap between column 2 and column 3 is the price of a guarantee. At a 20% cut
the point estimate says 2.6% of yield and the bound says 4.7% — a point
recommendation would look comfortably safe where the certificate is close to its
limit.

## 3. Coverage and false certification

| Metric | Result | Target |
|---|---|---|
| Class coverage, all doses | **100%** (4/4 classes at every dose) | ≥ 90% |
| Individual coverage, all doses | 100% | ≥ 98.3% per dose |
| Class-level false certification | **8.3%** | ≤ 10% |
| Field-level exceedance | 11.2% | necessarily higher |
| Mean true loss among certified fields | 2.78% | ≤ 5% |
| 95th percentile true loss among certified | 6.03% | — |

False certification lands at 8.3% against a 10% budget — inside the guarantee,
and not by a comfortable margin, which is the honest reading. The field-level
figure of 11.2% is higher by construction: the method guarantees a class mean,
and a class mean conceals spread. A farmer in a certified class still faces
roughly a one-in-nine chance of exceeding 5%, and that is the number to quote
to a farmer rather than the class figure.

Coverage itself is 100% at every dose, comfortably above nominal, for three
compounding reasons: the union bound over 30 tests, the Student-t bound on DR
scores, and the fact that a bound calibrated to cover a *pseudo-outcome* is
conservative for the smoother conditional mean underneath it.

### How conservative, exactly

| | |
|---|---|
| Mean certified cut | 16.1% |
| Mean oracle-allowed cut | 30.2% |
| Exactly matches the oracle | 14.2% of fields |
| **Over-issued** (certified deeper than truth allows) | **9.1%** |
| Under-issued (safe headroom declined) | 76.7% |

The over-issue rate of 9.1% sits just inside the 10% error budget, which is the
guarantee behaving as designed. The mirror image is that CRISP-N declines real
headroom on three quarters of fields, leaving about 14 percentage points of safe
reduction on the table. Tightening that gap — without touching the over-issue
rate — is the most useful direction for follow-up work.

## 4. The individual-versus-class result

| Dose | Individual bound (t/ha) | Class bound (t/ha) | Ratio |
|---|---|---|---|
| 10% | 4.24 | 0.232 | **18.2×** |
| 20% | 4.61 | 0.295 | 15.6× |
| 25% | 4.87 | 0.407 | 12.0× |
| 30% | 5.36 | 0.445 | 12.0× |
| 40% | 6.46 | 0.629 | 10.3× |
| 50% | 10.60 | 1.217 | 8.7× |

Against a tolerance of roughly 0.33 t/ha, an honest per-field bound is 4.2 to
10.6 t/ha wide — between 13 and 32 times the tolerance. **Per-farm certified
nitrogen advice is not reachable from survey-scale data at agronomic
tolerances.** The limit is outcome noise, not model capacity, so more flexible
learners will not close it; lower-variance outcome measurement would.

This is the result most likely to generalise beyond rice and nitrogen, and it
is a useful warning for any project promising field-specific guaranteed
prescriptions from observational farm surveys.

## 5. Policy comparison

| Policy | Fields cut | Mean cut | N saved (kg/ha) | Yield lost | Fields losing >5% |
|---|---|---|---|---|---|
| Status quo | 0% | — | 0 | 0% | 0% |
| Blanket 25% | 100% | 25% | 35.0 | 3.71% | **26.6%** |
| Certified CMSR | 81.7% | 16.1% | 23.5 | 2.34% | **8.9%** |
| Certified, evidence-backed only | 80.1% | 15.6% | 22.7 | 2.27% | 8.6% |

This is the operational case for certification. Against a blanket 25% cut — the
implicit policy behind "replace half your urea" messaging — the certified policy
keeps **67% of the nitrogen savings** while cutting the share of fields that
suffer more than 5% yield loss from 26.6% to 8.9%, a **three-fold reduction in
the number of farmers harmed**.

## 6. Cross-region transfer

Leave-one-region-out, training on five regions and certifying the sixth. Three
regimes, and the contrast between them is the point.

**Regime A — naive transfer, region indicator present.** The certifier issues
certificates freely and they are often wrong.

| Held-out region | Fields certified | Class false certification | Coverage |
|---|---|---|---|
| Bangladesh-Delta | 97.9% | 0% | 1.00 |
| Central-India | 55.6% | 0% | 1.00 |
| **Eastern-IGP** | 96.1% | **41.7%** | 0.78 |
| Nepal-Terai | 75.4% | 0% | 1.00 |
| Southern-India | 99.5% | 0% | 1.00 |
| **Western-IGP** | 86.3% | **25.0%** | 0.71 |

Four regions transfer cleanly. Two fail badly, and they fail *silently* — the
certificates look identical to the good ones. A 41.7% false-certification rate
behind a 90% confidence label is exactly the failure mode that makes
cross-region deployment dangerous.

**Regime B — shift weighting with an overlap gate, region indicator present.**
The domain classifier reaches AUC 1.00 with 100% of calibration weights pinned
to the clip bound: source and target do not overlap at all, because the region
indicator identifies the target by construction. The likelihood ratio is
undefined, so the overlap gate fires and the certifier **abstains on 100% of
fields**.

This is the correct answer. Without the gate, perfect separation makes every
weight equal and reweighting silently degenerates into the unweighted
calculation — the failure disguises itself as success. Detecting that and
refusing is worth more than any certificate it would otherwise have issued.

**Regime C — region indicator dropped, so overlap can exist.** Removing the
region one-hot leaves the classifier at AUC 0.87 with 24% of weights clipped;
the gate passes and transfer becomes meaningful.

| | Fields certified | Mean cut | Abstained | Class FCR | Coverage |
|---|---|---|---|---|---|
| Unweighted | 28.2% | 4.1% | 0% | **0%** | 1.00 |
| Shift-weighted | 0.2% | 0.03% | **79.9%** | 0% | 1.00 |

Transfer *is* possible — but at roughly a quarter of the in-sample certification
rate and a mean cut of 4.1% against 16.1% in-sample. Shift weighting is more
conservative still: the effective sample size inside most leaves falls below the
bounding threshold, so four fields in five abstain.

**What this means practically.** Certificates do not travel for free. The usable
recipe is to drop region identifiers, accept a much lower certification rate,
and treat weighted calibration as the strict setting. The right deployment is to
collect a calibration sample in the new region rather than to extrapolate into
it — and the method now tells you that instead of guessing.

## 7. Sensitivity to unmeasured confounding

Sweeping the `hidden_confounding` knob, which lets latent farmer skill drive
both yield and the nitrogen decision.

| Confounding | Fields certified | Mean cut | Class FCR | Coverage |
|---|---|---|---|---|
| 0.0 | 81.7% | 16.1% | 8.3% | 100% |
| 0.3 | 66.4% | 6.7% | 0% | 100% |
| 0.6 | 60.9% | 6.2% | 0% | 100% |

Certification degrades gracefully rather than breaking: as confounding rises the
method certifies fewer fields and much shallower cuts, and false certification
*falls* to zero.

The reason is specific and should not be over-generalised. The confounding here
is **positive** — better-endowed farmers apply more nitrogen — so it inflates
the apparent cost of a cut, which pushes bounds up and certificates down. The
certificate errs safe. Negative confounding would push the other way and would
be far more dangerous, which is why this is reported as a directional result
rather than a reassurance.

## 8. Who pays, and the tolerance problem

A finding that emerged from the policy table and is worth stating separately.

At INR 28/kg N and INR 23,000/t paddy, a 20% cut releases 28 kg N/ha worth about
INR 784/ha, while the yield at risk under a 5% tolerance on a 6.5 t/ha crop is
worth roughly INR 7,500/ha. The break-even tolerance is **0.52%** — about
**9.5× tighter** than the agronomic equivalence margin.

So every policy in the table above has a negative private net value. The 5%
figure is an equivalence margin borrowed from the meta-analysis: it marks where
a yield difference stops being statistically *detectable*, not where it stops
*mattering to a farmer*. Two consequences:

1. Describing partial nano-urea substitution as "equivalent" within ±5% is
   statistically fair and economically misleading at the farm level.
2. The returns to lower nitrogen use accrue mainly to the subsidy bill and to
   avoided N₂O and leaching — public goods — which is an argument for who should
   fund the switch, not against making it.

`break_even_tolerance()` in `evaluation/policy.py` recomputes this for any price
pair. A profit-driven deployment should set `--tolerance 0.005` and expect far
fewer certificates.

## 9. Withholding information can buy a bigger cut

A perverse incentive, found while auditing the interface copy, which until then
claimed the opposite.

| | Mean certified cut |
|---|---|
| All measurements supplied | 15.9% |
| Soil and season blanked out | **18.3%** |

Across 3,000 fields, filling in the measurements made the certified cut
**shallower 42.6%** of the time and **deeper only 3.7%**.

The mechanism is straightforward once seen. A field with no soil test falls into
a class defined partly by "soil unknown", and those classes pool many fields of
mixed responsiveness, so their mean effect — and therefore their bound — is
lower than that of a class identified as genuinely nitrogen-responsive. Less
information produces a more generous answer.

This is a real design problem, not a presentational one: a farmer who declines
to report their soil test is rewarded with a larger permitted reduction. The
certificate is still valid for the class it was issued to; it is simply the
wrong class for that field.

**What it does not break.** Coverage and false-certification guarantees are
unaffected — each class bound still holds for its own class. What fails is the
intuition that a more detailed answer is a more generous one.

**The fix we did not ship.** Certifying a field with missing values at the
*minimum* over several plausible imputations would remove the incentive, since
withholding could then never help. That is a heuristic rather than a bound, and
adding an unverified heuristic to a system whose argument is rigour seemed worse
than documenting the gap. `tests/test_certify.py` pins the current direction so
it cannot change unnoticed.

## 10. Learner comparison

Scored on the 25% contrast against known ground truth.

| Learner | ATE bias | PEHE | Spearman | RATE | Kind |
|---|---|---|---|---|---|
| `predictive_yield_surface` | **−0.004** | 0.112 | **0.688** | **0.065** | predictive |
| `s_learner` | −0.032 | **0.110** | 0.672 | 0.063 | predictive |
| `xgb_difference` | −0.035 | 0.111 | 0.666 | 0.063 | predictive |
| `causal_forest` | −0.041 | 0.116 | 0.572 | 0.055 | causal |
| `dragonnet` | −0.020 | 0.163 | 0.432 | 0.042 | causal |
| `x_learner` | −0.038 | 0.229 | 0.339 | 0.033 | causal |
| `t_learner` | −0.026 | 0.345 | 0.244 | 0.023 | causal |
| `dr_lgbm` | −0.039 | 0.493 | 0.197 | 0.021 | causal |

Two honest observations.

**The predictive baseline wins.** With `hidden_confounding = 0` the recorded
covariates genuinely close the backdoor, so a flexible yield surface recovers
the true effect to within 0.4%. "Causal beats predictive" is not a result this
benchmark supports, and the contribution is therefore the *certification layer*,
not the estimator. Reporting this is more useful than quietly choosing a
benchmark where the baseline loses.

**The DR-learner has the worst PEHE despite being doubly robust.** Its second
stage regresses a very high-variance pseudo-outcome, so it is well calibrated on
the average and poor on heterogeneity. This is why it is not the default, and
why bounds come from DR scores directly rather than from the DR-learner's fit.

The learner choice does not affect *validity* — the bounds come from DR scores
on a held-out split either way. It affects only how well the field classes are
discovered. `causal_forest` scores best among causal learners and is available
via `--learner causal_forest` at roughly 20× the fit time.

## 11. Contrast design diagnostics

| Dose | Treated | Control | Trimmed | Classes | Realised vs nominal gap |
|---|---|---|---|---|---|
| 10% | 4,335 | 4,405 | 0 | 4 | +0.5% |
| 20% | 8,724 | 6,982 | 1 | 4 | −3.8% |
| 25% | 10,737 | 7,330 | 2 | 6 | −5.7% |
| 30% | 10,737 | 5,870 | 49 | 6 | −5.6% |
| 40% | 10,737 | 3,412 | 1,076 | 4 | −3.8% |
| 50% | 10,062 | 1,768 | 4,323 | 6 | −2.6% |

The last column is the check that matters: the nitrogen gap actually realised in
the data is within 6% of the dose the certificate claims. With an open-ended
treated arm this error ran to tens of percent, and the estimator silently
targeted a deeper cut than was being certified.

The trimming column shows positivity degrading exactly where expected — 4,323
fields dropped at a 50% cut, because few farmers in a high-nitrogen stratum
apply half as much.

## 12. Sample size

| Fields | Certified |
|---|---|
| 9,000 | **0%** |
| 31,483 | 81.7% |

At 9,000 fields nothing is certified: nuisance models are weaker, pseudo-outcome
variance is higher, calibration leaves hold ~300 rows, and the resulting bounds
(0.61–1.55 t/ha) sit above tolerance. The method returns nothing rather than
lowering its standard.

This makes the data requirement measurable instead of assumed, which is directly
useful to anyone designing a survey: certification at a 5% tolerance needs tens
of thousands of fields, and the binding constraint is calibration-leaf size.

## 13. Reproducing each number

| Table above | File |
|---|---|
| 1 | `cmsr_frontier.csv` |
| 2 | `cmsr_by_dose.csv` |
| 3 | `group_coverage.csv`, `report.json → false_certification`, `report.json → cmsr_accuracy` |
| 4 | `individual_coverage.csv` |
| 5 | `policy_value.csv` |
| 6 | `transfer_leave_one_region_out.csv` (regimes A and B); regime C reproduced by dropping `region` from the categorical list |
| 7 | `confounding_sweep.csv` |
| 8 | `evaluation/policy.py::break_even_tolerance` |
| 9 | `learner_comparison.csv` |
| 10 | `certifier_diagnostics.csv` |
| 11 | two runs with `--n-fields` |

Field classes as readable rules: `decision_rules.txt`.
