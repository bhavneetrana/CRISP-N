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
