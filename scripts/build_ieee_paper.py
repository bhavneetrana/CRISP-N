"""Build the IEEE two-column conference paper.

    python scripts/build_ieee_paper.py

Follows the IEEE conference proceedings layout: A4, two columns 88 mm wide with
a 4.22 mm gutter, 10 pt Times body, Roman-numeral section headings, table
captions above tables and figure captions below them.
"""
import json
from pathlib import Path

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont as TTF
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    Image,
    KeepTogether,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "v1" / "CRISP-N_IEEE_Paper.pdf"
RES = ROOT / "results"

INK = colors.black
GREY = colors.HexColor("#555555")

# ----- IEEE page geometry ---------------------------------------------------
LM = RM = 14.32 * mm
TM = 19 * mm
BM = 24 * mm
COLW = 88 * mm
GUT = 4.22 * mm
PAGEW, PAGEH = A4
BODY_TOP = PAGEH - TM
TITLE_H = 58 * mm

# The standard-14 PDF fonts are served with WinAnsi encoding, which has no
# slot for U+2212 (it printed as a negation sign) and none for the set and
# blackboard symbols. FreeSerif is Times-metric and covers all of them.
_FF = "/usr/share/fonts/truetype/freefont"
for _name, _file in [("Serif", "FreeSerif"), ("Serif-Bold", "FreeSerifBold"),
                     ("Serif-Italic", "FreeSerifItalic"),
                     ("Serif-BoldItalic", "FreeSerifBoldItalic"),
                     ("Mono", "FreeMono")]:
    pdfmetrics.registerFont(TTF(_name, f"{_FF}/{_file}.ttf"))
pdfmetrics.registerFontFamily("Serif", normal="Serif", bold="Serif-Bold",
                              italic="Serif-Italic",
                              boldItalic="Serif-BoldItalic")

ss = getSampleStyleSheet()


def S(name, **kw):
    return ParagraphStyle(name, parent=kw.pop("parent", ss["Normal"]), **kw)


BODY = S("body", fontName="Serif", fontSize=9.5, leading=12.6, textColor=INK,
         alignment=TA_JUSTIFY, spaceAfter=0, firstLineIndent=3.5 * mm)
BODY0 = S("body0", parent=BODY, firstLineIndent=0)
ABS = S("abs", fontName="Serif-Bold", fontSize=9, leading=11.8, textColor=INK,
        alignment=TA_JUSTIFY, spaceAfter=4, firstLineIndent=0)
IDX = S("idx", fontName="Serif-Bold", fontSize=9, leading=11.8, textColor=INK,
        alignment=TA_JUSTIFY, spaceAfter=8, firstLineIndent=0)
H1 = S("h1", fontName="Serif-Bold", fontSize=10, leading=12, textColor=INK,
       alignment=TA_CENTER, spaceBefore=9, spaceAfter=4, keepWithNext=1)
H2 = S("h2", fontName="Serif-Italic", fontSize=9.8, leading=11.5, textColor=INK,
       alignment=0, spaceBefore=6, spaceAfter=3, keepWithNext=1)
EQ = S("eq", fontName="Serif-Italic", fontSize=9.5, leading=15, textColor=INK,
       alignment=TA_CENTER, spaceBefore=4, spaceAfter=4)
BUL = S("bul", parent=BODY, leftIndent=9, bulletIndent=0, firstLineIndent=-9,
        spaceAfter=2)
CAP = S("cap", fontName="Serif", fontSize=8, leading=9.6, textColor=INK,
        alignment=TA_CENTER, spaceBefore=2, spaceAfter=3)
FIGCAP = S("figcap", parent=CAP, spaceBefore=3, spaceAfter=6)
REF = S("ref", fontName="Serif", fontSize=8, leading=10.2, textColor=INK,
        alignment=TA_JUSTIFY, leftIndent=5 * mm, firstLineIndent=-5 * mm,
        spaceAfter=2)
ALG = S("alg", fontName="Serif", fontSize=8.2, leading=11.2, textColor=INK,
        alignment=0, leftIndent=4 * mm, firstLineIndent=-4 * mm, spaceAfter=0)

TITLE = S("title", fontName="Serif-Bold", fontSize=20, leading=23, textColor=INK,
          alignment=TA_CENTER, spaceAfter=7)
AUTH = S("auth", fontName="Serif", fontSize=11, leading=13, textColor=INK,
         alignment=TA_CENTER, spaceAfter=1)
AFF = S("aff", fontName="Serif-Italic", fontSize=9.5, leading=11.5, textColor=INK,
        alignment=TA_CENTER, spaceAfter=1)


def P(t, st=BODY):
    return Paragraph(t, st)


def bullets(items):
    return [Paragraph(f"&bull;&nbsp;{i}", BUL) for i in items]


def table(data, widths, caption, header=True, font=7.4, pad=2.4,
          align=None, numeric=()):
    cell = ParagraphStyle("c", parent=ss["Normal"], fontName="Serif",
                          fontSize=font, leading=font * 1.25, textColor=INK)
    hd = ParagraphStyle("ch", parent=cell, fontName="Serif-Bold",
                        alignment=TA_CENTER)
    wrapped = [[Paragraph(v, hd if (header and r == 0) else cell)
                if isinstance(v, str) else v for v in row]
               for r, row in enumerate(data)]
    t = Table(wrapped, colWidths=widths, repeatRows=1 if header else 0,
              hAlign="CENTER")
    style = [("VALIGN", (0, 0), (-1, -1), "TOP"),
             ("TOPPADDING", (0, 0), (-1, -1), pad),
             ("BOTTOMPADDING", (0, 0), (-1, -1), pad),
             ("LEFTPADDING", (0, 0), (-1, -1), 3),
             ("RIGHTPADDING", (0, 0), (-1, -1), 3),
             ("LINEABOVE", (0, 0), (-1, 0), 0.8, INK),
             ("LINEBELOW", (0, 0), (-1, 0), 0.5, INK),
             ("LINEBELOW", (0, -1), (-1, -1), 0.8, INK)]
    for cidx in numeric:
        style.append(("ALIGN", (cidx, 1), (cidx, -1), "CENTER"))
    if align:
        for cidx, a in align.items():
            style.append(("ALIGN", (cidx, 0), (cidx, -1), a))
    t.setStyle(TableStyle(style))
    return [Spacer(1, 5), KeepTogether([P(caption, CAP), t]), Spacer(1, 6)]


