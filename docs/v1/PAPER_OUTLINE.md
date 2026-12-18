# Paper outline

Target length ~8,000 words. Venue options, roughly in order of fit:
*Smart Agricultural Technology*; *Frontiers in Sustainable Food Systems*;
*Agronomy* or *Remote Sensing* (MDPI); *Environmental Research: Food Systems*.
Workshop route: Climate Change AI (NeurIPS/ICLR) or an AI-for-Social-Good track.
Stretch: *Computers and Electronics in Agriculture*, ideally with an agronomist
co-author.

## Working title

*Certified Maximum Safe Reduction: simultaneously valid bounds on the yield cost
of cutting granular urea in South Asian rice*

## 1. Introduction

Open with the policy fact — widespread nitrogen overuse in South Asian rice —
and the promotional claim driving nano-urea adoption. Then the hinge: every
nano-urea recommendation bundles a granular cut with a foliar spray, and the
trial evidence places the risk almost entirely in the cut. Point recommendations
do not say how confident they are, so a farmer cannot tell a safe cut from an
optimistic one.

State the contributions:
1. CMSR, a certified dose frontier rather than a point rate.
2. Simultaneous validity across the whole dose × class table.
3. A measured impossibility result for per-field certification.
4. Covariate-shift-weighted certificates that transfer across regions or abstain.
5. A nano-urea layer that is explicitly a bounded scenario.

## 2. Related work

Four strands, and the hole between them (see `docs/INNOVATION.md` for the
citations and the exact framing):
survey-scale predictive nitrogen studies · causal ML for nitrogen at small scale
· conformal/risk-aware prescriptions that bound yield rather than effects ·
nano-urea agronomy with no field-specific guidance.

Be explicit that this paper does **not** claim causal ML beats predictive ML in
general. Section 6 reports that it does not, under unconfoundedness.

## 3. Problem formulation

Estimand `tau_d(x)`, sign convention (positive = yield lost), the tolerance and
why 5% (it mirrors the meta-analysis equivalence margin), the definition of
CMSR, and what a certificate does and does not assert.

## 4. Method

One subsection each: contrast construction and why both bands are two-sided;
cross-fitting and the AIPW score; class discovery on the fit split with bounds
on the calibration split; the union bound and monotone enforcement; weighted
conformal for transfer; abstention.

Include the design table (doses, band widths, arm sizes, realised vs nominal
gap) — it is the evidence that the contrast measures what the certificate claims.

## 5. Experimental setup

The semi-synthetic benchmark and its calibration against trial evidence; the
real CIMMYT survey; the learner line-up including the predictive baseline; the
metric list; the hidden-confounding sweep.

Make the point early that coverage is only checkable where truth is known, so
the benchmark is the measuring instrument and the survey is the application.

## 6. Results

**6.1 Learner contest.** PEHE, ATE bias, Spearman, RATE. Report that DR-learner
has the worst PEHE despite being doubly robust, and that DragonNet and the
causal forest lead on targeting.

**6.2 The certified frontier.** Distribution of CMSR; nitrogen released per
hectare; comparison with the 18 kg N/ha figure from the survey literature, now
with a confidence level attached.

**6.3 Coverage and false certification.** Class coverage against nominal;
class-level and field-level false certification side by side; CMSR versus the
oracle frontier, with the over-issue rate highlighted as the safety-relevant
direction.

**6.4 Individual versus class — the negative result.** The 13–20× width ratio.
Argue this is the section practitioners should read: it says where to spend
effort (reduce outcome noise, not model capacity).

**6.5 Transfer.** Leave-one-region-out with and without shift weighting;
abstention rates as the honest failure mode.

**6.6 Policy comparison.** Certified policy vs blanket 25% vs status quo, in
nitrogen and yield units first and money second.

**6.7 Sensitivity to unconfoundedness.** The sweep. State the breakdown point.

**6.8 Sample size.** Nothing certified at 9,000 fields; ~75% at 31,483. Frame as
a data-requirement finding for anyone planning a survey.

## 7. Discussion

What a certificate licenses and what it does not. Why the nano-urea question
reduces to the granular-cut question. Why abstention is the right default in
extension advice. The limits of observational nitrogen recommendation generally
— this is the honest centre of the paper.

## 8. Limitations and future work

The seven limitations from the README. Future work: a small randomised
validation on certified versus non-certified classes (the natural next study and
cheap, since the method tells you which classes to test); multi-nutrient
extension; in-season timing as a second treatment dimension.

## 9. Reproducibility

Repository, seeds, exact commands, artifact-by-artifact mapping from every table
and figure in the paper to a file in `artifacts/`.

## Figures

1. The CMSR concept — dose ladder with bounds against tolerance.
2. Pipeline schematic.
3. Benchmark calibration vs trial literature.
4. Learner comparison (PEHE and RATE).
5. CMSR distribution by region.
6. Coverage: class vs individual, with the width ratio.
7. Leave-one-region-out, weighted vs unweighted.
8. Confounding sweep: coverage and false certification vs confounding strength.
9. Policy frontier: nitrogen saved vs yield lost.
10. Decision-tree rules for the 25% dose.

## Tables

1. Dataset summary and variables.
2. Contrast design diagnostics per dose.
3. Learner comparison.
4. Coverage and false certification.
5. Policy comparison.

## What to do if the main result comes out negative

It is publishable either way, and the framing is already prepared.

- **Few fields certified.** The paper becomes "blanket nano-urea substitution
  advice is not supportable at field-class level with current survey data," plus
  the measured data requirement. This speaks directly to a live controversy.
- **Causal and predictive agree.** Already observed under unconfoundedness, and
  reported as such — it partially validates the existing survey literature,
  which is a useful result, and the certification layer remains new.
- **Transfer fails.** Then the abstention mechanism is the contribution:
  certificates that refuse to cross regions are safer than ones that pretend to.
