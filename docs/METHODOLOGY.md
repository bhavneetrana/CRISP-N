# Method

CRISP-N (revised, December 2026) certifies how far a class of rice fields can cut its granular urea
while losing at most 5% of its yield on average, with at most a 10% chance that *any* certificate
in the table is false. It refuses when the data cannot support a certificate.

The paper is in [`paper/`](../paper/). Results are in [`RESULTS.md`](RESULTS.md). The earlier design
(v1) is archived in [`v1/`](v1/README.md).

## The claim

Every field in a class lowers its **own** nitrogen rate `N` to `(1 - d)N`. The class tolerates the
cut `d` if

```
E[ Y(N) - Y((1-d)N) | class ]  <=  0.05 * E[ Y(N) | class ]
```

Doses are `d` in {10, 20, 25, 30, 40, 50}%. A certificate is *false* if it is issued and the claim
does not hold.

## Steps

1. **Split** the survey at random: 40% discovery, 60% calibration.
2. **Classes.** On discovery, fit a yield surface, predict each field's relative loss at a 25% cut and
   fit a depth-3 regression tree to it. The leaves are the classes (readable rules on soil, region,
   variety). The calibration part played no role in choosing them, so it can test them fairly.
3. **Score.** On calibration, with 5-fold cross-fitting, compute for every field and dose

   `eta_d = (1 - eps) Y - mu(X, (1-d)N) - r_d(X, N) { Y - mu(X, N) }`

   `mu` is a gradient-boosted yield surface. `r_d` is the density ratio of the reduced rate to the
   observed rate, from a classifier that separates observed `(X, N)` pairs from shifted ones. The
   score is doubly robust: its class mean is correct if either `mu` or `r_d` is.
4. **Bound.** `U = mean(eta) + t * s / sqrt(n)` at level `alpha / |classes|`.
5. **Ordered test.** Test doses from small to large. Stop at the first dose that fails. The certified
   cut is the last dose that passed. Because testing stops at the first failure, adding doses costs
   no power (Marcus, Peritz and Gabriel, 1976). A union bound over classes gives the family-wise
   error.
6. **Overlap gate.** Refuse a cell when the effective sample size of the class or of its density-ratio
   weights is below 150. It uses no yields.
7. **Hidden-bias guard (optional).** Hide each of the three strongest recorded drivers of the
   nitrogen rate in turn, refit a plug-in yield surface and record how far each class's estimated loss
   moves. Add `k` times the largest move to the bound. `k = 2` assumes an unrecorded factor is at most
   twice as strong as the strongest recorded one.

The gate and the guard only add to the bound or end the ladder earlier, so they can only shorten a
certified cut.

## What the guarantee needs

* **A1** no unrecorded factor affects both nitrogen and yield once the covariates are known;
* **A2** the reduced rates `(1-d)N` are rates that similar fields already use;
* **A3** one field's nitrogen does not change another field's yield.

The bound is **asymptotic**, not distribution-free, and it is **not conformal**. A1 cannot be tested
from a survey. The guard benchmarks it and cannot confirm it.

## What a certificate says

It is a statement about a **class average**. Inside a certified class some fields still lose more than
5%. A certificate does not transfer to a region without a local calibration sample.

## Code

| What | Where |
|---|---|
| Certifier | `src/crispn/certify/shift_certifier.py` |
| Synthetic surveys with known truth | `src/crispn/data/stress.py` |
| Replicated evaluation | `scripts/run_replicates.py` |
| Tables from the stored records | `scripts/summarize_replicates.py` |
| Real CIMMYT survey (recommendations only) | `scripts/certify_real_survey.py` |
| Tests | `tests/test_shift_certifier.py` |
