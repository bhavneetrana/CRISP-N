# CRISP-N

**Certified Maximum Safe Reduction of granular urea in rice.**

Existing work tells a rice farmer *what nitrogen rate to apply*. CRISP-N answers
a different question, with a guarantee attached:

> How much granular urea can this class of fields give up before the yield loss
> might exceed 5% — and how confident can we be in that number?

The output is a **certificate** (or an explicit refusal), not a point
recommendation:

```
Eastern-IGP · hybrid · 185 kg N/ha · organic C 0.62% · pH 7.1

  CMSR  25%          up to 46 kg N/ha can be withdrawn
  bound 0.287 t/ha   = 4.3% of predicted yield  (tolerance 5%)
  level 90%          simultaneous across 6 doses x 6 field classes
  tier  evidence-backed   retains >=75% of conventional N

  10% ███········  bound 1.4% of yield  ✓
  20% █████······  bound 3.1% of yield  ✓
  25% ███████····  bound 4.3% of yield  ✓
  30% ██████████·  bound 5.8% of yield  ·
  40% ███████████  bound 9.1% of yield  ·
  50% ███████████  bound 18.4% of yield ·
```

---

## Why this question

Three findings in the recent literature point at a hole between them.

- **Nitrogen is widely overused.** Coggins et al. (2025, *Nature
  Sustainability*) analysed 31,483 South Asian rice fields and found the region
  could save roughly 18 kg N/ha without compromising yield.
- **Those estimates carry no guarantee.** They come from predictive yield
  models. Khan et al. (2026) added conformal intervals, but around *yield
  predictions* rather than around the *effect of changing nitrogen*, and on a
  synthetic Kaggle dataset.
- **Nano urea does not rescue a cut that was too deep.** Islam et al. (2026)
  pooled 318 paired observations: partial substitution cost 3.7% yield on
  average, around 20% at full replacement, with no detectable penalty only when
  at least 75% of conventional nitrogen was retained. Punjab Agricultural
  University (2024) measured 13% loss in rice at 50% RDN plus nano sprays.

So the risk in "replace half your urea with nano urea" sits almost entirely in
the *granular cut*. Certifying where that cut is safe is the decision tool the
nano-urea debate is missing. `docs/INNOVATION.md` sets out the gap and the five
specific contributions.

## What makes it work

**The certificate is per field class, not per field — and that is a result, not
a compromise.** A field's realised yield loss carries weather and measurement
noise no covariate predicts, so an honest individual-level interval comes out
**13–20× wider** than a class-level one: 4–10 t/ha against a 0.33 t/ha
tolerance. CRISP-N computes both and publishes the ratio. Per-farm certified
nitrogen advice is not reachable from survey-scale data, and this quantifies why.

**The whole recommendation table is simultaneously valid.** Six doses × roughly
six classes is about 37 hypothesis tests. Each is evaluated at `alpha/37`, so by
a union bound the table holds at 90% as a whole — a user who reads it and picks
the deepest certified row has not invalidated the guarantee.

**Abstention is a real answer.** Too little calibration data, or a field outside
the support, returns `abstain` — never a cautious zero. At 9,000 fields CRISP-N
certifies nothing at all, because the bounds are honestly too wide.

**Nitrogen is the treatment, not a feature.** `n_rate_kg_ha` and its split
components are excluded from every adjustment set. Including them makes the dose
contrast a deterministic function of the covariates and collapses the propensity
score onto {0, 1}. This was a live bug during development; it is now a test.

## Try it without installing anything

A live version runs the real certifier entirely in your browser — the exported
LightGBM yield model and the doubly-robust class bounds, not a mock-up:

**https://claude.ai/artifact/JYXGn9RkMJUEb8HNLrW3UK**

`scripts/export_web_model.py` produces the exported model and
`scripts/verify_web_model.py` checks it reproduces the Python certifier field
for field — 600 fields, zero CMSR mismatches, yield denominator agreeing to
1.5e-9 t/ha. The page's own JavaScript was then re-checked against Python on 250
further fields with missing measurements, also with zero mismatches.

## Quick start

