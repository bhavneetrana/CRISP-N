"""Build the academic project report PDF.

    python scripts/build_academic_report.py

Follows the structure of a standard M.Tech/B.Tech project report: title page,
abstract, contents, introduction, literature survey, methodology,
hyperparameters, results, conclusion, references.
"""
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    Image,
    NextPageTemplate,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "v1" / "CRISP-N_Project_Report_Academic.pdf"

INK = colors.HexColor("#111111")
GREY = colors.HexColor("#555555")
LINE = colors.HexColor("#999999")
SOFT = colors.HexColor("#f2f2f2")

ss = getSampleStyleSheet()


def S(name, **kw):
    return ParagraphStyle(name, parent=kw.pop("parent", ss["Normal"]), **kw)


BODY = S("body", fontName="Times-Roman", fontSize=11, leading=16.8,
         textColor=INK, alignment=TA_JUSTIFY, spaceAfter=9, firstLineIndent=0)
ABST = S("abst", parent=BODY, fontSize=10.5, leading=15)
H1 = S("h1", fontName="Times-Bold", fontSize=14, leading=18, textColor=INK,
       spaceBefore=16, spaceAfter=8, keepWithNext=1)
H2 = S("h2", fontName="Times-Bold", fontSize=12, leading=15.5, textColor=INK,
       spaceBefore=12, spaceAfter=5, keepWithNext=1)
H3 = S("h3", fontName="Times-Italic", fontSize=11, leading=14.5, textColor=INK,
       spaceBefore=9, spaceAfter=4, keepWithNext=1)
CEN = S("cen", parent=BODY, alignment=TA_CENTER, firstLineIndent=0)
EQ = S("eq", fontName="Times-Italic", fontSize=11, leading=16, textColor=INK,
       alignment=TA_CENTER, spaceBefore=6, spaceAfter=8)
BUL = S("bul", parent=BODY, leftIndent=16, bulletIndent=4, spaceAfter=4,
        alignment=TA_JUSTIFY)
CAP = S("cap", fontName="Times-Roman", fontSize=9.5, leading=13, textColor=INK,
        alignment=TA_CENTER, spaceBefore=2, spaceAfter=5)
FIGCAP = S("figcap", parent=CAP, spaceBefore=6, spaceAfter=12)
REF = S("ref", parent=BODY, fontSize=10, leading=14, leftIndent=16,
        bulletIndent=0, spaceAfter=6, alignment=0)
TOC = S("toc", fontName="Times-Roman", fontSize=11, leading=17, textColor=INK)

TITLE = S("title", fontName="Times-Bold", fontSize=19, leading=25,
          textColor=INK, alignment=TA_CENTER)
SUB = S("sub", fontName="Times-Roman", fontSize=12, leading=18,
        textColor=INK, alignment=TA_CENTER)
NAME = S("name", fontName="Times-Bold", fontSize=13.5, leading=19,
         textColor=INK, alignment=TA_CENTER)


def P(t, st=BODY):
    return Paragraph(t, st)


def bullets(items, st=BUL):
    return [Paragraph(f"&bull;&nbsp;&nbsp;{i}", st) for i in items]


def table(data, widths, header=True, font=9.5, pad=5.5, caption=None,
          align=None):
    cell = ParagraphStyle("c", parent=ss["Normal"], fontName="Times-Roman",
                          fontSize=font, leading=font * 1.4, textColor=INK)
    head = ParagraphStyle("ch", parent=cell, fontName="Times-Bold")
    wrapped = [[Paragraph(v, head if (header and r == 0) else cell)
                if isinstance(v, str) else v for v in row]
               for r, row in enumerate(data)]
    t = Table(wrapped, colWidths=widths, repeatRows=1 if header else 0,
              hAlign="CENTER")
    style = [
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), pad),
        ("BOTTOMPADDING", (0, 0), (-1, -1), pad),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("BOX", (0, 0), (-1, -1), 0.8, INK),
        ("INNERGRID", (0, 0), (-1, -1), 0.4, INK),
    ]
    if header:
        style.append(("LINEBELOW", (0, 0), (-1, 0), 0.8, INK))
    for r in range(1 if header else 0, len(wrapped)):
        if (r - (1 if header else 0)) % 2 == 1:
            style.append(("BACKGROUND", (0, r), (-1, r), SOFT))
    if align:
        for col, a in align.items():
            style.append(("ALIGN", (col, 0), (col, -1), a))
    t.setStyle(TableStyle(style))
    out = [Spacer(1, 10)]
    if caption:
        out.append(P(caption, CAP))        # LaTeX puts a table caption above
    out += [t, Spacer(1, 12)]
    return out


def figure(relpath, caption, width=120 * mm):
    p = ROOT / relpath
    if not p.exists():
        return []
    from PIL import Image as PILImage
    with PILImage.open(p) as im:
        w, h = im.size
    img = Image(str(p), width=width, height=width * h / w)
    img.hAlign = "CENTER"
    return [Spacer(1, 8), img, P(caption, FIGCAP)]


