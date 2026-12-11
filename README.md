# CRISP-N

**Certified maximum safe reduction of granular urea in rice.**

Existing work tells a farmer *what nitrogen rate to apply*. CRISP-N answers a
different question, with a guarantee attached:

> How much granular urea can this class of fields give up before the yield loss
> might exceed 5% — and how confident can we be in that number?

The output is a **certificate**, or an explicit refusal to answer.

**→ [Try it in your browser](https://claude.ai/artifact/JYXGn9RkMJUEb8HNLrW3UK)** — the
real certifier, running client-side. No install, no data download.

It opens in a **guided view**: a five-step walk through one field, in plain English,
with a farmer called Kisan who walks the track and whose face carries the four
outcomes — a deep cut, a small cut, no cut, and *I am not sure*. Every detailed
panel is one click away under **Show the science**.

---

**Run it yourself, no setup:** [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/bhavneetrana/CRISP-N/blob/main/notebooks/CRISP_N_Colab.ipynb)
`notebooks/CRISP_N_Colab_Short.ipynb` (three cells, ~4 min) clones this repo, fits the models from scratch and
prints every accuracy number in the report. About 6–12 minutes on a free CPU runtime.

**Accuracy vs the literature:**
[docs/CRISP-N_Accuracy_Comparison.pdf](docs/CRISP-N_Accuracy_Comparison.pdf) — what the
source papers actually report, and why a single accuracy table would mislead.

**Full write-up:** [docs/CRISP-N_Project_Report.pdf](docs/CRISP-N_Project_Report.pdf) —
prior research, contributions, concepts, technologies, results and limitations in one
document, regenerated from the committed results by `scripts/build_report.py`.

## Results

One run, 31,483 fields, tolerance 5%, 90% confidence simultaneous across 30 tests.
Full tables in **[docs/RESULTS.md](docs/RESULTS.md)**.

| | |
|---|---|
| Fields certified | **81.7%**, mean cut 16.1%, releasing **23.5 kg N/ha** |
| Class coverage | **100%** against a 90% target |
| False certification | **8.3%** class level, against a 10% budget |
| Individual vs class bound width | **8.7–18.2×** |
| vs a blanket 25% cut | keeps **67%** of the saving, cuts farmers harmed from **26.6% → 8.9%** |

For comparison, Coggins et al. (2025, *Nature Sustainability*) estimated ~18 kg N/ha
of headroom with no confidence statement.

## What is new

Five things, set out with citations in **[docs/INNOVATION.md](docs/INNOVATION.md)**:

1. **A certified dose frontier**, not a recommended rate.
2. **Simultaneous validity** across the whole dose × class table, so reading it and
   picking the deepest certified row does not invalidate the guarantee.
3. **A measured impossibility result** — per-field certification is ruled out by
   outcome noise, not by model capacity. The 8.7–18.2× ratio quantifies it.
4. **Transfer that knows when it is not identified** — naive cross-region transfer
   fails *silently* at 25–42% false certification; an overlap gate detects it and abstains.
5. **Nano urea as a bounded scenario, never an estimate** — the surveys predate the product.

One finding reported against expectation: under unconfoundedness the predictive
baseline is **not** biased, so the contribution is the *valid bound*, not a better
point estimate.

## Quick start

```bash
git clone https://github.com/bhavneetrana/CRISP-N.git
cd CRISP-N
pip install -e ".[dev]"

python scripts/run_pipeline.py --quick     # ~30s, generates its own benchmark data
python scripts/run_pipeline.py             # full run, ~13 min
```

Serve the API and web UI locally:

```bash
python scripts/train.py --out artifacts/crispn_model.joblib
uvicorn api.main:app --reload               # http://localhost:8000
```

Or with Docker: `docker build -t crispn . && docker run -p 8000:8000 crispn`

**On the real CIMMYT survey:** drop the CSV into `data/raw/` and add `--data real`.
Columns resolve by alias — no renaming. See **[data/README.md](data/README.md)**.

Once the CSV is in place, the empirical validation that an observational survey
*can* support — certification rate, learned classes, agronomic plausibility and
covariate-shift gate behaviour, but **not** coverage or false certification,
which need counterfactuals — is produced by:

```bash
python scripts/evaluate_real_survey.py            # writes results/real/
python scripts/build_table8_latex.py --strict     # LaTeX tables from that run
```

The first refuses to run on generated data unless `--allow-synthetic` is passed,
and stamps the source on every row when it does.

> At small sample sizes nothing is certified. That is correct behaviour, not a bug:
> the bounds are honestly too wide, so the method abstains. Certificates start
> appearing around 30k fields.

## Repository map

| Path | What it holds |
|---|---|
| `src/crispn/` | the library — data, causal learners, conformal, **certify/** (the contribution), nano, evaluation |
| `scripts/` | `run_pipeline.py`, `train.py`, `make_figures.py`, `export_web_model.py`, `verify_web_model.py` |
| `api/` | FastAPI service |
| `web/` | React + TypeScript + Tailwind front end (Vite) |
| `data/` | dataset provenance, card and schema — **no survey data committed** |
| `results/` | a committed reference run: CSVs, `report.json`, decision rules, 7 figures |
| `docs/` | method, novelty, results, paper outline, deployment, and a 15-page project report PDF |
| `tests/` | 76 tests, 89% coverage |

## How it works

```
survey / benchmark
   ├─ dose contrast        two-sided N bands inside region × variety strata
   ├─ cross-fit nuisances  5-fold μ₀, μ₁, e  →  AIPW pseudo-outcome
   ├─ CATE learner         DragonNet (default) | causal forest | DR | X/T/S
   ├─ class discovery      depth-3 tree distilled from the CATE, on the FIT split
   ├─ class bounds         one-sided DR bound on the CALIBRATION split, at α/(doses × classes)
   ├─ monotone + prefix    running max across doses  →  CMSR frontier
   └─ nano layer           bounded sensitivity from trial meta-analysis
```

Derivation and every assumption: **[docs/METHODOLOGY.md](docs/METHODOLOGY.md)**.

## Front end

```bash
cd web
npm install
npm run build        # → web/dist, deployable as static files
npm run dev          # local dev server
```

React 19 + TypeScript + Tailwind v4 on Vite. Two views share one certifier: a guided
cartoon walkthrough for a general reader, and the full panel view for analysis. The
certifier runs **in the browser** —
`scripts/export_web_model.py` ships the real LightGBM yield model and the real
doubly-robust class bounds, and `scripts/verify_web_model.py` proves parity with
Python (600 fields, zero CMSR mismatches, yield agreeing to 1.5e-9 t/ha).

## Limitations

1. **Unconfoundedness** given recorded covariates is load-bearing and not verifiable
   from the data. Stress-tested in `results/confounding_sweep.csv`, not assumed away.
2. **Observational** — farmers chose their own rates; this is not a trial.
3. **Nano urea is never estimated.**
4. **Positivity thins at deep cuts** — the method abstains rather than extrapolating.
5. **Class guarantees, not field guarantees** — 11.2% of certified *fields* still
   exceed tolerance, against 8.3% of certified classes.
6. **One crop, one region, monsoon season.**
7. **Monetary figures are scenarios** — urea is subsidised; prices are parameters.
8. **Withholding measurements can buy a bigger cut.** Blanking the soil fields
   raises the mean certified cut from 15.9% to 18.3%, because an unmeasured field
   joins a broader, less responsive class. The bound still holds for the class it
   was issued to — but that is the wrong class for the field. A perverse incentive,
   documented rather than papered over: see [docs/RESULTS.md §9](docs/RESULTS.md).

CRISP-N is a research prototype, not an agronomic advisory service.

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

Cite the underlying data separately — see [data/README.md](data/README.md).

## Licence

MIT for the code. The CIMMYT survey is licensed by its publisher.
