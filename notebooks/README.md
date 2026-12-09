# Notebooks

Two notebooks, same code, same numbers. Pick by what you want.

| | For |
|---|---|
| **[`CRISP_N_Colab_Short.ipynb`](CRISP_N_Colab_Short.ipynb)** ([Colab](https://colab.research.google.com/github/bhavneetrana/CRISP-N/blob/main/notebooks/CRISP_N_Colab_Short.ipynb)) | Getting the numbers. Three cells, about 4 minutes. |
| **[`CRISP_N_Colab.ipynb`](CRISP_N_Colab.ipynb)** ([Colab](https://colab.research.google.com/github/bhavneetrana/CRISP-N/blob/main/notebooks/CRISP_N_Colab.ipynb)) | Understanding them. Same run, broken into steps with the reasoning between them. |

Both print `Class coverage` of 1.000 against a 0.90 target. That line is the result.

## `CRISP_N_Colab.ipynb`

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/bhavneetrana/CRISP-N/blob/main/notebooks/CRISP_N_Colab.ipynb)

Reproduces the project's accuracy figures from scratch, in a browser, with no local
setup. It clones this repository, installs what Colab does not already have, builds the
benchmark, fits the yield model under 5-fold cross-validation, runs the full
certification pipeline and prints the results.

**Runtime:** roughly 6–12 minutes on a free CPU runtime. No GPU is required.

### What it prints

| Block | Metrics |
|---|---|
| Prediction accuracy | yield R², RMSE, MAE, MAPE, and the ratio to the benchmark's irreducible noise floor |
| Guarantee accuracy | class coverage against the 0.90 target, class and field false certification, number of simultaneous tests |
| Decision accuracy | mean certified cut against the oracle safe cut, over-issued and under-issued shares |
| Policy comparison | status quo vs a blanket 25% cut vs the certified policy, with the share of fields harmed |

Results are also written to `colab_accuracy.json` so they can be diffed against a
previous run.

### Sample size

`N_FIELDS` defaults to 12,000 so the notebook finishes quickly. The reference run
committed under `results/` uses 31,483. Set `N_FIELDS = 31483` to reproduce it, at
roughly 13 minutes for the pipeline cell.

The two differ in an instructive way, tabulated in section 8 of
`docs/CRISP-N_Accuracy_Comparison.pdf`: with fewer rows the conformal bounds widen, so
the method certifies fewer fields and smaller cuts. Coverage holds in both. What shrinks
is how much the method is willing to promise, not how often it keeps the promise.