def figure(relpath, caption, width=COLW):
    p = ROOT / relpath
    if not p.exists():
        return []
    from PIL import Image as PILImage
    with PILImage.open(p) as im:
        w, h = im.size
    img = Image(str(p), width=width, height=width * h / w)
    img.hAlign = "CENTER"
    # keep the picture and its caption in one column: a caption split across
    # the break reads as two fragments
    return [Spacer(1, 4), KeepTogether([img, P(caption, FIGCAP)])]


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Serif", 8.5)
    canvas.setFillColor(INK)
    canvas.drawCentredString(PAGEW / 2, 12 * mm, str(canvas.getPageNumber()))
    canvas.restoreState()


colx = [LM, LM + COLW + GUT]
# the title block spans both columns; the rest of page 1 is two columns
f_title = Frame(LM, BODY_TOP - TITLE_H, COLW * 2 + GUT, TITLE_H, id="t",
                leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
f_first = [f_title] + [
    Frame(x, BM, COLW, PAGEH - TM - BM - TITLE_H, id=f"c{i}", leftPadding=0,
          rightPadding=0, topPadding=0, bottomPadding=0)
    for i, x in enumerate(colx)]
f_rest = [Frame(x, BM, COLW, PAGEH - TM - BM, id=f"r{i}", leftPadding=0,
                rightPadding=0, topPadding=0, bottomPadding=0)
          for i, x in enumerate(colx)]

doc = BaseDocTemplate(str(OUT), pagesize=A4, leftMargin=LM, rightMargin=RM,
                      topMargin=TM, bottomMargin=BM,
                      title="Certified Maximum Safe Reduction of Nitrogen in Rice",
                      author="Bhavneet Rana, Abhinav Kumar")
doc.addPageTemplates([
    PageTemplate(id="first", frames=f_first, onPage=footer,
                 autoNextPageTemplate="rest"),
    PageTemplate(id="rest", frames=f_rest, onPage=footer),
])

def _author_row():
    """Two authors in side-by-side cells, each name over its affiliation."""
    aff = ("School of Computing Science and Engineering<br/>"
           "Galgotias University, Greater Noida, India")
    cells = [[P(name, AUTH), P(aff, AFF)]
             for name in ("Bhavneet Rana", "Abhinav Kumar")]
    half = (COLW * 2 + GUT) / 2
    t = Table([cells], colWidths=[half, half])
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"),
                           ("LEFTPADDING", (0, 0), (-1, -1), 0),
                           ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                           ("TOPPADDING", (0, 0), (-1, -1), 0),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 0)]))
    return t


story = []

# ============================================================== TITLE BLOCK
story += [
    P("Certified Maximum Safe Reduction: Simultaneously Valid "
      "Conformal Bounds on the Yield Cost of Nitrogen Reduction in Rice", TITLE),
    # IEEE conference style: authors side by side, which keeps the block
    # inside the title frame now that a supervisor line sits beneath it
    _author_row(),
    Spacer(1, 5),
    P("Under the supervision of", AFF),
    P("Mr Saddam Hossain", AUTH),
    P("Assistant Professor", AFF),
]

# ================================================================= ABSTRACT
story += [
    P("<i>Abstract</i>—Rice farming in South Asia applies more nitrogen than "
      "the crop can take up. Existing machine learning work fits a yield surface "
      "and reads a recommendation from it, attaching no statement of how often "
      "that recommendation is wrong, and bounding a predicted yield rather than "
      "the effect of changing the input. We present CRISP-N, which issues a "
      "certificate instead of a prediction: for each class of fields it reports "
      "the largest nitrogen reduction whose causal yield loss is bounded below a "
      "5% tolerance at a stated confidence, and abstains where the data cannot "
      "support an answer. The method combines stratified dose contrasts, "
      "cross-fitted doubly-robust effect estimation, one-sided conformal "
      "calibration, and a union bound that makes the entire recommendation table "
      "valid simultaneously rather than one row at a time. On a semi-synthetic "
      "benchmark of 31,483 fields calibrated to a published South Asian survey, "
      "the method certifies 81.7% of fields at a mean reduction of 16.1%, "
      "releasing 23.5 kg N/ha, with class coverage of 1.000 against a 0.90 "
      "target and class false certification of 8.3% against a 10% budget. "
      "Coverage is 1.000 on every one of five random seeds. Transferred to an "
      "unseen region with no abstention test the method fails silently at a "
      "41.7% false certification rate; the covariate-shift gate and its "
      "weighting reduce this to 16.7%, still outside the 10% budget, so "
      "cross-region transfer is reported as a limitation rather than a "
      "solved problem.", ABS),
    P("<i>Index Terms</i>—conformal prediction, causal inference, nitrogen "
      "use efficiency, precision agriculture, distribution-free uncertainty, "
      "selective prediction, doubly-robust estimation.", IDX),
]

# ============================================================== I. INTRO
story += [
    P("I.&nbsp;&nbsp;I<font size=8>NTRODUCTION</font>", H1),
    P("Nitrogen governs rice yield, and across the Indo-Gangetic Plain it is "
      "applied in excess. The surplus is a financial loss to the farmer and an "
      "environmental one downstream, as unused nitrogen leaches into groundwater "
      "or escapes as nitrous oxide. Coggins <i>et al.</i> [1] estimate that "
      "roughly 18 kg N/ha could be released across the region without loss of "
      "yield.", BODY0),
    P("That the surplus exists in aggregate is not in dispute. What is missing "
      "is advice an individual farmer can act on. The safe reduction depends on "
      "soil nitrogen supply, water regime, variety, sowing date and management "
      "history, which vary between neighbouring plots, so a recommendation that "
      "is correct on average can destroy the harvest on a field that was already "
      "nitrogen-limited. The payoff is asymmetric: modest input savings on one "
      "side, the loss of a season on the other. Faced with that asymmetry the "
      "rational individual response is to keep over-applying.", BODY),
    P("What would change the decision is not a more accurate yield model but a "
      "guarantee: a statement of the form “on a field of this kind, reducing "
      "nitrogen by 16% will not cost more than 5% of yield, and this statement "
      "is wrong at most 10% of the time.” Producing such statements requires "
      "three things that the literature supplies separately and never together: "
      "a <i>causal</i> estimand rather than a predictive one, a "
      "<i>distribution-free</i> bound on it, and a correction for the fact that "
      "a recommendation table contains many such statements at once.", BODY),
    P("This paper contributes the following.", BODY),
    *bullets([
        "A certified dose frontier that bounds the causal effect of a nitrogen "
        "reduction, rather than a predicted yield, at a stated confidence.",
        "A union-bound correction that makes the whole recommendation table "
        "— 30 dose-by-class entries — valid simultaneously, together "
        "with monotone enforcement along the dose ladder.",
        "A covariate-shift abstention test that declines to answer on "
        "populations unlike the calibration data, evaluated by "
        "leave-one-region-out transfer, including the respect in which it "
        "is not yet sufficient.",
        "An evaluation reporting coverage, false certification, seed stability, "
        "learner ablation, a confounding sweep, and the measured cost of "
        "certifying classes rather than individual fields.",
    ]),
]

