# What is new here

A short, checkable account of the contribution — written so a reviewer can
locate each claim in the code and in the literature.

## The gap

Four bodies of work exist and none of them meet.

**Large survey studies of rice nitrogen** establish that overuse is widespread.
Coggins et al. (2025, *Nature Sustainability*) analysed 31,483 South Asian rice
fields and concluded the region could save around 18 kg N/ha without
compromising yield. Nayak et al. (2024, *Nature Communications*) used Random
Forest with SHAP on 15,876 field-year records. Sherpa et al. (2025) estimated a
9% nitrogen reduction on 8,705 Bihar wheat fields. All are **predictive**: they
fit a yield surface and read a recommendation off it, and none attaches a
guarantee to any individual field or class.

**Causal ML for nitrogen** has been shown to work but at tiny scale. Iatrou et
al. (2026, *Remote Sensing*) state the problem exactly — ML on observational
farm data "often fail[s] to recover causal N response due to confounding arising
from non-random fertilizer application" — and show double ML beating XGBoost at
identifying nitrogen-responsive plots. Their study area is one 89.2 ha farm in
Greece.

**Risk-aware prescriptions** exist but bound the wrong quantity. Khan et al.
(2026, *Frontiers in Plant Science*) propagate conformal yield intervals into
profit bounds and abstain under high uncertainty — but the intervals cover
*yield predictions*, not the *effect of changing nitrogen*, and the evaluation
uses a 10,000-row Kaggle dataset. Their own stated gap is that "the final
recommendation step still relies on point optimization."

**The nano-urea literature** is agronomic and offers no field-specific
guidance. Islam et al. (2026) pooled 318 paired observations from 20
experiments: partial substitution cost 3.7% yield on average, rising to roughly
20% at full replacement, with no detectable penalty in arms retaining at least
75% of conventional nitrogen. Punjab Agricultural University (2024) found 13%
yield loss in rice at 50% RDN plus nano sprays and concluded nano urea "did not
improve nitrogen use efficiency as claimed."

**Nobody has produced calibrated, simultaneously valid upper bounds on the yield
loss caused by a nitrogen reduction, on real South Asian rice survey data, with
explicit abstention and an agronomic tolerance tied to the substitution
literature.** That is what CRISP-N does.

## The five pieces

### 1. CMSR — a certified dose frontier, not a point recommendation
`src/crispn/certify/cmsr.py`

Existing work outputs a recommended rate. CMSR outputs the **largest cut whose
upper confidence bound stays within tolerance**, per field class, across a dose
ladder. Monotonicity is enforced by a running maximum across ascending doses,
which is conservative and makes "the largest safe dose" well defined rather
than an artefact of which rung happened to be estimated low.

### 2. Simultaneous validity over the whole table
`CertificationConfig.per_dose_alpha`, `fit_subgroups(n_tests=…)`

Six doses times four-to-six classes is 30 hypothesis tests in the reference run.
Testing each
at `alpha` lets the family-wise error reach `30·alpha`. Each is therefore
evaluated at `alpha / n_tests`, so by a union bound the complete recommendation
table holds simultaneously at `1 - alpha`. This matters practically: a user who
reads the table and picks the deepest certified row has not invalidated the
guarantee. No prior fertiliser-recommendation work corrects for selecting over
its own output.

### 3. The individual-versus-class impossibility result
`evaluation/coverage.py::individual_coverage`

This is the finding most likely to survive. Per-field conformal bounds on the
nitrogen-reduction effect come out **13–20× wider** than class-level bounds on
the same data — 4 to 10 t/ha against a 0.33 t/ha tolerance. Per-farm certified
nitrogen advice is therefore not reachable from survey-scale data at agronomic
tolerances, and the paper can say so with a measured ratio instead of a hunch.
It also tells future work where to spend effort: reduce outcome noise, not model
capacity.

### 4. Certificates that survive a region change — or refuse to
`src/crispn/conformal/weighted.py`

Cross-region generalisation is a known weak point: a 2025 out-of-distribution
benchmark over 1,200+ US counties reports prior yield models failing across
regions, some with negative R². CRISP-N applies covariate-shift weighting
(Tibshirani et al., 2019) with a cross-fitted domain classifier to the **class
bound itself** — not merely to a side quantity — using a Hájek-weighted mean
and an effective sample size in place of the row count.