```bash
git clone https://github.com/bhavneetrana/CRISP-N.git
cd CRISP-N
pip install -r requirements-dev.txt

# Runs immediately on the built-in calibrated benchmark - no data download needed
python scripts/run_pipeline.py --quick

# Full run: learner contest, certification, coverage validation,
# leave-one-region-out transfer, confounding stress test
python scripts/run_pipeline.py

# Fit a servable model, then open the web UI on :8000
python scripts/train.py --out artifacts/crispn_model.joblib
uvicorn api.main:app --reload
```

With Docker:

```bash
docker build -t crispn . && docker run -p 8000:8000 crispn
```

### Using the real survey data

No survey data is committed — the CIMMYT dataset has its own licence. Download
it, drop the CSV into `data/raw/`, and run with `--data real`. Columns do not
need renaming: `src/crispn/data/schema.py` resolves them by alias across
releases and prints what it matched. Full instructions and the citation are in
[`data/README.md`](data/README.md).

```bash
python scripts/run_pipeline.py --data real
```

## How it works

```
survey / benchmark
      │
      ├─ dose contrast        two-sided N bands inside region x variety strata,
      │                       band width capped at 0.4·d so bands cannot overlap
      ├─ cross-fit nuisances  5-fold mu0, mu1, e  ->  AIPW pseudo-outcome
      ├─ CATE learner         DragonNet (default) | causal forest | DR | X/T/S
      │                       + the predictive yield surface as the baseline
      ├─ class discovery      depth-3 tree distilled from the CATE, on the FIT split
      ├─ class bounds         one-sided DR upper bound, on the CALIBRATION split,
      │                       at alpha/(doses x classes)
      ├─ monotone + prefix    running max across doses  ->  CMSR frontier
      └─ nano layer           bounded sensitivity from trial meta-analysis
```

Discovering classes and bounding them on *different* splits is what avoids the
winner's curse: a leaf chosen because it looked unresponsive would otherwise
look safer than it is. Full derivation and every assumption:
[`docs/METHODOLOGY.md`](docs/METHODOLOGY.md).

## Models

| Learner | Role |
|---|---|
| `dragonnet` | **default.** Shared representation with a propensity head and targeted regularisation (Shi et al. 2019). Best targeting score in the contest, and trains in seconds on CPU. |
| `causal_forest` | EconML `CausalForestDML`, honest splitting, asymptotic intervals for comparison |
| `dr_lgbm` | DR-learner; doubly robust but high variance in the second stage |
| `x_learner` / `t_learner` / `s_learner` | meta-learner reference points |
| `xgb_difference` | yield model differenced across the band indicator |
| `predictive_yield_surface` | **the baseline that matters** — `f(x, n)` fit on all fields and differenced across nitrogen, which is what the survey literature effectively does |

`artifacts/learner_comparison.csv` scores all of them against known ground truth
on PEHE, ATE bias, Spearman rank quality and a RATE targeting score.

## Headline results

One run, 31,483 fields, 6 regions, tolerance 5%, confidence 90% simultaneous
across 37 tests. Full tables and interpretation in
[`docs/RESULTS.md`](docs/RESULTS.md).

| | |
|---|---|
| Fields given a certificate | **81.7%** (mean certified cut 16.1%) |
| Nitrogen released | **23.5 kg N/ha** from a mean 140 kg N/ha applied |
| Class-level coverage | **100%** against a 90% target — conservative, as theory predicts |
| Class-level false certification | **8.3%** against a 10% budget |
| Over-issued vs the oracle frontier | **9.1%** — just inside the error budget |
| Individual vs class bound width | **8.7–18.2×** — why certification is per class |
| Certified vs blanket 25% cut | keeps **67%** of the nitrogen savings while cutting the share of fields losing >5% yield from **26.6% to 8.9%** |
| Naive cross-region transfer | fails silently in 2 of 6 regions, at **25%** and **42%** false certification |
| Transfer with the overlap gate | detects non-identifiability and **abstains** rather than guessing |

For comparison, Coggins et al. (2025) estimated ~18 kg N/ha of headroom with no
confidence statement. CRISP-N certifies a comparable 23.5 kg N/ha *with* a
simultaneous 90% guarantee and an explicit list of the fields it refuses to
advise.

### A finding about the tolerance itself

