# Dataset card — rice nitrogen response for certified reduction

## What the pipeline needs

Two variables are required; everything else improves the result when present
and is modelled as missing when absent.

| Canonical name | Role | Required | Notes |
|---|---|---|---|
| `yield_t_ha` | outcome | yes | kg/ha is auto-converted when the median exceeds 100 |
| `n_rate_kg_ha` | **treatment** | yes | total applied nitrogen |
| `region` | stratum | yes | stratification and cross-region transfer |
| `variety_type` | stratum | no | hybrid / improved / local |
| `soil_ph`, `soil_oc`, `soil_sand`, `soil_clay`, `soil_cec`, `soil_n` | confounder | no | the main effect modifiers |
| `rainfall_mm`, `irrigation_count` | confounder | no | water supply |
| `n_splits`, `transplanting_doy` | confounder | no | management quality |
| `p_rate_kg_ha`, `k_rate_kg_ha`, `zn_applied` | confounder | no | co-applied nutrients |
| `field_size_ha` | confounder | no | selection variable, not a moderator |
| `n_at_planting_kg_ha`, `n_at_tillering_kg_ha` | treatment component | no | recorded, never used as covariates |

## Known limitations of the primary dataset

These are the dataset's properties, not bugs, and each one constrains what can
honestly be claimed.

**Observational, not randomised.** Farmers chose their own nitrogen rates.
Identification therefore rests on unconfoundedness given the recorded
covariates, which is an assumption and not a fact. `confounding_sweep.csv`
quantifies how fast the certificates degrade when it fails; the short answer is
that moderate unmeasured confounding breaks them, which is the main caveat on
every result.

**Mixed yield measurement.** Part of each regional sample is crop-cut measured
and the remainder farmer-reported. Reported yields carry extra noise, which
widens every bound and so reduces how many fields can be certified. The
synthetic generator reproduces this with a `crop_cut_fraction`.

**Nano urea is effectively absent.** The seasons covered are 2016–2021 and
commercial nano urea launched in 2021. Nothing in this data can estimate a
nano-urea effect, which is why `src/crispn/nano/` treats it strictly as a
bounded scenario drawn from trial meta-analysis.

**Positivity weakens at deep cuts.** Within a high-nitrogen stratum, few
farmers apply 50% less, so the control arm thins out — from roughly 11,000
fields at a 10% contrast to under 2,000 at 50%. The pipeline reports arm sizes
per dose and abstains when an arm is too small, rather than extrapolating.

**One crop, one region, monsoon season.** Nothing here transfers to wheat,
maize, dry-season rice or outside South Asia without recalibration.

## Ethical and practical notes

- Field coordinates are personal data about identifiable smallholdings. The
  pipeline uses GPS only through already-aggregated soil and rainfall joins,
  and no coordinate is written to any artifact or served by the API.
- A certificate is a statement about a **class** of fields at a stated
  confidence level. It is not a guarantee about an individual harvest, and
  `docs/v1/METHODOLOGY.md` explains why the individual version is out of reach at
  survey-scale noise.
- Urea is subsidised in India, so the monetary figures in `policy_value.csv`
  are a scenario with explicit price parameters, not a finding.
