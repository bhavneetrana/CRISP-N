# Version 1 (superseded)

These documents describe the first version of CRISP-N. They are kept for the
record. **Do not quote their numbers.** The current method and results are in
[`../METHODOLOGY.md`](../METHODOLOGY.md), [`../RESULTS.md`](../RESULTS.md) and the
[paper](../../paper/CRISP-N_Paper.pdf).

## What was wrong

| Claim in these files | What is true |
|---|---|
| Class coverage 1.000 | The check scored every dose on the classes of the 10% dose. Scored on its own classes, 29 of the 30 bounds in that run hold (0.967). Fixed in `evaluation/coverage.py`. |
| "Conformal" class bounds | The class bound is a Student-t confidence bound on doubly robust scores. Only the per-field bound is conformal. |
| Certified cuts apply to each field's own rate | The loss was estimated at a stratum reference rate. Most fields apply less than that and lose more from the same percentage cut. |
| "Semi-synthetic" benchmark | No survey record enters it. It is fully synthetic. |
| Confounding makes the method cautious | Only in the tested direction. In the other direction certificates become false. |
| The overlap gate makes transfer safe | It misses differences in how yield responds to nitrogen. Local data are needed. |
| 23.5 kg N/ha agrees with the 18 kg N/ha of Coggins et al. | The first number comes from generated data, so it cannot confirm the second. |