The measured result justifies the machinery. Naive transfer issues certificates
on 86–96% of fields in two of six held-out regions while getting **25% and 42%
of classes wrong**, and it fails silently: those certificates are
indistinguishable from the sound ones.

The weighting alone would not have caught it. With a region indicator among the
covariates the domain classifier reaches AUC 1.00, every calibration weight pins
to the same clip bound, and reweighting degenerates into exactly the unweighted
calculation — the failure disguises itself as success. CRISP-N therefore gates on
overlap: AUC and the share of clipped weights decide whether the likelihood
ratio is defined at all, and when it is not, the certifier abstains on every
field rather than extrapolating. Drop the region indicator so overlap can exist
and transfer becomes real but expensive — 28% of fields certified at a 4.1% mean
cut with zero false certification, against 81.7% at 16.1% in-sample.

The contribution is therefore not "weighted conformal applied to agronomy" but a
transfer path that **knows when it is not identified**.

### 5. An honest nano-urea layer
`src/crispn/nano/substitution.py`

Every nano-urea recommendation bundles two claims: cut the granular urea, and
spray nano urea to compensate. The trial evidence places the risk almost
entirely in the first. CRISP-N certifies the granular cut from data and treats
the nano contribution as a **bounded sensitivity parameter** drawn from the
meta-analysis, widening pessimistically toward the full-replacement penalty as
retention falls. Certified cuts beyond 25% are labelled `experimental` no matter
how good the statistics, because no trial base exists below 75% retention.

The surveys predate the product, so the module states plainly that it never
estimates a nano-urea effect. Given how much promotional material claims
otherwise, a tool that refuses to produce that number is making a point.

## Honest results, including the inconvenient ones

A finding that cuts against the obvious framing, reported because it is true:

**Under unconfoundedness, the predictive baseline is not biased.** On the
benchmark with `hidden_confounding = 0`, a yield surface fit on all fields with
nitrogen as a feature recovers the true 25%-cut effect to within 0.3%. The
appealing headline "causal beats predictive" does not hold when the recorded
covariates really do close the backdoor. What the causal machinery buys is not
a better point estimate but a *valid bound*, and the certification layer is the
contribution rather than the estimator.

**With unmeasured confounding both fail, and the matched design can fail
worse.** At `hidden_confounding = 0.6` the predictive surface overstates the
loss by about 98% and the DR estimator by more. Band-matching conditions on the
nitrogen decision, which concentrates selection on latent skill. This is a real
limitation of survey-based nitrogen recommendation generally, not of this
implementation, and `confounding_sweep.csv` quantifies it.

**Small samples abstain, loudly.** At 9,000 fields nothing is certified: the
bounds are honestly too wide. At 31,483 fields roughly three quarters of fields
receive a certificate at a 10% cut. The method's willingness to return nothing
is a feature, and it means the sample-size requirement is measurable rather
than assumed.

## How this differs from the earlier draft gap

The earlier framing was *"cross-region reliability of risk-aware nitrogen
recommendations under incomplete soil data."*

| | Earlier draft | CRISP-N |
|---|---|---|
| Question | does a predictive recommender stay accurate in new regions? | what does a cut cost this field class, and can we bound it? |
| Core method | prediction, missing-data handling, domain shift | causal effect estimation, DR bounds, conformal, union bound |
| Novelty | moderate — OOD and missing-data work already exists | the causal + simultaneous-certification + rice-survey + nano combination is unpublished |
| Nano link | indirect | direct: certifies substitution-equivalent cuts |
| Output | an accuracy number | a certificate, or a refusal |

Nothing is wasted. Cross-region reliability becomes an *evaluation axis*
(leave-one-region-out plus weighted conformal), and incomplete soil data is
handled by explicit missing indicators in `DesignSpec` rather than imputed away.

## Claims deliberately not made

- No claim that nano urea raises yield. The data cannot support it.
- No claim of per-field guarantees. Section 3 is the measurement of why not.
- No claim that unconfoundedness holds in the real survey. It is an assumption,
  stress-tested and reported.
- No monetary headline. Urea is subsidised; prices in `policy_value.csv` are
  parameters, not findings.
