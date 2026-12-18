# CRISP-N

**Certified maximum safe reduction of granular urea in rice.**

Most work tells a farmer *what nitrogen rate to apply*. CRISP-N answers a
different question, with an error budget attached:

> How much granular urea can a class of fields give up before the average yield
> loss exceeds 5%?

The output is a **certificate** for each class of fields, or an explicit refusal.

- Paper: [`paper/CRISP-N_Paper.pdf`](paper/CRISP-N_Paper.pdf) (source in `paper/`)
- Method in one page: [`docs/METHODOLOGY.md`](docs/METHODOLOGY.md)
- All numbers: [`docs/RESULTS.md`](docs/RESULTS.md)

## How it works

1. Split a survey into a discovery part (40%) and a calibration part (60%).
2. Discovery: a depth-3 tree groups fields by predicted relative yield loss.
3. Calibration: for each class and each cut (10% to 50%), a doubly robust score
   gives a one-sided bound on the loss. Cuts are tested in increasing order and
   testing stops at the first failure.
4. Overlap gate: a cell is refused when too few fields support it (effective
   sample size below 150). It uses no yields.
5. Optional guard: the bound is widened by k times the shift seen when a recorded
   driver of the nitrogen rate is hidden. We recommend k = 2.

## Results

100 new simulated surveys of 31,483 fields each, error budget 10%, seeds not used
in any design choice.

<!-- results:start -->
**Main study: 100 new surveys of 31,483 fields** (error budget 10%)

| Policy | Surveys with a false certificate | N released (kg/ha) | Mean yield loss (%) | Fields losing >5% (%) |
| --- | --- | --- | --- | --- |
| Blanket 25% cut | 76 of 100 | 35.2 | 2.9 | 17.1 |
| Yield surface, per field | 100 of 100 | 50.2 | 3.8 | 24.7 |
| Conformal, per field | 0 of 100 | 0.0 | 0.0 | 0.0 |
| Point estimate, our classes | 56 of 100 | 49.9 | 4.0 | 29.0 |
| Uncorrected bound, our classes | 6 of 100 | 42.8 | 3.3 | 19.0 |
| Union bound, our classes | 0 of 100 | 38.7 | 2.9 | 11.7 |
| CRISP-N without overlap gate | 2 of 100 | 42.8 | 3.2 | 15.9 |
| **CRISP-N** | 0 of 100 | 40.6 | 3.1 | 14.9 |
| CRISP-N with guard, k = 2 | 0 of 100 | 20.7 | 1.4 | 1.0 |
| Oracle, our classes | 0 of 100 | 51.0 | 4.1 | 30.4 |

**Stress tests** (surveys with a false certificate; N in kg/ha)

| Scenario | Surveys | Point | CRISP-N | Guard k = 2 | N CRISP-N | N guard |
| --- | --- | --- | --- | --- | --- | --- |
| Quadratic plateau | 30 | 15 | 0 | - | 39.2 | - |
| Linear plateau | 30 | 16 | 0 | - | 34.8 | - |
| Heavy-tailed noise | 30 | 17 | 0 | - | 40.8 | - |
| Hidden skill +0.3 | 30 | 0 | 0 | - | 29.0 | - |
| Hidden skill +0.6 | 30 | 0 | 0 | - | 20.4 | - |
| Hidden skill -0.3 | 30 | 30 | 28 | 0 | 51.1 | 29.2 |
| Hidden skill -0.6 | 30 | 30 | 30 | 13 | 57.4 | 39.2 |

**Hidden-bias guard** (surveys with a false certificate / N released)

| Guard k | No hidden bias | Hidden skill -0.3 | Hidden skill -0.6 |
| --- | --- | --- | --- |
| 0 (none) | 0 of 100 / 40.6 | 28 of 30 / 51.1 | 30 of 30 / 57.4 |
| 1 | 0 of 100 / 28.1 | 8 of 30 / 40.6 | 26 of 30 / 49.5 |
| 1.5 | 0 of 100 / 23.8 | 1 of 30 / 34.8 | 21 of 30 / 43.5 |
| 2 | 0 of 100 / 20.7 | 0 of 30 / 29.2 | 13 of 30 / 39.2 |

**Survey size**

| Fields | Surveys | CRISP-N: false / N released | Without gate: false / N | Oracle N |
| --- | --- | --- | --- | --- |
| 4,000 | 20 | 0 / 14.9 | 0 / 28.2 | 49.1 |
| 8,000 | 20 | 0 / 28.2 | 0 / 35.0 | 49.2 |
| 16,000 | 20 | 0 / 35.1 | 0 / 38.8 | 49.7 |

**Transfer to an unseen region**

| Strategy | Transfers | With a false certificate | Fields certified (%) | N released (kg/ha) |
| --- | --- | --- | --- | --- |
| Source certificates as they are | 30 | 16 | 100.0 | 41.4 |
| Reweighting and refusal (AUC gate 0.95) | 30 | 8 | 73.1 | 24.1 |
| Local sample of 2,000 fields | 30 | 1 | 100.0 | 35.6 |
<!-- results:end -->

What the tests show, and what they do not:

- The ordered test with the gate made no false certificate in 100 surveys.
- A hidden driver that makes the nitrogen rate *lower* where fields respond more
  breaks the guarantee. The guard helps for moderate bias, not for strong bias.
- Certificates do not transfer to a new region without a local sample.
- The benchmark is fully synthetic. No error rate can be measured on real data;
  on the real survey the output is a recommendation.

## Quick start

```bash
git clone https://github.com/bhavneetrana/crisp-n.git
cd crisp-n
pip install -e ".[dev]"

pytest -m "not slow"                                        # tests
python scripts/run_replicates.py main --reps 5              # small evaluation
python scripts/summarize_replicates.py                      # tables
python scripts/certify_real_survey.py path/to/survey.csv    # real survey
```

The real survey (CIMMYT, `NUE_survey_dataset.csv`) is licensed by its publisher.
Accept its licence yourself and put the file in `data/raw/`. That folder is
git-ignored, and no survey data is stored in this repository.

Rebuild the paper: `python paper/build.py`, then compile `paper/CRISP-N_Paper.tex`.

## Repository map

| Path | Content |
|---|---|
| `src/crispn/certify/` | the certifier (`shift_certifier.py`) and the earlier certifier |
| `src/crispn/data/` | survey loader and the synthetic benchmark (`stress.py`) |
| `scripts/` | replicate runs, summary tables, real-survey certification |
| `results/replicates/` | one JSON record per simulated survey |
| `paper/` | paper template, builder and figures |
| `docs/` | method and results; `docs/v1/` holds the superseded first version |
| `tests/` | unit tests |
| `api/`, `web/` | demo service and page (they run the first version, see below) |

## The web demo

The demo in `api/` and `web/` runs the **first** certifier. That design is
superseded: its test level was not ordered, it had no overlap gate and no guard,
and its earlier coverage figure was wrong. It is kept as a demonstration only.
Its evidence page says so.

CRISP-N is a research prototype, not an agronomic advisory service.

## Citation

```bibtex
@software{crispn2026,
  title  = {CRISP-N: Certified Maximum Safe Reduction of Granular Urea in Rice},
  author = {Rana, Bhavneet and Kumar, Abhinav},
  year   = {2026},
  url    = {https://github.com/bhavneetrana/crisp-n}
}
```

## Licence

MIT for the code. The CIMMYT survey is licensed by its publisher.
