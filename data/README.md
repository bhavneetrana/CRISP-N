# `data/` — provenance and how to obtain the real dataset

This folder documents every dataset CRISP-N uses. **No survey data is committed
here.** The CIMMYT rice NUE survey has its own licence and its own citation
requirements, so redistributing a copy inside this repository would be both a
licensing problem and a reproducibility one: you would never know which release
you had.

```
data/
├── README.md                 this file
├── DATASET_CARD.md           what the primary dataset contains, and its limits
├── schema/                   the canonical variables CRISP-N needs
├── samples/                  a small synthetic extract, for tests only
└── raw/                      <- put the real CSV here (git-ignored)
```

## Primary dataset — CIMMYT rice nitrogen-use-efficiency survey

The analysis is built around the farmer-survey dataset behind Coggins et al.
(2025), *Nature Sustainability*, which measured nitrogen use across tens of
thousands of smallholder rice fields in South Asia.

| | |
|---|---|
| Title | Farmer field survey dataset underpinning 'Data-driven strategies to improve nitrogen use efficiency of rice farming in South Asia' |
| Source | CIMMYT Research Data & Software Repository Network (Dataverse), CSISA collection |
| Dataset page | <https://data.cimmyt.org/dataset.xhtml?persistentId=hdl:11529/10549105> |
| Collection | <https://data.cimmyt.org/dataverse/csisadvn> |
| Handle | `hdl:11529/10549105` (version 3, deposited Dec 2024) |
| Scale | ~45,600 fields across releases; the published analysis used 31,483 monsoon-season fields |
| Seasons | 2016–2021 |
| Regions | 6 agro-regions across India, Bangladesh and Nepal |
| Licence | Check the Dataverse record before redistributing — terms differ by release |

### How to get it

1. Open the Dataverse landing page above and locate the NUE survey dataset.
2. Accept the licence terms and download the CSV.
3. Drop it in `data/raw/`. Any of these names is picked up automatically:
   `NUE_survey_dataset.csv`, `NUE_survey_dataset_v2.csv`,
   `NUE_survey_dataset_v3.csv`. Failing that, the first `*.csv` in the folder
   is used.
4. Run `python scripts/run_pipeline.py --data real`.

You do not need to rename columns. `src/crispn/data/schema.py` resolves them by
alias, handling differences in case, separators and abbreviation across
releases, and it prints what it matched. If a required variable genuinely is not
found, the loader raises with the list of what it did resolve — add the alias
and rerun rather than editing the CSV.

### Citation

Cite the dataset and the paper, not this repository:

> Coggins, S. et al. (2025). Current nitrogen management practices in rice
> production across South Asia. *Nature Sustainability*.
> <https://www.nature.com/articles/s41893-024-01496-3>

## Fallback — the first version's semi-synthetic benchmark

> The current evaluation uses the fully synthetic generator in `src/crispn/data/stress.py`, which needs no survey file.


With `data/raw/` empty, CRISP-N generates a calibrated benchmark instead
(`src/crispn/data/synthetic.py`). This is **not** a stand-in for real data, and
every output is stamped `source: synthetic`.

It exists for a reason the real data cannot serve. Field-level causal effects
are never observed, so no real dataset can tell you whether a confidence bound
actually covered the truth. The benchmark draws yields from a known Mitscherlich
nitrogen-response curve, which makes the true per-field effect available in
closed form at every dose — and therefore makes exact coverage,
false-certification and PEHE measurable. It also carries a
`hidden_confounding` knob for stress-testing the unconfoundedness assumption.

Its response curve is calibrated so that mean relative yield loss brackets the
published trial evidence:

| Granular N cut | Mean true yield loss | Literature reference point |
|---|---|---|
| 10% | ~1.3% | — |
| 25% | ~3.8% | meta-analysis: no detectable loss at ≥75% N retained |
| 50% | ~10% | PAU 2024 reported 13% in rice at 50% RDN + nano sprays |
| 100% | ~39% | meta-analysis: ~20% at full replacement (sprays included) |

## Secondary and optional sources

None of these are required; they are the extensions the pipeline is built to
accept.

| Dataset | Contents | Use here |
|---|---|---|
| Islam et al. (2026) meta-analysis, Data S1 | 318 paired nano-urea observations, 20 experiments | External check of the dose–response; source of the evidence tiers |
| CSISA LCAS / LDS rice surveys | Farmer practice surveys, multi-state India | Extra regions and years for transfer testing |
| ICRISAT District Level Database | Area, production, yield, NPK consumption, 571 districts from 1966 | District context and priors — too coarse for field-level effects |
| SoilGrids 2.0 (ISRIC) | pH, organic carbon, texture at 250 m | Soil covariates; already merged in the primary dataset |
| CHIRPS | Daily rainfall, 0.05° | Rainfall; already merged in the primary dataset |
| NASA POWER / ERA5 | Temperature, radiation, humidity | Optional heat and radiation covariates |

### Deliberately not used

Kaggle "crop recommendation" datasets. The common variants hold 2,200 rows with
exactly 100 per crop label and are documented as synthetically generated. They
are fine for teaching and useless for a causal claim about nitrogen, so the
pipeline does not read them. This matters because at least one recent paper in
this area evaluates nitrogen prescriptions on such a dataset.

## Nitrogen is the treatment, not a feature

One schema decision is load-bearing enough to state here.
`n_rate_kg_ha`, `n_at_planting_kg_ha` and `n_at_tillering_kg_ha` are listed in
`TREATMENT_DERIVED` and are excluded from every adjustment set. Conditioning on
any of them makes the dose contrast a deterministic function of the covariates,
collapses the propensity score onto {0, 1} and destroys the overlap the whole
method rests on. This was an actual bug during development: including the
nitrogen rate drove the estimated propensity to exactly 0 or 1 for every field.