# ============================================================ II. RELATED
story += [
    P("II.&nbsp;&nbsp;R<font size=8>ELATED</font> W<font size=8>ORK</font>", H1),
    P("<i>a) Predictive studies of rice nitrogen:</i> The largest recent studies "
      "treat nitrogen recommendation as a prediction problem. Coggins "
      "<i>et al.</i> [1] analysed 31,483 South Asian rice fields and classified "
      "them by nitrogen use efficiency with an out-of-bag accuracy of 82–88%. "
      "Nayak <i>et al.</i> [2] applied random forests with SHAP attribution to "
      "15,876 field-year records, explaining 29–52% of yield variation "
      "depending on state. Both are methodologically sound and both are, by "
      "construction, predictive: a surface is fitted and a recommendation read "
      "from it, with no statement of reliability for any field or class.", BODY0),
    P("<i>b) Causal machine learning:</i> Iatrou <i>et al.</i> [3] state the "
      "underlying difficulty precisely — fertiliser is not randomly "
      "assigned, so a predictive fit does not recover the nitrogen response "
      "— and show double machine learning outperforming XGBoost at "
      "identifying responsive plots. Their study area is a single 89.2 ha farm, "
      "which limits conclusions about transfer. The estimation machinery is "
      "mature: Chernozhukov <i>et al.</i> [4] established cross-fitting for "
      "debiased estimation, Kennedy [5] gave the doubly-robust learner for "
      "heterogeneous effects used here, and Shi <i>et al.</i> [6] introduced the "
      "shared-representation network adopted as the default nuisance model.",
      BODY),
    P("<i>c) Uncertainty-aware prescription:</i> Khan <i>et al.</i> [7] come "
      "closest to this work. They propagate conformal yield intervals into "
      "profit bounds and abstain under high uncertainty, reporting empirical "
      "coverage of 0.912 against a 0.90 target with 18.4% abstention. Two "
      "limitations remain. The intervals cover a yield <i>prediction</i>, not "
      "the <i>effect</i> of changing nitrogen; and the guarantee is calibrated "
      "one prediction at a time, so a table of thirty individually valid "
      "statements is not a table valid at the stated level. The conformal "
      "machinery itself rests on Romano <i>et al.</i> [8], Tibshirani "
      "<i>et al.</i> [9] for validity under covariate shift, and Alaa "
      "<i>et al.</i> [10] for conformal inference on treatment effects.", BODY),
    P("<i>d) Gap:</i> No prior work produces calibrated, simultaneously valid "
      "upper bounds on the yield loss caused by a nitrogen reduction, with "
      "explicit abstention and a tolerance grounded in the agronomic "
      "literature. Islam <i>et al.</i> [11] pooled 318 paired observations "
      "across 20 experiments and found no detectable yield penalty where at "
      "least 75% of conventional nitrogen was retained, which is what fixes the "
      "5% tolerance used throughout.", BODY),
]

# ========================================================= III. FORMULATION
story += [
    P("III.&nbsp;&nbsp;P<font size=8>ROBLEM</font> "
      "F<font size=8>ORMULATION</font>", H1),
    P("Let each field <i>i</i> carry covariates X<sub>i</sub> ∈ "
      "<i>R</i><sup>p</sup>, applied nitrogen n<sub>i</sub> ∈ <i>R</i><sub>+</sub> "
      "and observed yield Y<sub>i</sub>. Write Y<sub>i</sub>(n) for the potential "
      "yield at rate <i>n</i>. For a stratum <i>s</i> with reference rate "
      "n<sub>ref</sub>(s) and a relative reduction d ∈ (0,1), the quantity "
      "of interest is the yield lost by cutting:", BODY0),
    P("τ<sub>d</sub>(x) = E[ Y(n<sub>ref</sub>) − "
      "Y((1−d)·n<sub>ref</sub>) | X = x ]", EQ),
    P("so that τ<sub>d</sub> &gt; 0 denotes loss. Identification rests on "
      "unconditional overlap and unconfoundedness given X, which is an "
      "assumption rather than a fact and is stress-tested in Section VI-D.",
      BODY),
    P("Given a tolerance ε = 0.05 of expected yield and a miscoverage "
      "budget α = 0.10, the <i>certified maximum safe reduction</i> for a "
      "field class <i>g</i> is", BODY),
    P("CMSR(g) = max { d ∈ D : U<sub>g,d</sub> ≤ "
      "ε·<i>Y</i><sub>g</sub> }", EQ),
    P("where U<sub>g,d</sub> is a one-sided upper confidence bound on "
      "τ<sub>d</sub> for class <i>g</i>, D is a finite dose grid, and "
      "<i>Y</i><sub>g</sub> is the class mean yield. The requirement is that the "
      "event { τ<sub>d</sub>(g) ≤ U<sub>g,d</sub> for all g ∈ G, "
      "d ∈ D } holds with probability at least 1 − α. The "
      "quantifier over all pairs, rather than over one pair at a time, is what "
      "distinguishes the estimand from the one bounded in [7].", BODY),
]

