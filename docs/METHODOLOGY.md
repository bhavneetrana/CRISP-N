# Methodology

## The question

A rice field applies `n` kg N/ha of granular urea. Withdraw a fraction `d` of
it. How much yield is lost, and can that answer be trusted enough to act on?

Formally, for dose `d`:

```
tau_d(x) = E[ Y(full N) - Y(reduced by d) | X = x ]
```

A **positive** `tau` is a cost. Certification therefore asks about the *upper*
bound on `tau`, never the point estimate — a point estimate that happens to be
small is not evidence that the loss is small.

## Step 1 — Build an auditable contrast

The survey records what each farmer did, not what they would have harvested
under a different rate. For each dose, fields are split into two nitrogen bands
*within* region × variety strata:

```
n_ref(stratum)  = 65th percentile of applied N in that stratum
treated  T = 1  if  n is in  n_ref        ± w·n_ref
control  T = 0  if  n is in  (1-d)·n_ref  ± w·n_ref
w               = min(0.10, 0.4·d)
```

Three choices here are not cosmetic.

**Stratify first.** Comparing a 180 kg/ha Eastern-IGP hybrid field against a
60 kg/ha Central-India local-variety field is a comparison of regions, not of
nitrogen.

**Both bands two-sided.** An open-ended treated arm ("every field above
`n_ref`") keeps more data but makes the *realised* nitrogen gap larger than the
nominal dose, so the estimator silently targets a deeper cut than the
certificate claims. With two-sided bands the realised gap tracks the nominal
one to within about 6%, and `certifier_diagnostics.csv` reports that error for
every dose so it can be checked rather than trusted.

**Width capped at `0.4·d`.** Otherwise the two bands overlap at small doses and
the contrast is contaminated by fields that belong to both arms.

Positivity is then enforced explicitly: the propensity score is estimated and
fields outside `[0.02, 0.98]` are trimmed. At a 50% cut this removes a large
share of rows, which is an honest signal that few farmers in high-nitrogen
strata apply that little.

## Step 2 — Cross-fitted nuisances and the DR score

Out-of-fold estimates of `mu_0`, `mu_1` and `e` are obtained by 5-fold
cross-fitting with gradient-boosted trees, then combined into the AIPW
pseudo-outcome:

```
psi = mu1 - mu0 + T(Y - mu1)/e - (1-T)(Y - mu0)/(1-e)
```

`E[psi | X] = tau(X)` if **either** the outcome models or the propensity model
is right, so one misspecified component does not bias the certificate.
Cross-fitting is not optional: in-sample nuisances leak the outcome into the
score and destroy both the orthogonality and the exchangeability that everything
downstream relies on.

## Step 3 — Why certification is per class, not per field

This is the central finding, and it is a negative one.

A field's *realised* loss contains weather, pests and measurement error that no
covariate predicts. `psi` inherits all of it and amplifies it through the
inverse-propensity term, giving a conditional standard deviation on the order of
1 t/ha. An honest conformal interval covering an individual pseudo-outcome at
these levels comes out **4 to 10 t/ha wide** against a tolerance of about
0.33 t/ha on a 6.5 t/ha crop.

Per-field certification is not a tuning problem. It is ruled out by the noise.

What *is* identified precisely is the conditional **mean** over a class of
similar fields: averaging `m` fields shrinks the standard error by `sqrt(m)`, so
a few hundred fields admits a bound an order of magnitude tighter. This also
matches delivery, since extension advice goes to field classes rather than to
individually calibrated farms.

CRISP-N computes both and reports the ratio. Making that gap explicit is more
useful than quietly picking the granularity that happens to work.

## Step 4 — Discover classes, then bound them on different data

1. On a **fit** split, train a CATE learner and distil it into a depth-3
   decision tree over agronomic covariates. The tree *is* the class definition,
   and its leaves are printed to `decision_rules.txt` as readable rules.
2. On a held-out **calibration** split, compute each leaf's DR mean and a
   one-sided upper confidence bound using Student's t on the DR scores.

Discovering classes and estimating their effects on different data is what
avoids the winner's curse. A leaf selected *because* it looked
nitrogen-unresponsive would otherwise appear safer than it is — the selection
and the estimate would come from the same noise.

Leaves below 120 calibration rows are refused outright rather than bounded on a
handful of observations, and the minimum leaf size scales with the available
data so a small survey yields fewer, larger classes instead of many unboundable
ones.

## Step 5 — The CMSR frontier

```
CMSR(x) = max { d in D : U_d(x) / yhat(x) <= tolerance }
D       = {0.10, 0.20, 0.25, 0.30, 0.40, 0.50}
```

**Simultaneous validity.** Doses × classes tests are run — 30 in the reference run.
Testing each at `alpha` would let the family-wise error reach `30·alpha`, so
each is evaluated at `alpha / n_tests`. By a union bound the complete
recommendation table holds simultaneously at `1 - alpha`. The certificate is a
statement about the whole table, not one cell of it. The cost is a wider bound,
and the benefit is that reading the table and picking the best row does not
invalidate it.

**Monotone enforcement.** A deeper cut cannot cost less yield, but independently
estimated bounds can violate that by chance. A running maximum across ascending
doses restores monotonicity, only ever *raising* a bound, and makes CMSR well
defined: the certified set becomes a prefix of the ladder, so "the largest safe
dose" is unambiguous.

**The denominator.** `yhat(x)` is a predicted yield at the field's current rate,
from a model that *does* include nitrogen as a feature — here the observational
yield level is exactly what is wanted. Its uncertainty is second order: relative
error on a yield prediction is far smaller than on an effect.

**Abstention.** An infinite bound — calibration too small for the level, or a
field outside the support the shift weights cover — returns `abstain`, never a
cautious zero. Conflating "we cannot tell" with "do not cut" would hide the
method's own uncertainty from whoever acts on it.

## Step 6 — Cross-region transfer

Split conformal assumes the calibration rows and the field being advised are
exchangeable, which is exactly what fails when a model calibrated in the
Eastern Indo-Gangetic Plain advises a field in the Bangladesh delta.

Under covariate shift, validity is restored by reweighting calibration scores by
the likelihood ratio `w(x) = p_target(x)/p_source(x)`, estimated with a
cross-fitted domain classifier. The weighted quantile places a point mass
`w(x_test)` at infinity, so a target field far outside the source support
produces an infinite bound and the method abstains — degrading into silence
rather than into a wrong answer.

`transfer_leave_one_region_out.csv` reports this with and without weighting for
every held-out region.

## Step 7 — Validation

Coverage can only be checked where truth is known, which is why the
semi-synthetic benchmark exists. Its yields come from a Mitscherlich response
with known parameters, so the true effect is available in closed form at every
dose.

| Metric | Question | Target |
|---|---|---|
| Group coverage | Is the true class-mean loss at or below the bound? | at least `1 - alpha` |
| Individual coverage | Does the conformal bound cover each field's own effect? | reported for contrast |
| Class false-certification | Among certified classes, how many truly exceed tolerance? | at most `alpha` |
| Field-level exceedance | Among certified *fields*, how many exceed tolerance? | necessarily worse; reported anyway |
| CMSR accuracy | How close is the frontier to the oracle frontier? | over-issue rate near zero |
| Policy value | Is a certified policy better than a blanket cut? | — |

The field-level number is published alongside the class-level one on purpose.
The method guarantees the average of a class, not every member of it, and a
reader deserves to see both.

## Assumptions, stated plainly

1. **Unconfoundedness** given the recorded covariates. This is the load-bearing
   assumption and it is not verifiable from the data. `confounding_sweep.csv`
   shows how quickly certificates degrade as it fails.
2. **Positivity**, enforced by trimming and reported per dose.
3. **Covariate shift only** for transfer — the covariate distribution may change
   but the conditional law of the effect given covariates may not. A new
   pest or a new variety breaks this.
4. **Nano urea is not estimated.** Every nano-urea number is a bounded scenario
   from published trials.
5. **Local approximation.** The contrast is defined at the stratum reference
   rate, so the certificate is aimed at fields at or above it. For a field well
   above the reference the transferred bound is conservative, since it sits
   further along the response plateau.