At INR 28/kg N and INR 23,000/t paddy, a 20% cut releases about INR 784/ha of
urea while the yield at risk under a 5% tolerance is worth roughly INR
7,500/ha. The break-even tolerance is **0.52%** — about **9.5× tighter** than
the agronomic equivalence margin. So describing partial nano-urea substitution
as "equivalent within ±5%" is statistically fair and economically misleading at
the farm level, and the gains from cutting nitrogen fall mainly to the subsidy
bill and to avoided N₂O rather than to the farmer. See `break_even_tolerance()`.

## Results you can check

A completed run is committed under [`results/`](results/) so the tables and
figures are readable without waiting for a rerun. Your own runs land in
`artifacts/` as CSV plus one `report.json`.

| File | What it answers |
|---|---|
| `cmsr_frontier.csv` | how many fields got certified at each depth |
| `group_coverage.csv` | did the class bounds cover the truth at the nominal level |
| `individual_coverage.csv` | the 13–20× individual-vs-class width ratio |
| `learner_comparison.csv` | which estimator recovers the effect best |
| `policy_value.csv` | certified policy vs a blanket cut vs status quo |
| `transfer_leave_one_region_out.csv` | transfer, with and without shift weighting |
| `confounding_sweep.csv` | how fast certificates degrade when unconfoundedness fails |
| `decision_rules.txt` | the field classes as readable decision-tree rules |

## An inconvenient finding, reported anyway

Under unconfoundedness, the predictive baseline is **not** biased — on the
benchmark it recovers the true 25%-cut effect to within 0.4%, and it outscores
every causal learner on PEHE and targeting. The appealing
headline "causal beats predictive" does not survive contact with the data when
the recorded covariates genuinely close the backdoor. What the causal machinery
buys is not a better point estimate but a *valid bound*.

With unmeasured confounding both approaches fail, and band-matching can fail
worse, because conditioning on the nitrogen decision concentrates selection on
latent farmer skill. That is a limitation of survey-based nitrogen
recommendation in general, and `confounding_sweep.csv` measures it rather than
hiding it.

## Repository layout

```
src/crispn/
  config.py              every scientific constant, in one auditable place
  data/      schema, tolerant loader, calibrated benchmark, contrast design
  causal/    nuisances, meta-learners, DragonNet, the predictive baseline
  conformal/ one-sided split conformal + covariate-shift weighting
  certify/   subgroup bounds and the CMSR frontier      <- the contribution
  nano/      bounded nano-urea substitution scenario
  evaluation/coverage, PEHE/RATE, policy comparison
api/         FastAPI service + dependency-free web UI
scripts/     run_pipeline.py, train.py, make_figures.py, export/verify_web_model.py
data/        provenance, dataset card, schema (no survey data committed)
docs/        METHODOLOGY, INNOVATION, RESULTS, PAPER_OUTLINE, DEPLOYMENT
tests/       76 tests incl. the sign convention and the overlap regression
```

## Limitations

Stated plainly, because a certificate is only as good as its assumptions.

1. **Unconfoundedness** given recorded covariates is load-bearing and not
   verifiable from the data. Stress-tested, not assumed away.
2. **Observational.** Farmers chose their own rates; this is not a trial.
3. **Nano urea is never estimated.** The surveys predate the product.
4. **Positivity thins at deep cuts** — the 50% control arm is small, and the
   method abstains rather than extrapolating.
5. **Class guarantees, not field guarantees.** Individual fields inside a
   certified class can still exceed tolerance; `field_fcr` reports how often.
6. **One crop, one region, monsoon season.** Nothing transfers to wheat, maize
   or dry-season rice without recalibration.
7. **Monetary figures are scenarios.** Urea is subsidised; prices are
   parameters.

CRISP-N is a research prototype and not an agronomic advisory service.

## Citation

```bibtex
@software{crispn2026,
  title  = {CRISP-N: Conformal and Doubly-Robust Certification of
            Nitrogen Reduction in Rice},
  author = {Mikee},
  year   = {2026},
  url    = {https://github.com/bhavneetrana/CRISP-N}
}
```

Cite the underlying data separately — see [`data/README.md`](data/README.md).

## Licence

MIT for the code. The CIMMYT survey is licensed by its publisher.