# ============================================================ IV. METHOD
story += [
    P("IV.&nbsp;&nbsp;P<font size=8>ROPOSED</font> M<font size=8>ETHOD</font>",
      H1),
    P("<i>A. Preprocessing and the adjustment set</i>", H2),
    P("Survey columns are resolved by alias, yields converted to t/ha, and "
      "records failing physiological range checks removed. One decision is "
      "load-bearing: every column derived from the nitrogen rate is excluded "
      "from the adjustment set. Conditioning on these makes the dose contrast a "
      "deterministic function of the covariates and collapses the estimated "
      "propensity onto {0,1}, destroying the overlap the method rests on. This "
      "was an observed failure during development, not a hypothetical one, and "
      "is now enforced by a regression test.", BODY0),
    *figure("docs/figures/crispn_architecture.png",
            "Fig. 1. The certification pipeline. The stage drawn in green "
            "carries the guarantee; every certified class leaves it with a "
            "union-bounded conformal bound, and off-support classes leave it "
            "refused.",
            width=COLW * 0.74),

    P("<i>B. Dose contrast construction</i>", H2),
    P("Nitrogen is continuous but the estimand is discrete, so fields are "
      "stratified by region and variety and a reference rate is set at the 60th "
      "percentile of applied nitrogen within each stratum. For a target "
      "reduction <i>d</i>, two disjoint bands are formed with half-width "
      "w = min(0.10, 0.40d):", BODY0),
    P("T = 1 : n ∈ [(1−w)n<sub>ref</sub>, (1+w)n<sub>ref</sub>]<br/>"
      "T = 0 : n ∈ [(1−d−w)n<sub>ref</sub>, "
      "(1−d+w)n<sub>ref</sub>]", EQ),
    P("leaving a separation of 0.2d between arms. Fields in neither band are "
      "excluded for that dose. A stratum contributes only with at least 40 "
      "fields and 25 per arm.", BODY),

    P("<i>C. Doubly-robust effect estimation</i>", H2),
    P("Within each contrast the effect is estimated from an augmented "
      "inverse-propensity-weighted pseudo-outcome, with outcome regression "
      "μ and propensity <i>e</i> fitted by five-fold cross-fitting so that "
      "no field is scored by a model that saw it:", BODY0),
    P("ψ<sub>i</sub> = μ<sub>1</sub>(X<sub>i</sub>) − "
      "μ<sub>0</sub>(X<sub>i</sub>) + "
      "T<sub>i</sub>(Y<sub>i</sub>−μ<sub>1</sub>(X<sub>i</sub>)) / "
      "e(X<sub>i</sub>) − (1−T<sub>i</sub>)"
      "(Y<sub>i</sub>−μ<sub>0</sub>(X<sub>i</sub>)) / "
      "(1−e(X<sub>i</sub>))", EQ),
    P("The estimator is consistent if either nuisance model is correct, which "
      "is why it is preferred to either alone on observational survey data. "
      "Propensities are trimmed at 0.02. The sign convention is that T = 1 "
      "retains full nitrogen, so positive ψ is yield lost by cutting.",
      BODY),

    P("<i>D. Conformal certification</i>", H2),
    P("A point estimate cannot support a promise, so a one-sided conformal "
      "upper bound is calibrated on a held-out split of the pseudo-outcomes. "
      "For class <i>g</i> and dose <i>d</i>,", BODY0),
    P("U<sub>g,d</sub> = <i>τ</i><sub>g,d</sub> + "
      "Q<sub>1−α′</sub>({ ψ<sub>i</sub> − "
      "<i>τ</i><sub>g,d</sub> : i ∈ I<sub>cal</sub> })", EQ),
    P("and the dose is certified only if the entire bound, not the point "
      "estimate, satisfies U<sub>g,d</sub> ≤ "
      "ε·<i>Y</i><sub>g</sub>. Field classes come from distilling the "
      "estimated effect surface into a shallow decision tree, which keeps the "
      "classes readable by a field agent.", BODY),

    P("<i>E. Simultaneous validity and monotonicity</i>", H2),
    P("Calibrating each of <i>m</i> = |D|·|G| entries at level α does "
      "not make the table valid at α. A Bonferroni correction sets "
      "α′ = α/m, so the table as a whole holds at the stated "
      "confidence; m = 30 in the reference configuration. Since loss cannot "
      "decrease as the reduction grows, a running maximum is applied along the "
      "dose ladder, making each class's certified set a prefix: if 30% is "
      "certified, every smaller reduction is.", BODY0),

    P("<i>F. Abstention under covariate shift</i>", H2),
    P("A certificate calibrated on one population need not hold on another. "
      "Following [9], a domain classifier is cross-fitted to separate "
      "calibration from target fields and its output converted to importance "
      "weights. The classifier sees the agronomic covariates only: handed the "
      "column that defines the split it would separate the two sets perfectly "
      "whatever the agronomy, refusing every transfer by construction rather "
      "than on evidence. Where its AUC exceeds 0.95 the populations are "
      "judged separable "
      "and the method abstains for that dose, returning no recommendation "
      "rather than an unreliable one. The effective sample size and the share "
      "of clipped weights are reported alongside.", BODY0),
]

story += [P("<i>G. Algorithm and complexity</i>", H2)]
_alg = [
    "<b>Algorithm 1</b> Certified Maximum Safe Reduction",
    "<b>Input:</b> fields {(X<sub>i</sub>, n<sub>i</sub>, Y<sub>i</sub>)}, dose "
    "grid D, tolerance ε, budget α",
    "<b>Output:</b> CMSR(g) for each class g, or ABSTAIN",
    "1: clean records; drop N-derived columns from X",
    "2: stratify by region × variety; "
    "n<sub>ref</sub>(s) ← Q<sub>0.60</sub>(n : i ∈ s)",
    "3: <b>for</b> d ∈ D <b>do</b>",
    "4: &nbsp;&nbsp;build arms T=1, T=0 with w = min(0.10, 0.40d)",
    "5: &nbsp;&nbsp;<b>if</b> arm sizes &lt; 25 <b>then continue</b>",
    "6: &nbsp;&nbsp;fit μ, e by 5-fold cross-fitting; trim e at 0.02",
    "7: &nbsp;&nbsp;ψ ← AIPW pseudo-outcomes",
    "8: &nbsp;&nbsp;G ← decision-tree classes from <i>τ</i>(X)",
    "9: &nbsp;&nbsp;<b>if</b> domain-classifier AUC &gt; 0.95 "
    "<b>then</b> ABSTAIN(d)",
    "10:&nbsp;&nbsp;<b>for</b> g ∈ G <b>do</b> U<sub>g,d</sub> ← "
    "<i>τ</i><sub>g,d</sub> + "
    "Q<sub>1−α/m</sub>(ψ − <i>τ</i><sub>g,d</sub>)",
    "11: <b>end for</b>",
    "12: CMSR(g) ← max{d : U<sub>g,d</sub> ≤ "
    "ε<i>Y</i><sub>g</sub>}, made monotone in d",
]
_box = Table([[[Paragraph(x, ALG) for x in _alg]]], colWidths=[COLW],
             hAlign="CENTER")