def number_page(canvas, doc):
    canvas.saveState()
    canvas.setFont("Times-Roman", 10)
    canvas.setFillColor(INK)
    canvas.drawCentredString(A4[0] / 2, 14 * mm, str(canvas.getPageNumber() - 1))
    canvas.restoreState()


doc = BaseDocTemplate(
    str(OUT), pagesize=A4, leftMargin=25 * mm, rightMargin=25 * mm,
    topMargin=22 * mm, bottomMargin=22 * mm,
    title="CRISP-N — Project Report", author="Bhavneet Rana",
    subject="Certified Maximum Safe Reduction of nitrogen in rice",
)
doc.addPageTemplates([
    PageTemplate(id="cover", frames=[Frame(25 * mm, 22 * mm, A4[0] - 50 * mm,
                                           A4[1] - 44 * mm)]),
    PageTemplate(id="body", frames=[Frame(25 * mm, 22 * mm, A4[0] - 50 * mm,
                                          A4[1] - 44 * mm)], onPage=number_page),
])

story = []

# ===================================================================== COVER
story += [
    Spacer(1, 14 * mm),
    P("A Conformal Certification Approach for Safe<br/>Nitrogen Reduction in Rice Cultivation",
      TITLE),
    Spacer(1, 12 * mm),
    P("A report submitted towards partial completion of the degree of", SUB),
    Spacer(1, 4 * mm),
    P("<b>Bachelor of Technology</b>", SUB),
    P("in", SUB),
    P("<b>Computer Science and Engineering</b><br/>(Artificial Intelligence and Machine Learning)", SUB),
    Spacer(1, 10 * mm),
    P("by", SUB),
    Spacer(1, 3 * mm),
    P("Bhavneet Rana", NAME),
    P("23SCSE1180215", SUB),
    Spacer(1, 5 * mm),
    P("Abhinav Kumar", NAME),
    Spacer(1, 16 * mm),
    P("School of Computing Science and Engineering", SUB),
    P("Galgotias University", SUB),
    P("Greater Noida, Uttar Pradesh, India", SUB),
    Spacer(1, 8 * mm),
    P("2026", SUB),
    NextPageTemplate("body"),
    PageBreak(),
]

# ================================================================== ABSTRACT
story += [
    P("Abstract", H1),
    P("Rice farming across South Asia applies substantially more nitrogen "
      "fertiliser than the crop can take up. The agronomic evidence for this is "
      "settled, but it has not translated into advice an individual farmer can "
      "act on, because the safe reduction varies from field to field and a "
      "farmer who cuts too far loses a season's income. Existing machine "
      "learning work fits a yield surface and reads a recommendation off it, "
      "attaching no statement of how often that recommendation is wrong.", ABST),
    P("This report presents CRISP-N (Certified Reduction with Inferential "
      "Safety Pledges for Nitrogen), a system that issues a <i>certificate</i> "
      "rather than a prediction. For each class of fields it reports the "
      "largest nitrogen reduction whose causal yield loss is bounded below a 5% "
      "tolerance at a stated confidence level, and it abstains where the data "
      "cannot support an answer. The method combines stratified dose contrasts, "
      "cross-fitted doubly-robust effect estimation, one-sided conformal "
      "calibration, and a union bound that makes the entire recommendation "
      "table valid simultaneously rather than one row at a time.", ABST),
    P("Evaluated on a semi-synthetic benchmark of 31,483 fields constructed "
      "from a published South Asian rice survey, the method certified 81.7% of "
      "fields at a mean reduction of 16.1%, releasing 23.5 kg N/ha, with class "
      "coverage of 1.000 against a 0.90 target and class false certification of "
      "8.3% against a 10% budget. Transferred to an unseen region without its "
      "abstention check the same method failed silently at a 42% false "
      "certification rate; with the check enabled it declined every field in "
      "that region. The entire evaluation is reproducible from a browser-based "
      "notebook in approximately four minutes.", ABST),
    PageBreak(),
]