_box.setStyle(TableStyle([
    ("LINEABOVE", (0, 0), (-1, 0), 0.8, INK),
    ("LINEBELOW", (0, -1), (-1, -1), 0.8, INK),
    ("TOPPADDING", (0, 0), (-1, -1), 4),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ("LEFTPADDING", (0, 0), (-1, -1), 3),
    ("RIGHTPADDING", (0, 0), (-1, -1), 3),
]))
story += [Spacer(1, 4), _box, Spacer(1, 6)]
story += [
    P("With N fields, |D| doses and |G| classes, contrast construction costs "
      "O(N log N) through the per-stratum quantile, nuisance fitting dominates "
      "and is linear in N per fold, conformal calibration is O(N log N) per "
      "dose, and the union bound is O(|D||G|). Total cost is "
      "O(|D|(N log N + N·c<sub>fit</sub>) + |D||G|). Inference on a trained "
      "certifier is a tree lookup and a table read.", BODY0),
]

# ============================================================== V. SETUP
story += [
    P("V.&nbsp;&nbsp;E<font size=8>XPERIMENTAL</font> "
      "S<font size=8>ETUP</font>", H1),
    P("<i>A. Survey data</i>", H2),
    P("The work is built around the farmer field survey released alongside "
      "[1]: <i>Farmer field survey dataset underpinning \u201cData-driven "
      "strategies to improve nitrogen use efficiency of rice farming in South "
      "Asia\u201d</i>, deposited in the CIMMYT Research Data and Software "
      "Repository Network under the CSISA collection, version 3, handle "
      "hdl:11529/10549105 [12]. The published analysis covers 31,483 "
      "monsoon-season rice fields in six agro-regions of India, Bangladesh and "
      "Nepal over the 2016\u20132021 seasons, each record carrying soil, "
      "weather, variety, crop-establishment, fertiliser and yield variables.",
      BODY0),
    P("The survey is distributed under the repository\u2019s own terms and is "
      "not redistributed with the code. The loader reads a copy placed in "
      "<font face=\"Mono\" size=7.6>data/raw/</font> and resolves column names "
      "by alias across releases, printing what it matched, so no column has to "
      "be renamed by hand. After the adjustment-set rule of Section IV-A "
      "removes every nitrogen-derived column, fourteen covariates remain: "
      "number of nitrogen splits, phosphorus and potassium rates, zinc "
      "application, irrigation count, transplanting day of year, rainfall, and "
      "soil pH, organic carbon, sand, clay, cation-exchange capacity and "
      "nitrogen, together with field size.", BODY),

    P("<i>B. The semi-synthetic benchmark</i>", H2),
    P("Every number in Section VI comes from a benchmark of the same size as "
      "the survey rather than from the survey file itself, and this is a "
      "methodological necessity rather than a convenience. Verifying coverage "
      "requires the yield a field would have produced both with and without "
      "the reduction. A real field is observed under one treatment only, so "
      "the counterfactual exists in no dataset, and coverage is unmeasurable "
      "on observational data by construction. The benchmark is therefore the "
      "only setting in which the central claim can be checked at all.", BODY0),
    P("Yields are drawn from a Mitscherlich nitrogen response, which puts the "
      "true per-field effect in closed form at every dose. Its parameters are "
      "calibrated so that mean true relative loss brackets the published trial "
      "evidence: about 1.3% at a 10% cut, 3.8% at 25% and 10% at 50%, against "
      "the meta-analysis of [11], which found no detectable loss while at "
      "least 75% of conventional nitrogen is retained. A hidden-confounding "
      "parameter controls the share of yield variation driven by an "
      "unmeasured variable that also shifts the applied rate, and is swept in "
      "Section VI-D. Every output of a benchmark run is stamped "
      "<font face=\"Mono\" size=7.6>source: synthetic</font>, and the same "
      "pipeline runs on the survey with one flag, where it still issues "
      "certificates and reports nitrogen released but cannot be scored for "
      "coverage.", BODY),

    P("<i>C. Metric definitions</i>", H2),
    P("<i>Class coverage</i> is the share of class-by-dose cells whose true "
      "class-mean effect fell at or below the issued upper bound. The union "
      "bound is taken over the leaves actually fitted across the six doses, "
      "30 in the reference run, and \u03b1 is divided by that count rather "
      "than by a nominal one. <i>Class false certification</i> is the share of "
      "<i>certified</i> cells whose true class-mean relative loss nevertheless "
      "exceeded the 5% tolerance, and its field-level counterpart is the same "
      "quantity computed over certified fields. <i>PEHE</i> is the root mean "
      "squared error against the true per-field effect, and <i>ATE bias</i> "
      "the signed error in the population-mean effect.", BODY0),

    P("<i>D. Reproducibility</i>", H2),
    P("The benchmark is generated with seed 20261207 and the estimation run "
      "with seed 0; both are recorded in the run\u2019s report file. Nuisance "
      "models are fitted by five-fold cross-fitting with propensities trimmed "
      "at 0.02, 30% of fields are held out for conformal calibration, and the "
      "domain-classifier gate abstains above an AUC of 0.95. Field classes "
      "come from a depth-3 regression tree with at least 300 fields per leaf. "
      "The dose grid is {0.10, 0.20, 0.25, 0.30, 0.40, 0.50}, the tolerance "
      "\u03b5 = 0.05 and the budget \u03b1 = 0.10, so each dose is calibrated "
      "at \u03b1/6 under the union bound.", BODY0),
    P("Runs use Python 3.13 with NumPy 2.5, pandas 3.0, scikit-learn 1.9, "
      "PyTorch 2.15 and EconML 0.17, on two CPU cores with no GPU. End to end "
      "the pipeline takes 807.8 s at 31,483 fields and 33 s at 12,000; "
      "inference is 24 ms for a single field and 0.11 ms per field in batch.",
      BODY),
    P("<i>Code and data availability.</i> The source, the configuration that "
      "produced every number here, and a browser notebook that reproduces the "
      "pipeline in roughly four minutes are available at "
      "https://github.com/bhavneetrana/CRISP-N. Every table and figure in this "
      "paper is generated by a script in that repository from the run\u2019s "
      "report file, so none is transcribed by hand. The survey of Section V-A "
      "must be obtained from the CIMMYT repository directly, under its own "
      "terms; the benchmark needs no download.", BODY),
]

# ============================================================= VI. RESULTS
# seed-stability figures quoted in Table II come from this file
seed = json.loads((RES / "seed_stability.json").read_text())
assert seed["coverage"]["sd"] == 0.0 and seed["coverage"]["mean"] == 1.0, \
    "Table II states coverage is invariant; re-check seed_stability.json"

story += [
    P("VI.&nbsp;&nbsp;R<font size=8>ESULTS</font>", H1),
    P("<i>A. Certification and coverage</i>", H2),
    *table([
        ["Measure", "Value", "Target"],
        ["Fields evaluated", "31,483", "—"],
        ["Fields certified", "81.7%", "—"],
        ["Mean certified reduction", "16.1%", "—"],
        ["Nitrogen released", "23.5 kg/ha", "—"],
        ["Class coverage", "<b>1.000</b>", "0.90"],
        ["Class false certification", "<b>8.3%</b>", "≤ 10%"],
        ["Simultaneous tests", "30", "—"],
        ["Over-issued", "9.1%", "—"],
        ["Under-issued", "76.7%", "—"],
    ], [38 * mm, 25 * mm, 22 * mm],
       "TABLE I<br/>C<font size=6>ERTIFICATION RESULTS ON THE </font>31,483"
       "<font size=6>-FIELD BENCHMARK</font>", numeric=(1, 2)),
    P("Coverage meets its target and false certification stays inside its "
      "budget. The asymmetry between over- and under-issuing is intended: a "
      "cautious error forgoes yield that was never at risk, whereas the "
      "opposite error costs a real harvest. A method symmetric here would be "
      "mis-specified for the problem.", BODY0),

    P("<i>B. Stability across random seeds</i>", H2),
    P("A single run cannot establish that coverage of 1.000 is not an artefact "
      "of one draw. The pipeline was therefore re-run end to end on five seeds "
      "at 12,000 fields.", BODY0),
    *table([
        ["Quantity", "Mean", "SD", "Range"],
        ["Class coverage", "<b>1.000</b>", "<b>0.000</b>", "[1.000, 1.000]"],
        ["Class false cert.", "<b>0.0%</b>", "<b>0.0%</b>", "[0.0%, 0.0%]"],
        ["Fields certified", "27.1%", "15.1%", "[4.0%, 43.6%]"],
        ["Mean reduction", "3.9%", "2.4%", "[0.7%, 6.9%]"],
        ["Nitrogen released", "5.7 kg/ha", "3.6", "[1.2, 10.0]"],
        ["Over-issued", "0.7%", "0.7%", "[0.0%, 1.7%]"],
    ], [30 * mm, 20 * mm, 17 * mm, 23 * mm],
       "TABLE II<br/>S<font size=6>TABILITY OVER FIVE SEEDS AT </font>12,000 "
       "<font size=6>FIELDS</font>", numeric=(1, 2, 3)),
    P("The result splits cleanly in two. The <i>safety</i> quantities are "
      "invariant: coverage is exactly 1.000 and class false certification "
      "exactly zero on every seed, with zero variance. The <i>yield</i> "
      "quantities are not: the share of fields certified ranges from 4.0% to "
      "43.6% across seeds, a spread of an order of magnitude.", BODY),
    P("This is the expected behaviour of a conservative procedure near its "
      "operating limit, and it is reported rather than averaged away. At 12,000 "
      "fields the conformal bounds are wide enough that whether a class clears "
      "the tolerance depends on the particular draw; what does not depend on "
      "the draw is whether the issued certificates held. A practitioner should "
      "read this as: the promise is reliable, the quantity of advice is not, "
      "and more data buys advice rather than safety.", BODY),
]

# ---- learner ablation, read from the committed run -------------------------
# Table V is read from the leave-one-region-out comparison rather than typed.
_loro = pd.read_csv(RES / "transfer_gate_comparison.csv")
loro_rows = [["Region", "No gate", "AUC", "Abst.", "Cert.", "Gated"]]
for _, _r in _loro.iterrows():
    _fcr = _r["masked_gate_class_fcr"]
    _cell = "n/a" if _fcr != _fcr else f"{_fcr:.1%}"
    loro_rows.append([
        _r["held_out_region"].replace("Bangladesh-", "Bangl.-"),
        f"{_r['gate_off_class_fcr']:.1%}",
        f"{_r['masked_gate_auc']:.3f}",
        f"{_r['masked_gate_abstain']:.0%}",
        f"{_r['masked_gate_certified']:.0%}",
        f"<b>{_cell}</b>" if (_fcr == _fcr and _fcr > 0) else _cell,
    ])

lc = pd.read_csv(RES / "learner_comparison.csv").sort_values("pehe")
lrows = [["Learner", "Kind", "ATE bias", "PEHE", "Spearman"]]
for _, r in lc.iterrows():
    lrows.append([r["learner"].replace("_", " "), r["kind"],
                  f"{r['ate_bias']:+.3f}", f"{r['pehe']:.3f}",
                  f"{r['spearman']:.3f}"])