# =================================================================== CONTENTS
story += [
    P("Contents", H1),
    Spacer(1, 4),
]
TOCB = S("tocb", parent=TOC, fontName="Times-Bold")
DOT = (1, 2)                      # dash pattern for the leader
for line, pg, lvl in [
    ("1&nbsp;&nbsp;&nbsp;Introduction", "3", 0),
    ("2&nbsp;&nbsp;&nbsp;Literature Survey", "3", 0),
    ("2.1&nbsp;&nbsp;Predictive Studies of Rice Nitrogen", "3", 1),
    ("2.2&nbsp;&nbsp;Causal Machine Learning for Fertiliser Response", "4", 1),
    ("2.3&nbsp;&nbsp;Uncertainty-Aware Prescription", "4", 1),
    ("2.4&nbsp;&nbsp;Motivation for the Proposed Method", "4", 1),
    ("3&nbsp;&nbsp;&nbsp;Methodology", "5", 0),
    ("3.1&nbsp;&nbsp;Preprocessing", "5", 1),
    ("3.2&nbsp;&nbsp;Dose Contrast Construction", "5", 1),
    ("3.3&nbsp;&nbsp;Doubly-Robust Effect Estimation", "6", 1),
    ("3.4&nbsp;&nbsp;Conformal Certification", "6", 1),
    ("3.5&nbsp;&nbsp;Simultaneity and Monotonicity", "7", 1),
    ("3.6&nbsp;&nbsp;Abstention under Covariate Shift", "7", 1),
    ("3.7&nbsp;&nbsp;Computational Complexity", "7", 1),
    ("3.8&nbsp;&nbsp;Algorithm Flowchart", "8", 1),
    ("4&nbsp;&nbsp;&nbsp;Hyperparameters", "9", 0),
    ("5&nbsp;&nbsp;&nbsp;Experimental Setup", "9", 0),
    ("6&nbsp;&nbsp;&nbsp;Results", "10", 0),
    ("7&nbsp;&nbsp;&nbsp;Conclusion", "12", 0),
    ("&nbsp;&nbsp;&nbsp;&nbsp;References", "12", 0),
]:
    st = TOCB if lvl == 0 else TOC
    story.append(Table(
        [[Paragraph(line, st), Paragraph(pg, st)]],
        colWidths=[148 * mm, 12 * mm], hAlign="LEFT",
        style=TableStyle([
            ("ALIGN", (1, 0), (1, 0), "RIGHT"),
            ("VALIGN", (0, 0), (-1, -1), "BOTTOM"),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ("LEFTPADDING", (0, 0), (0, 0), 0 if lvl == 0 else 10 * mm),
            ("LEFTPADDING", (1, 0), (1, 0), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ("LINEBELOW", (0, 0), (0, 0), 0.5, GREY, None, DOT),
        ])))
story.append(PageBreak())

# =============================================================== INTRODUCTION
story += [
    P("1&nbsp;&nbsp;&nbsp;Introduction", H1),
    P("Nitrogen is the input that governs rice yield, and across the "
      "Indo-Gangetic Plain it is applied in excess. Surplus nitrogen is a "
      "direct financial loss to the farmer and an environmental one to everyone "
      "downstream: what the crop does not take up leaches into groundwater or "
      "escapes as nitrous oxide. Reducing it is therefore desirable on both "
      "counts, and the aggregate scope for reduction is well documented.", BODY),
    P("The difficulty is not establishing that surplus exists but telling a "
      "particular farmer how much of it is theirs. The safe reduction on a "
      "given field depends on its soil nitrogen supply, water regime, variety, "
      "sowing date and management history, and these vary sharply between "
      "neighbouring plots. A recommendation that is right on average can "
      "destroy the harvest on a field that was already nitrogen-limited. "
      "Confronted with that asymmetry — modest savings against the loss of a "
      "season — the rational individual response is to keep over-applying.", BODY),
    P("What would change the decision is not a better yield prediction but a "
      "<i>guarantee</i>: a statement of the form “on a field of this kind, "
      "reducing nitrogen by 16% will not cost more than 5% of yield, and this "
      "statement is wrong at most 10% of the time.” This report develops a "
      "method that produces exactly such statements, and reports how often they "
      "held when checked.", BODY),
    P("The contribution is summarised as follows:", BODY),
    *bullets([
        "A certified reduction, bounding the <i>causal effect</i> of cutting "
        "nitrogen, rather than a predicted yield.",
        "A guarantee that holds simultaneously across the entire recommendation "
        "table — thirty dose-by-class combinations — rather than one row "
        "at a time.",
        "An explicit abstention mechanism that declines to answer on fields "
        "unlike anything in the training data.",
        "An honest account of the level at which the guarantee holds: on field "
        "classes, not on individual fields, with the measured cost of that "
        "distinction reported.",
    ]),
]

# =========================================================== LITERATURE SURVEY
story += [
    P("2&nbsp;&nbsp;&nbsp;Literature Survey", H1),
    P("2.1&nbsp;&nbsp;Predictive Studies of Rice Nitrogen", H2),
    P("The largest recent studies treat nitrogen recommendation as a prediction "
      "problem. Coggins et al. [1] analysed 31,483 South Asian rice fields and "
      "concluded that the region could release roughly 18 kg N/ha without "
      "compromising yield, classifying fields by nitrogen use efficiency with "
      "an out-of-bag accuracy of 82–88%. Nayak et al. [2] applied random "
      "forests with SHAP attribution to 15,876 field-year records across India, "
      "explaining between 29% and 52% of yield variation depending on the "
      "state.", BODY),
    P("Both studies are methodologically sound and their datasets are large. "
      "Both are also, by construction, predictive: a yield surface is fitted "
      "and a recommendation is read off it. Neither attaches a statement of "
      "reliability to the recommendation for any individual field or class, and "
      "neither reports how often the recommended reduction would have been "
      "harmful.", BODY),

    P("2.2&nbsp;&nbsp;Causal Machine Learning for Fertiliser Response", H2),
    P("Iatrou et al. [3] state the underlying problem precisely: machine "
      "learning on observational farm data often fails to recover the causal "
      "nitrogen response, because fertiliser application is not randomly "
      "assigned and is confounded with the very field characteristics that "
      "determine yield. They demonstrate double machine learning outperforming "
      "XGBoost at identifying nitrogen-responsive plots. Their study area, "
      "however, is a single 89.2 hectare farm, which limits what can be "
      "concluded about transfer across regions.", BODY),
    P("The underlying estimation machinery is mature. Chernozhukov et al. [4] "
      "established cross-fitting for debiased estimation of treatment "
      "parameters; Kennedy [5] gave the doubly-robust learner for heterogeneous "
      "effects used here; Shi et al. [6] introduced the shared-representation "
      "network adopted as the default nuisance model.", BODY),

    P("2.3&nbsp;&nbsp;Uncertainty-Aware Prescription", H2),
    P("Khan et al. [7] come closest to the present work. They propagate "
      "conformal yield intervals into profit bounds and abstain under high "
      "uncertainty, reporting empirical coverage of 0.912 against a 0.90 target "
      "and 0.963 against 0.95, with abstention rates of 18.4% and 27.9%. This "
      "is a genuine guarantee, and the abstention mechanism is the right "
      "instinct.", BODY),
    P("Two limitations remain. First, the intervals cover a <i>yield "
      "prediction</i>, not the <i>effect of changing nitrogen</i>; knowing what "
      "a field will yield does not say what happens if its fertiliser is "
      "reduced. Second, the guarantee is calibrated one prediction at a time. "
      "A recommendation table with thirty rows, each individually valid at 90%, "
      "is not a table that is 90% reliable as a whole.", BODY),
    P("The conformal machinery itself rests on Romano et al. [8] for quantile "
      "regression, Tibshirani et al. [9] for validity under covariate shift — "
      "which supplies the abstention rule used here — and Alaa et al. [10] "
      "for conformal inference on treatment effects.", BODY),

    P("2.4&nbsp;&nbsp;Motivation for the Proposed Method", H2),
    P("The surveys establish that surplus nitrogen exists but issue "
      "unguaranteed advice. The causal work recovers the right quantity but at "
      "small scale and without calibrated bounds. The uncertainty-aware work "
      "supplies calibrated bounds but on the wrong quantity and without a "
      "simultaneity correction. The agronomic tolerance itself comes from the "
      "substitution literature: Islam et al. [11] pooled 318 paired "
      "observations across 20 experiments and found partial nitrogen "
      "substitution cost 3.7% yield on average, with no detectable penalty "
      "where at least 75% of conventional nitrogen was retained — which is "
      "what fixes the 5% tolerance used throughout this work.", BODY),
    P("No prior work produces calibrated, simultaneously valid upper bounds on "
      "the yield loss caused by a nitrogen reduction, with explicit abstention "
      "and a tolerance grounded in the agronomic literature. That gap is what "
      "this project addresses.", BODY),
]

# ================================================================ METHODOLOGY
story += [
    P("3&nbsp;&nbsp;&nbsp;Methodology", H1),
    P("The method proceeds in six stages: preprocessing, dose contrast "
      "construction, doubly-robust effect estimation, conformal certification, "
      "simultaneity correction, and abstention. Each is described below.", BODY),

    P("3.1&nbsp;&nbsp;Preprocessing", H2),
    P("Survey columns are resolved to canonical names through an alias table, "
      "so that datasets using different field names can be read without "
      "modification. Yield is converted to tonnes per hectare where the column "
      "median indicates kilograms, transplanting dates are parsed to day of "
      "year, and records failing physiological range checks are removed: yield "
      "outside 0.2–16 t/ha, nitrogen outside 0–500 kg/ha, or missing yield, "
      "nitrogen or region.", BODY),
    P("One preprocessing decision deserves emphasis. The adjustment set "
      "explicitly excludes every column derived from the nitrogen rate "
      "(<font face='Courier' size='9'>n_rate_kg_ha</font>, split-dose columns "
      "and the stratum reference rate). Conditioning on these collapses the "
      "estimated propensity onto {0, 1}, which destroys overlap and renders the "
      "causal estimate meaningless. This exclusion is enforced in code and "
      "covered by a regression test.", BODY),

    P("3.2&nbsp;&nbsp;Dose Contrast Construction", H2),
    P("Nitrogen is applied continuously, but the quantity of interest is "
      "discrete: the effect of reducing it by a given fraction. Fields are "
      "therefore stratified by region and variety type, and within each stratum "
      "a reference rate is defined as the 60th percentile of applied nitrogen:",
      BODY),
    P("n<sub>ref</sub> = Q<sub>0.60</sub>( n<sub>i</sub> : i ∈ stratum )", EQ),
    P("For a target reduction d, two disjoint bands are formed around the "
      "reference and the reduced rate:", BODY),
    P("treated band: [ (1−w)·n<sub>ref</sub> , (1+w)·n<sub>ref</sub> ]"
      "&nbsp;&nbsp;&nbsp;&nbsp;"
      "control band: [ (1−d−w)·n<sub>ref</sub> , (1−d+w)·n<sub>ref</sub> ]", EQ),
    P("where the half-width w = min(0.10, 0.40·d) keeps the two bands "
      "separated by a margin of 0.2·d. Fields falling in neither band are "
      "excluded for that dose. A stratum contributes only if it holds at least "
      "40 fields and at least 25 in each arm.", BODY),

    P("3.3&nbsp;&nbsp;Doubly-Robust Effect Estimation", H2),
    P("Within each contrast, the conditional average treatment effect is "
      "estimated from an augmented inverse-propensity-weighted pseudo-outcome, "
      "with the outcome regression μ and propensity e fitted by five-fold "
      "cross-fitting so that no field is scored by a model that saw it:", BODY),
    P("ψ<sub>i</sub> = μ<sub>1</sub>(X<sub>i</sub>) − "
      "μ<sub>0</sub>(X<sub>i</sub>) + "
      "T<sub>i</sub>(Y<sub>i</sub> − μ<sub>1</sub>(X<sub>i</sub>)) / "
      "e(X<sub>i</sub>) − "
      "(1−T<sub>i</sub>)(Y<sub>i</sub> − μ<sub>0</sub>(X<sub>i</sub>)) / "
      "(1−e(X<sub>i</sub>))", EQ),
    P("The estimator is consistent if either the outcome model or the "
      "propensity model is correctly specified, which is what makes it "
      "preferable to either alone on observational survey data. Propensities "
      "are trimmed at 0.02 to prevent a near-zero denominator from dominating. "
      "The sign convention is that T = 1 denotes retaining full nitrogen, so a "
      "positive effect is yield <i>lost</i> by cutting.", BODY),

    P("3.4&nbsp;&nbsp;Conformal Certification", H2),
    P("The estimated effect is a point estimate and cannot by itself support a "
      "promise. A one-sided conformal upper bound is therefore calibrated on a "
      "held-out split of the pseudo-outcomes. For a field class g and dose d, "
      "the certified bound is the (1−α) empirical quantile of calibration "
      "residuals added to the class estimate:", BODY),
    P("U<sub>g,d</sub> = τ&#770;<sub>g,d</sub> + "
      "Q<sub>1−α</sub>( { ψ<sub>i</sub> − "
      "τ&#770;<sub>g,d</sub> : i ∈ calibration set } )", EQ),
    P("A dose is certified for that class only if the <i>entire</i> bound, not "
      "the point estimate, lies within the tolerance:", BODY),
    P("U<sub>g,d</sub> &nbsp;≤&nbsp; 0.05 · Y&#772;<sub>g</sub>", EQ),
    P("Field classes are obtained by distilling the estimated effect surface "
      "into a shallow decision tree, which keeps the classes interpretable and "
      "allows a field agent to read off which class a field belongs to.", BODY),

    P("3.5&nbsp;&nbsp;Simultaneity and Monotonicity", H2),
    P("A recommendation table contains one entry per dose and class — thirty "
      "in the reference configuration. Calibrating each at level α "
      "independently does not make the table valid at level α: the "
      "probability that at least one entry fails grows with the number of "
      "entries. A Bonferroni correction is therefore applied, each test being "
      "calibrated at α/m with m the number of dose-class pairs, so that the "
      "table as a whole holds at the stated confidence.", BODY),
    P("Because yield loss cannot decrease as the reduction grows, the certified "
      "set is additionally forced to be monotone by taking a running maximum "
      "along the dose ladder. The certified set for each class is therefore a "
      "prefix: if 30% is certified, every smaller reduction is too.", BODY),

    P("3.6&nbsp;&nbsp;Abstention under Covariate Shift", H2),
    P("A certificate calibrated on one population is not automatically valid on "
      "another. Following Tibshirani et al. [9], a domain classifier is "
      "cross-fitted to distinguish calibration fields from target fields, and "
      "its output is converted to importance weights. Two diagnostics gate the "
      "transfer: the classifier's AUC, and the share of weights that required "
      "clipping. Where the AUC exceeds 0.95 the populations are judged "
      "separable and the system abstains for that dose, returning no "
      "recommendation rather than an unreliable one.", BODY),

    P("3.7&nbsp;&nbsp;Computational Complexity", H2),
    P("Let N be the number of fields, D the number of doses and G the number of "
      "field classes. Contrast construction is O(N log N) through the quantile "
      "computation per stratum; nuisance fitting is the dominant cost and "
      "linear in N per fold; conformal calibration is O(N log N) per dose "
      "through the quantile; the union bound is O(DG). The overall cost is "
      "therefore", BODY),
    P("O( D · ( N log N + N·c<sub>fit</sub> ) + DG )", EQ),
    P("with c<sub>fit</sub> the per-sample cost of the nuisance learner. "
      "Inference on a trained certifier is a tree lookup and a table read, and "
      "is reported in Section 6.", BODY),

    P("3.8&nbsp;&nbsp;Algorithm Flowchart", H2),
    *figure("docs/figures/crispn_flowchart.png",
            "Figure 1: Flowchart of the proposed certification pipeline. Green "
            "stages produce the guarantee; amber marks the two points at which "
            "the method may decline to issue a recommendation.",
            width=112 * mm),
    PageBreak(),
]

# ============================================================ HYPERPARAMETERS
story += [
    P("4&nbsp;&nbsp;&nbsp;Hyperparameters", H1),
    *table([
        ["Parameter", "Value", "Role in the Algorithm", "Justification"],
        ["Agronomic tolerance", "5% of yield",
         "Largest loss a certificate may permit",
         "Islam et al. [11]: no detectable penalty above 75% conventional N"],
        ["Confidence level α", "0.10",
         "Error budget for the whole table",
         "Conventional 90% coverage target"],
        ["Dose grid", "10, 20, 25,<br/>30, 40, 50%",
         "Reductions considered",
         "Spans partial substitution to half replacement"],
        ["Reference quantile", "0.60",
         "Defines the full-N arm within a stratum",
         "A high but not extreme rate; robust to outliers"],
        ["Band half-width", "min(0.10, 0.4d)",
         "Width of each N band",
         "Keeps treated and control bands disjoint by 0.2d"],
        ["Minimum stratum size", "40 fields",
         "Stratum admitted to the contrast",
         "Below this the within-stratum quantile is unstable"],
        ["Minimum arm size", "25 fields",
         "Per-arm requirement",
         "Guards against a contrast driven by a handful of fields"],
        ["Propensity trimming", "0.02",
         "Clips extreme propensities",
         "Prevents a near-zero denominator dominating the estimate"],
        ["Cross-fitting folds", "5",
         "Nuisance estimation",
         "No field scored by a model that saw it"],
        ["Union bound tests", "30",
         "Doses × field classes",
         "Makes the entire table valid simultaneously"],
        ["Overlap AUC limit", "0.95",
         "Abstention threshold",
         "Above this the populations are separable; decline"],
    ], widths=[30 * mm, 23 * mm, 48 * mm, 59 * mm], font=8.6,
       caption="Table 1: Hyperparameters of the proposed method, with the "
               "reasoning behind each value. All are defaults in config.py."),

    P("5&nbsp;&nbsp;&nbsp;Experimental Setup", H1),
    P("<b>Dataset.</b> The headline evaluation uses a semi-synthetic benchmark "
      "of 31,483 fields, calibrated to the South Asian rice survey analysed by "
      "Coggins et al. [1], with a Mitscherlich nitrogen response and a "
      "controllable hidden-confounding parameter. The same pipeline runs on the "
      "real survey with a single flag.", BODY),
    P("<b>Why a benchmark.</b> This is a deliberate methodological choice, not "
      "a convenience. Verifying coverage requires knowing the yield a field "
      "would have produced both with and without the nitrogen reduction. A real "
      "field is observed under one treatment only; the counterfactual is "
      "unobservable in any dataset. The benchmark is therefore the only setting "
      "in which coverage and false certification can be measured at all. On "
      "real survey data the system still issues certificates and reports "
      "nitrogen released, but coverage becomes unmeasurable.", BODY),
    P("<b>Hardware and software.</b> Python with NumPy, pandas, scikit-learn, "
      "PyTorch and EconML; single machine, CPU only, no GPU. The evaluation is "
      "reproducible in approximately four minutes from a browser-based "
      "notebook requiring no local installation.", BODY),
]

# ==================================================================== RESULTS
story += [
    P("6&nbsp;&nbsp;&nbsp;Results", H1),
    P("6.1&nbsp;&nbsp;Certification and Coverage", H2),
    *table([
        ["Measure", "Value", "Target", "Interpretation"],
        ["Fields evaluated", "31,483", "—", "Benchmark size"],
        ["Fields certified", "81.7%", "—",
         "The remaining 18.3% received no recommendation"],
        ["Mean certified reduction", "16.1%", "—", "Of nitrogen applied"],
        ["Nitrogen released", "23.5 kg/ha", "—",
         "Compare 18 kg/ha reported by Coggins et al. [1]"],
        ["<b>Class coverage</b>", "<b>1.000</b>", "0.90",
         "Share of certificates whose promise held"],
        ["<b>Class false certification</b>", "<b>8.3%</b>", "≤ 10%",
         "Classes where true loss exceeded the tolerance"],
        ["Simultaneous tests", "30", "—", "All valid together"],
        ["Over-issued", "9.1%", "—", "Certified beyond the true safe cut"],
        ["Under-issued", "76.7%", "—", "Certified below it — the safe error"],
    ], widths=[40 * mm, 22 * mm, 18 * mm, 80 * mm], font=8.8,
       caption="Table 2: Certification results on the 31,483-field benchmark."),
    P("The asymmetry between over- and under-issuing is the design behaving as "
      "intended. An error in the cautious direction forgoes yield that was "
      "never at risk; an error in the other direction costs a real harvest. A "
      "method that was symmetric here would be mis-specified for the problem.",
      BODY),

    P("6.2&nbsp;&nbsp;Yield Model Accuracy", H2),
    P("The predictive yield model is reported because it is the metric the "
      "comparison literature uses. Within this system it is a denominator only: "
      "it converts an absolute bound in t/ha into a percentage of yield so that "
      "it can be compared against the tolerance. The certificates themselves "
      "never consult it.", BODY),
    *table([
        ["Metric", "Value"],
        ["R<super>2</super> (5-fold cross-validated)", "0.591"],
        ["RMSE", "0.760 t/ha"],
        ["MAE", "0.607 t/ha"],
        ["Benchmark noise floor", "≈ 0.42 t/ha"],
    ], widths=[70 * mm, 40 * mm], font=9,
       caption="Table 3: Predictive accuracy of the auxiliary yield model."),
    P("This figure must not be read as outperforming the published models. "
      "Nayak et al. [2] report 0.29–0.52 on real farmer-reported yields, which "
      "carry recall error, plot-size error and unrecorded management. A higher "
      "score on a benchmark whose noise level was chosen by the authors is not "
      "a better model.", BODY),

    P("6.3&nbsp;&nbsp;Value of the Guarantee", H2),
    P("The practical question is whether the certificate changes the decision "
      "relative to a simple rule. Measured on the same fields with the same "
      "tolerance:", BODY),
    *table([
        ["Policy", "Mean cut", "N saved", "Mean loss", "Fields harmed"],
        ["Status quo", "0.0%", "0.0 kg/ha", "0.00%", "0.0%"],
        ["Blanket 25% reduction", "25.0%", "35.1 kg/ha", "3.70%", "<b>26.4%</b>"],
        ["CRISP-N certificate", "3.8%", "5.5 kg/ha", "0.56%", "<b>0.0%</b>"],
    ], widths=[42 * mm, 22 * mm, 26 * mm, 22 * mm, 28 * mm], font=8.8,
       caption="Table 4: Policy comparison on the 12,000-field run. A blanket "
               "rule saves six times more nitrogen and harms one field in four."),

    P("6.4&nbsp;&nbsp;Transfer and Abstention", H2),
    P("Applied to an unseen region without its overlap gate, the method "
      "continued to issue confident certificates at a false certification rate "
      "of 42%, with no warning of any kind. With the gate enabled it abstained "
      "on every field in that region. A method that recognises the limits of "
      "its own evidence is more useful than one that is confident everywhere.",
      BODY),

    P("6.5&nbsp;&nbsp;Reproducibility", H2),
    *figure("docs/figures/colab_accuracy.png",
            "Figure 2: Accuracy from two runs of the same code. (a) Coverage "
            "against the 0.90 target. (b) False certification against the 10% "
            "budget. (c) Yield prediction accuracy, reported because other work "
            "reports it. The left bar in each panel is a 12,000-field run, the "
            "right a 31,483-field run.",
            width=148 * mm),
    P("The two columns differ instructively. On roughly a third of the data the "
      "method certifies 37.5% of fields rather than 81.7%, at a mean reduction "
      "of 3.8% rather than 16.1%, while coverage remains 1.000. With less "
      "evidence the conformal bounds widen, wider bounds clear the tolerance "
      "less often, and the method responds by promising less — not by "
      "becoming less reliable. A system that promised the same amount on a "
      "third of the evidence would be the defective one.", BODY),

    P("6.6&nbsp;&nbsp;Limitations", H2),
    *bullets([
        "<b>The guarantee is on classes, not individual fields.</b> "
        "Per-field conformal bounds came out 8.7–18.2 times wider and were too "
        "vague to act on. Class-level certification is what makes the numbers "
        "usable, and the weaker promise this buys is stated rather than hidden.",
        "<b>Headline coverage is measured on a benchmark.</b> This is "
        "unavoidable, for the reason given in Section 5, but it means the "
        "numbers have not been validated against real farm outcomes.",
        "<b>Unverified reduction under heavy confounding.</b> The method "
        "degrades gracefully as hidden confounding is introduced, erring in the "
        "safe direction, but no guarantee survives arbitrary unmeasured "
        "confounding.",
        "<b>Field trial outstanding.</b> The system is a research prototype. No "
        "recommendation it issues has been tested on a working farm.",
    ]),
]

# ================================================================= CONCLUSION
story += [
    P("7&nbsp;&nbsp;&nbsp;Conclusion", H1),
    P("This report presented CRISP-N, a method that certifies how far nitrogen "
      "can be reduced on a class of rice fields before yield loss exceeds a 5% "
      "tolerance, with a stated and verified error rate. The contribution is "
      "not a more accurate yield model but a different output: a calibrated "
      "upper bound on the causal effect of a reduction, valid simultaneously "
      "across the entire recommendation table, with explicit abstention where "
      "the evidence does not support an answer.", BODY),
    P("On a benchmark of 31,483 fields the method certified 81.7% of fields at "
      "a mean reduction of 16.1%, releasing 23.5 kg N/ha — consistent with "
      "the 18 kg/ha reported independently by Coggins et al. [1] — with class "
      "coverage of 1.000 against a 0.90 target and false certification of 8.3% "
      "against a 10% budget. Against the nearest comparable published method, "
      "which reports 0.912 coverage at the same target on a yield prediction, "
      "the present method attains 1.000 on a causal effect across thirty "
      "simultaneous tests.", BODY),
    P("Future work falls into three parts: validation on real survey data at "
      "the scale of the benchmark; a field trial to test whether certified "
      "reductions hold on working farms; and narrowing the class-level bound "
      "towards the field level without losing the guarantee.", BODY),

    P("References", H1),
]
for i, r in enumerate([
    "S. Coggins, A. J. McDonald, J. V. Silva et al., “Data-driven strategies "
    "to improve nitrogen use efficiency of rice farming in South Asia,” "
    "<i>Nature Sustainability</i>, vol. 8, no. 1, pp. 22–33, 2025.",
    "H. S. Nayak, A. J. McDonald, V. Kumar et al., “Context-dependent "
    "agricultural intensification pathways to increase rice production in "
    "India,” <i>Nature Communications</i>, vol. 15, art. 8403, 2024.",
    "M. Iatrou, S. Mourelatos, and C. Karydas, “Comparing XGBoost and Double "
    "Machine Learning for Predicting the Nitrogen Requirement of Rice,” "
    "<i>Remote Sensing</i>, vol. 18, no. 3, art. 420, 2026.",
    "V. Chernozhukov, D. Chetverikov, M. Demirer et al., “Double/debiased "
    "machine learning for treatment and structural parameters,” "
    "<i>The Econometrics Journal</i>, vol. 21, no. 1, pp. C1–C68, 2018.",
    "E. H. Kennedy, “Towards optimal doubly robust estimation of "
    "heterogeneous causal effects,” <i>Electronic Journal of Statistics</i>, "
    "vol. 17, no. 2, pp. 3008–3049, 2023.",
    "C. Shi, D. M. Blei, and V. Veitch, “Adapting Neural Networks for the "
    "Estimation of Treatment Effects,” in <i>Advances in Neural Information "
    "Processing Systems (NeurIPS)</i>, 2019.",
    "A. Khan, M. Junaid, S. Iqbal et al., “Smart sensing-enabled risk-aware "
    "nitrogen prescriptions via conformal profit bounds for precision "
    "agriculture,” <i>Frontiers in Plant Science</i>, vol. 17, art. 1821003, "
    "2026.",
    "Y. Romano, E. Patterson, and E. J. Candès, “Conformalized Quantile "
    "Regression,” in <i>Advances in Neural Information Processing Systems "
    "(NeurIPS)</i>, 2019.",
    "R. J. Tibshirani, R. F. Barber, E. J. Candès, and A. Ramdas, "
    "“Conformal Prediction Under Covariate Shift,” in <i>Advances in Neural "
    "Information Processing Systems (NeurIPS)</i>, 2019.",
    "A. Alaa, Z. Ahmad, and M. van der Laan, “Conformal Meta-learners for "
    "Predictive Inference of Individual Treatment Effects,” in <i>Advances in "
    "Neural Information Processing Systems (NeurIPS)</i>, 2023.",
    "M. Islam, M. Milu, M. Islam et al., “Can Nano-Urea Partially Replace "
    "Conventional Urea in Rice Cultivation? A Systematic Review and "
    "Meta-Analysis,” <i>Advances in Agriculture</i>, 2026.",
], 1):
    story.append(Paragraph(f"[{i}]&nbsp;&nbsp;{r}", REF))

doc.build(story)
print(f"built {OUT} ({OUT.stat().st_size/1024:.0f} KB)")