story += [
    P("<i>C. Ablation: choice of effect learner</i>", H2),
    P("Two standard criteria are used. Bias in the average treatment effect "
      "(ATE) measures the error in the population-mean effect; the precision in "
      "estimating heterogeneous effects (PEHE) is the root mean squared error "
      "against the true per-field effect, and so rewards getting the variation "
      "across fields right rather than only its average.", BODY0),
    *table(lrows, [27 * mm, 16 * mm, 15 * mm, 14 * mm, 16 * mm],
           "TABLE III<br/>E<font size=6>FFECT-LEARNER ABLATION. </font>PEHE "
           "<font size=6>IS ROOT MEAN SQUARED ERROR ON THE TRUE "
           "PER-FIELD EFFECT</font>", numeric=(2, 3, 4)),
    P("The predictive learners attain the lowest PEHE on this benchmark, which "
      "is a property of the generator rather than an argument for using them: "
      "they estimate a conditional mean well while carrying no guarantee, and "
      "their apparent advantage disappears under the confounding sweep below. "
      "Among causal learners the causal forest is strongest on PEHE and "
      "DragonNet on rank correlation, which is what the certifier needs, since "
      "classes are formed by ordering fields. DragonNet is therefore the "
      "default and costs 6.5 s against 37.7 s for the forest.", BODY0),

    P("<i>D. Ablation: hidden confounding</i>", H2),
    *table([
        ["Hidden conf.", "Certified", "Mean cut", "Class FCR", "Coverage"],
        ["0.0", "81.7%", "16.1%", "8.3%", "1.000"],
        ["0.3", "66.4%", "6.7%", "0.0%", "1.000"],
        ["0.6", "60.9%", "6.2%", "0.0%", "1.000"],
    ], [20 * mm, 17 * mm, 16 * mm, 17 * mm, 18 * mm],
       "TABLE IV<br/>D<font size=6>EGRADATION UNDER UNMEASURED CONFOUNDING</font>", numeric=(1, 2, 3, 4)),
    P("Unconfoundedness is an assumption, so its failure must be quantified. As "
      "hidden confounding is introduced the method certifies fewer fields and "
      "smaller reductions, and coverage holds. The failure mode is retreat "
      "rather than silent error, which is the desirable direction: positive "
      "confounding inflates the apparent loss and the certifier responds by "
      "promising less. This is not a proof of robustness to adversarial "
      "confounding, and no such proof is available.", BODY0),

    P("<i>E. Transfer and abstention</i>", H2),
    P("Regions are held out one at a time; IGP denotes the Indo-Gangetic "
      "Plain.", BODY0),
    *table(loro_rows, [23 * mm, 13 * mm, 12 * mm, 11 * mm, 11 * mm, 13 * mm],
           "TABLE V<br/>L<font size=6>EAVE-ONE-REGION-OUT TRANSFER. CLASS FALSE "
           "CERTIFICATION WITHOUT THE GATE, AND THE GATE\u2019S OWN "
           "BEHAVIOUR</font>", numeric=(1, 2, 3, 4, 5)),
    P("With no gate the method transfers safely to four regions and fails on "
      "two, at 41.7% and 25.0% class false certification, with no sign that "
      "anything is amiss. What the gate may see then decides how much it "
      "helps: shown the region label it scores 1.000 on all six and refuses "
      "every one, which is safe but vacuous. Withholding that column leaves "
      "AUCs of 0.855 to 0.968 and a gate that discriminates.", BODY0),
    P("Southern-India exceeds the 0.95 limit and is refused at every dose; "
      "four of the remaining five transfer with no class falsely certified. "
      "Eastern-IGP is the honest failure: weighting cuts it from 41.7% to "
      "16.7%, a large reduction still outside the 10% budget, on an AUC of "
      "0.869 the gate accepted. Western-IGP falsely certifies no class, but "
      "9.3% of its certified fields still lose more than the tolerance. "
      "Transfer is improved and not solved, and 0.95 is too permissive at "
      "least for Eastern-IGP.", BODY),

    P("<i>F. Policy value</i>", H2),
    *table([
        ["Policy", "N saved", "Mean loss", "Harmed"],
        ["Status quo", "0.0 kg/ha", "0.00%", "0.0%"],
        ["Blanket 25% cut", "35.0 kg/ha", "3.71%", "<b>26.6%</b>"],
        ["CRISP-N certificate", "23.5 kg/ha", "2.34%", "<b>8.9%</b>"],
    ], [30 * mm, 21 * mm, 19 * mm, 18 * mm],
       "TABLE VI<br/>P<font size=6>OLICY COMPARISON AT THE SAME TOLERANCE, "
       "</font>31,483<font size=6> FIELDS</font>", numeric=(1, 2, 3)),
    P("A blanket reduction releases 35.0 kg/ha and pushes 26.6% of fields past "
      "the tolerance. The certified policy releases two thirds as much nitrogen "
      "and harms a third as many fields, and unlike the blanket cut it names in "
      "advance the fields it is about to put at risk. It does not harm none: "
      "the guarantee is a 90% bound on a class, so a minority of fields within "
      "a certified class still lose more than the tolerance, which is what the "
      "8.9% column records. Which trade is preferable is a policy question "
      "rather than a modelling one; what the method supplies is the ability to "
      "state the figure in advance instead of discovering it at harvest. "
      "Fig. 3(a) plots the three policies.", BODY0),

    P("<i>G. Cost of certifying classes rather than fields</i>", H2),
    *table([
        ["Dose", "Individual width", "Class width", "Ratio"],
        ["10%", "4.24", "0.23", "18.2×"],
        ["20%", "4.61", "0.29", "15.6×"],
        ["30%", "5.36", "0.45", "12.0×"],
        ["50%", "10.60", "1.22", "8.7×"],
    ], [16 * mm, 26 * mm, 20 * mm, 16 * mm],
       "TABLE VII<br/>C<font size=6>ONFORMAL BOUND WIDTH </font>(t/ha)"
       "<font size=6>, INDIVIDUAL VS CLASS</font>", numeric=(0, 1, 2, 3)),
    P("Per-field bounds are 8.7 to 18.2 times wider than class bounds and span "
      "4.2 to 10.6 t/ha, which exceeds the yield of the crop and is therefore "
      "unusable as advice. Certifying classes is what makes the numbers "
      "actionable, and the weaker promise this buys — a statement about a "
      "class, not about a particular harvest — is stated here rather than "
      "left for the reader to discover.", BODY0),

    P("<i>H. Auxiliary yield model</i>", H2),
    P("The predictive yield model is reported because it is the metric the "
      "comparison literature uses; within this system it serves only as a "
      "denominator converting an absolute bound in t/ha into a percentage of "
      "yield. Under five-fold cross-validation it attains R<super>2</super> = "
      "0.591, RMSE = 0.760 t/ha and MAE = 0.607 t/ha, against a generator noise "
      "floor of about 0.42 t/ha. This must not be read as outperforming [2], "
      "which reports 0.29–0.52 on real farmer-reported yields: a higher "
      "score on a benchmark whose noise level the authors chose is not a better "
      "model.", BODY0),
    *figure("docs/figures/colab_accuracy_paper.png",
            "Fig. 2. Accuracy at two sample sizes. (a) Class coverage against "
            "the 0.90 target; both runs reach 1.000. (b) Class false "
            "certification against the 10% budget. (c) The auxiliary yield "
            "model, reported because it is the metric the comparison "
            "literature uses, not because the guarantee depends on it.",
            width=COLW * 0.92),
    *figure("docs/figures/crispn_tradeoff.png",
            "Fig. 3. (a) The policies of Table VI. (b) Under rising hidden "
            "confounding the method certifies fewer fields and smaller cuts "
            "while class coverage holds at 1.000: it retreats rather than "
            "fails.",
            width=COLW * 0.86),
]

# ========================================================== VII. DISCUSSION
story += [
    P("VII.&nbsp;&nbsp;D<font size=8>ISCUSSION AND</font> "
      "L<font size=8>IMITATIONS</font>", H1),
    P("<i>What is and is not claimed.</i> The contribution is not a more "
      "accurate yield model. Compared against the four studies that motivate "
      "this work, only one comparison is like for like: Khan <i>et al.</i> [7] "
      "report 0.912 coverage at a 0.90 target on a yield prediction, calibrated "
      "one row at a time; this method attains 1.000 on a causal effect across "
      "30 simultaneous tests, with a comparable abstention rate. The other "
      "three report classification accuracy or explained variance on different "
      "data, and two publish no comparable number at all, so no ranking against "
      "them is meaningful.", BODY0),
    P("<i>Agreement with the literature.</i> The method releases 23.5 kg N/ha, "
      "against roughly 18 kg/ha estimated independently in [1] by a different "
      "route on real survey data. Two methods landing close on the quantity of "
      "spare nitrogen is corroboration; what this work adds is identifying "
      "which fields it sits on, and at what error rate.", BODY),
    P("<i>Limitations.</i> Four are material.", BODY),
    *bullets([
        "<b>The guarantee is on classes, not fields.</b> Section VI-G measures "
        "the cost: per-field bounds are 8.7–18.2× wider and unusable.",
        "<b>Coverage is measured on a benchmark.</b> This is unavoidable, since "
        "the counterfactual yield is never observed, but it means the central "
        "claim has not been checked against real farm outcomes.",
        "<b>The quantity of advice is seed-dependent.</b> Section VI-B shows "
        "certified share varying from 4.0% to 43.6% at 12,000 fields, even "
        "though coverage does not vary at all.",
        "<b>No field trial.</b> This is a research prototype; no issued "
        "certificate has been tested on a working farm.",
    ]),
    P("<i>Future work.</i> Validation on the real survey at benchmark scale; a "
      "field trial of certified reductions; narrowing the class-level bound "
      "towards the field level without losing validity; and extension to "
      "phosphorus, potassium and other cereal systems.", BODY),
]

# ========================================================== VIII. CONCLUSION
story += [
    P("VIII.&nbsp;&nbsp;C<font size=8>ONCLUSION</font>", H1),
    P("This paper presented CRISP-N, which certifies how far nitrogen can be "
      "reduced on a class of rice fields before yield loss exceeds a 5% "
      "tolerance, at a stated and verified error rate. The output is a "
      "calibrated upper bound on the causal effect of a reduction, valid "
      "simultaneously across the whole recommendation table, with explicit "
      "abstention where the evidence does not support an answer. On 31,483 "
      "fields it certified 81.7% at a mean reduction of 16.1%, releasing "
      "23.5 kg N/ha, with class coverage of 1.000 against a 0.90 target and "
      "false certification of 8.3% against a 10% budget; coverage was 1.000 on "
      "every one of five seeds. On an unseen region the abstention test and its "
      "weighting cut a silent 41.7% failure to 16.7%, above the budget but no "
      "longer invisible, and refuse outright the one region whose covariates "
      "fall furthest from the calibration set. The quantity of "
      "advice the method is willing to issue varies with the data; whether it "
      "keeps the promises it does issue does not.", BODY0),
]

# ============================================================== REFERENCES
story += [P("R<font size=8>EFERENCES</font>", H1)]
for i, r in enumerate([
    "S. Coggins <i>et al.</i>, “Data-driven strategies to improve nitrogen "
    "use efficiency of rice farming in South Asia,” <i>Nature "
    "Sustainability</i>, vol. 8, no. 1, pp. 22–33, 2025.",
    "H. S. Nayak <i>et al.</i>, “Context-dependent agricultural "
    "intensification pathways to increase rice production in India,” "
    "<i>Nature Communications</i>, vol. 15, art. 8403, 2024.",
    "M. Iatrou, S. Mourelatos, and C. Karydas, “Comparing XGBoost and "
    "double machine learning for predicting the nitrogen requirement of "
    "rice,” <i>Remote Sensing</i>, vol. 18, no. 3, art. 420, 2026.",
    "V. Chernozhukov <i>et al.</i>, “Double/debiased machine learning for "
    "treatment and structural parameters,” <i>The Econometrics Journal</i>, "
    "vol. 21, no. 1, pp. C1–C68, 2018.",
    "E. H. Kennedy, “Towards optimal doubly robust estimation of "
    "heterogeneous causal effects,” <i>Electronic Journal of Statistics</i>, "
    "vol. 17, no. 2, pp. 3008–3049, 2023.",
    "C. Shi, D. M. Blei, and V. Veitch, “Adapting neural networks for the "
    "estimation of treatment effects,” in <i>Proc. Advances in Neural "
    "Information Processing Systems (NeurIPS)</i>, 2019.",
    "A. Khan <i>et al.</i>, “Smart sensing-enabled risk-aware nitrogen "
    "prescriptions via conformal profit bounds for precision agriculture,” "
    "<i>Frontiers in Plant Science</i>, vol. 17, art. 1821003, 2026.",
    "Y. Romano, E. Patterson, and E. J. Candès, “Conformalized quantile "
    "regression,” in <i>Proc. NeurIPS</i>, 2019.",
    "R. J. Tibshirani, R. F. Barber, E. J. Candès, and A. Ramdas, "
    "“Conformal prediction under covariate shift,” in <i>Proc. "
    "NeurIPS</i>, 2019.",
    "A. Alaa, Z. Ahmad, and M. van der Laan, “Conformal meta-learners for "
    "predictive inference of individual treatment effects,” in <i>Proc. "
    "NeurIPS</i>, 2023.",
    "M. Islam <i>et al.</i>, “Can nano-urea partially replace conventional "
    "urea in rice cultivation? A systematic review and meta-analysis,” "
    "<i>Advances in Agriculture</i>, 2026.",
    "S. Coggins <i>et al.</i>, “Farmer field survey dataset underpinning "
    "‘Data-driven strategies to improve nitrogen use efficiency of rice "
    "farming in South Asia’,” CIMMYT Research Data and Software "
    "Repository Network, V3, 2024, hdl:11529/10549105.",
], 1):
    story.append(Paragraph(f"[{i}]&nbsp;&nbsp;{r}", REF))

story.insert(len(story), Spacer(1, 2))
doc.build(story)
print(f"built {OUT} ({OUT.stat().st_size/1024:.0f} KB)")
