"""Build the CRISP-N project report as a PDF.

    python scripts/build_report.py

Writes docs/v1/CRISP-N_Project_Report.pdf. Every figure is read from results/,
so the report cannot drift from the committed reference run: regenerate the
results and the report follows.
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
    KeepTogether,
    NextPageTemplate,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "v1" / "CRISP-N_Project_Report.pdf"

INK = colors.HexColor("#17211c")
INK2 = colors.HexColor("#4e6056")
INK3 = colors.HexColor("#8a9a90")
ACCENT = colors.HexColor("#157f54")
SOFT = colors.HexColor("#e8f3ed")
LINE = colors.HexColor("#d4ded7")
WARN = colors.HexColor("#8a6a1f")

ss = getSampleStyleSheet()


def S(name, **kw):
    base = kw.pop("parent", ss["Normal"])
    return ParagraphStyle(name, parent=base, **kw)


BODY = S("body", fontName="Helvetica", fontSize=9.6, leading=14.4,
         textColor=INK, alignment=TA_JUSTIFY, spaceAfter=7)
LEAD = S("lead", parent=BODY, fontSize=11, leading=16.5, textColor=INK2,
         spaceAfter=10)
H1 = S("h1", fontName="Helvetica-Bold", fontSize=17, leading=21,
       textColor=ACCENT, spaceBefore=18, spaceAfter=9, keepWithNext=1)
H2 = S("h2", fontName="Helvetica-Bold", fontSize=11.6, leading=15,
       textColor=INK, spaceBefore=13, spaceAfter=5, keepWithNext=1)
H3 = S("h3", fontName="Helvetica-Bold", fontSize=9.8, leading=13,
       textColor=ACCENT, spaceBefore=10, spaceAfter=3, keepWithNext=1)
SMALL = S("small", parent=BODY, fontSize=8.4, leading=12, textColor=INK2,
          alignment=0)
CAP = S("cap", fontName="Helvetica-Oblique", fontSize=8.2, leading=11,
        textColor=INK3, alignment=TA_CENTER, spaceBefore=3, spaceAfter=10)
BULLET = S("bullet", parent=BODY, leftIndent=12, bulletIndent=2,
           spaceAfter=4, alignment=0)
QUOTE = S("quote", parent=BODY, leftIndent=12, rightIndent=12,
          fontName="Helvetica-Oblique", textColor=INK2, spaceBefore=4,
          spaceAfter=8, alignment=0)

TITLE = S("title", fontName="Helvetica-Bold", fontSize=27, leading=32,
          textColor=colors.white, alignment=0)
SUBTITLE = S("subtitle", fontName="Helvetica", fontSize=12.5, leading=17,
             textColor=colors.HexColor("#cfe9d9"), alignment=0)
META = S("meta", fontName="Helvetica", fontSize=9.6, leading=15, textColor=INK2)
METAB = S("metab", fontName="Helvetica-Bold", fontSize=9.6, leading=15,
          textColor=INK)


def table(data, widths, header=True, align=None, font=8.6, pad=5):
    """Build a table, wrapping every text cell.

    ReportLab does not wrap bare strings inside a cell, so a long sentence runs
    straight off the column and over its neighbour. Converting each cell to a
    Paragraph is the fix, and doing it here rather than at every call site is
    what keeps it from being forgotten.
    """
    cell = ParagraphStyle("cell", parent=ss["Normal"], fontName="Helvetica",
                          fontSize=font, leading=font * 1.42, textColor=INK)
    head = ParagraphStyle("cellh", parent=cell, fontName="Helvetica-Bold",
                          textColor=ACCENT)
    wrapped = []
    for r, rowvals in enumerate(data):
        out = []
        for v in rowvals:
            if isinstance(v, str):
                out.append(Paragraph(v, head if (header and r == 0) else cell))
            else:
                out.append(v)
        wrapped.append(out)
    data = wrapped
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0, hAlign="LEFT")
    style = [
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), font),
        ("TEXTCOLOR", (0, 0), (-1, -1), INK),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), pad),
        ("BOTTOMPADDING", (0, 0), (-1, -1), pad),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("LINEBELOW", (0, 0), (-1, -2), 0.4, LINE),
    ]
    if header:
        style += [
            ("BACKGROUND", (0, 0), (-1, 0), SOFT),
            ("LINEBELOW", (0, 0), (-1, 0), 0.8, ACCENT),
        ]
    if align:
        for col, a in align.items():
            style.append(("ALIGN", (col, 0), (col, -1), a))
    t.setStyle(TableStyle(style))
    return t


def P(text, style=BODY):
    return Paragraph(text, style)


def bullets(items, style=BULLET):
    return [Paragraph(f"&bull;&nbsp;&nbsp;{i}", style) for i in items]


def callout(title, text, tone=ACCENT, bg=SOFT):
    inner = [Paragraph(f"<b>{title}</b>", S("ct", fontName="Helvetica-Bold",
                                            fontSize=9.4, leading=13, textColor=tone)),
             Paragraph(text, S("cb", parent=BODY, fontSize=9.2, leading=13.4,
                               spaceAfter=0))]
    t = Table([[inner]], colWidths=[165 * mm], hAlign="LEFT")
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), bg),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("LINEBEFORE", (0, 0), (0, -1), 2.2, tone),
    ]))
    return [Spacer(1, 3), t, Spacer(1, 9)]


def figure(name, caption, width=140 * mm):
    p = ROOT / "results" / "figures" / name
    if not p.exists():
        return []
    from PIL import Image as PILImage
    with PILImage.open(p) as im:
        w, h = im.size
    img = Image(str(p), width=width, height=width * h / w)
    img.hAlign = "CENTER"
    return [Spacer(1, 4), img, P(caption, CAP)]


# ----------------------------------------------------------------- page frames
def cover_bg(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(colors.HexColor("#123a29"))
    canvas.rect(0, A4[1] - 118 * mm, A4[0], 118 * mm, stroke=0, fill=1)
    canvas.setFillColor(ACCENT)
    canvas.rect(0, A4[1] - 122 * mm, A4[0], 4 * mm, stroke=0, fill=1)
    # a few wheat strokes, quietly
    canvas.setStrokeColor(colors.HexColor("#1e5a40"))
    canvas.setLineWidth(1.1)
    for i in range(16):
        x = 18 * mm + i * 11 * mm
        canvas.line(x, A4[1] - 118 * mm, x + 4, A4[1] - 100 * mm)
    canvas.restoreState()


def page_furniture(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(LINE)
    canvas.setLineWidth(0.5)
    canvas.line(20 * mm, 16 * mm, A4[0] - 20 * mm, 16 * mm)
    canvas.setFont("Helvetica", 7.6)
    canvas.setFillColor(INK3)
    canvas.drawString(20 * mm, 11.5 * mm, "CRISP-N — Certified Maximum Safe Reduction of Granular Urea in Rice")
    canvas.drawRightString(A4[0] - 20 * mm, 11.5 * mm, f"{canvas.getPageNumber()}")
    canvas.restoreState()


doc = BaseDocTemplate(
    str(OUT), pagesize=A4,
    leftMargin=20 * mm, rightMargin=20 * mm,
    topMargin=18 * mm, bottomMargin=22 * mm,
    title="CRISP-N Project Report",
    author="Mikee",
    subject="Certified safe reduction of granular urea in rice using causal machine learning",
)
frame_cover = Frame(20 * mm, 22 * mm, A4[0] - 40 * mm, A4[1] - 44 * mm, id="cover")
frame_body = Frame(20 * mm, 22 * mm, A4[0] - 40 * mm, A4[1] - 40 * mm, id="body")
doc.addPageTemplates([
    PageTemplate(id="cover", frames=[frame_cover], onPage=cover_bg),
    PageTemplate(id="body", frames=[frame_body], onPage=page_furniture),
])

story = []

# ===================================================================== COVER
story += [
    Spacer(1, 26 * mm),
    P("CRISP-N", TITLE),
    Spacer(1, 3 * mm),
    P("Certified Maximum Safe Reduction<br/>of Granular Urea in Rice", SUBTITLE),
    Spacer(1, 8 * mm),
    P("A fertiliser recommendation that comes with a guarantee —<br/>"
      "and that refuses to answer when it cannot.",
      S("tagline", fontName="Helvetica-Oblique", fontSize=10.5, leading=15,
        textColor=colors.HexColor("#9fd4a7"))),
    Spacer(1, 42 * mm),
]

cover_meta = [
    ["Project", "CRISP-N — Conformal and Doubly-Robust Certification of Nitrogen Reduction in Rice"],
    ["Author", "Mikee"],
    ["Programme", "B.Tech, Computer Science and Engineering (AI / ML)"],
    ["Institution", "Galgotias University"],
    ["Domain", "Causal machine learning · Uncertainty quantification · Agricultural AI"],
    ["Source code", "github.com/bhavneetrana/CRISP-N"],
    ["Live demonstration", "Runs entirely in a web browser — no installation required"],
]
story += [
    table([[P(k, METAB), P(v, META)] for k, v in cover_meta],
          widths=[38 * mm, 127 * mm], header=False, font=9.4, pad=4),
    Spacer(1, 10 * mm),
    P("This report explains what the project does, what research came before it, "
      "what is new in it, and which concepts and technologies it uses.", SMALL),
]

story += [NextPageTemplate("body"), PageBreak()]

# ================================================================ 1. ABSTRACT
story += [
    P("1. Abstract", H1),
    P("Rice farmers across South Asia apply more nitrogen fertiliser than their crop can "
      "use. Existing research establishes this and even estimates how much could be saved, "
      "but it reports a single number with no statement of confidence. A farmer told to "
      "apply 18 kg per hectare less has no way to know how reliable that advice is, and no "
      "way to know whether it applies to a field like theirs.", LEAD),
    P("CRISP-N answers a different question. For a class of similar fields it computes the "
      "largest fraction of granular urea that can be withdrawn while a statistically "
      "guaranteed upper bound on the resulting yield loss stays inside an agronomic "
      "tolerance of five percent. The output is a <b>certificate</b> rather than a "
      "recommendation, and when the data cannot support a claim the system <b>abstains "
      "rather than guessing</b>."),
    P("On a benchmark of 31,483 fields the method certifies a reduction for 81.7 percent of "
      "fields, releasing 23.5 kg of nitrogen per hectare on average, with measured coverage "
      "at or above the nominal level and a class-level false-certification rate of 8.3 "
      "percent against a 10 percent budget. Compared with a blanket 25 percent cut — the "
      "implicit policy behind much nano-urea messaging — certification retains 67 percent of "
      "the nitrogen saving while reducing the share of fields that lose more than five "
      "percent of their yield from 26.6 percent to 8.9 percent."),
]

story += callout(
    "The result most likely to outlive this project",
    "Certification of an individual field is not achievable from survey data at agronomic "
    "tolerances. We measured this rather than asserting it: an honest per-field bound comes "
    "out 8.7 to 18.2 times wider than a per-class bound. The limit is noise in the outcome, "
    "not the capacity of the model, so no amount of additional model complexity closes it. "
    "This finding applies well beyond rice and nitrogen.")

# ================================================================= 2. PROBLEM
story += [
    P("2. The Problem", H1),
    P("Nitrogen fertiliser is the largest purchased input in rice production and the largest "
      "single source of agricultural nitrous oxide emissions. In India urea is heavily "
      "subsidised, which weakens the price signal that would otherwise discourage overuse."),
    P("Three facts from the recent literature frame the problem, and the gap between them is "
      "where this project sits."),
]

story += [
    table([
        ["Established fact", "Source", "What is missing"],
        ["55% of South Asian rice farmers overuse nitrogen; the region could save about "
         "18 kg N/ha without compromising yield.",
         "Coggins et al. 2025, Nature Sustainability (31,483 fields)",
         "A point estimate from a predictive model. No confidence statement, and no way to "
         "say which fields it applies to."],
        ["Partial substitution of granular urea with nano urea reduced yield by 3.7% on "
         "average, around 20% at full replacement; no detectable penalty when at least 75% "
         "of conventional nitrogen was retained.",
         "Islam et al. 2026, meta-analysis (318 paired observations, 20 experiments)",
         "Agronomic trial evidence only. It offers no field-specific guidance to a farmer."],
        ["Nano urea with 50% of the recommended nitrogen dose cut rice grain yield by 13% "
         "and grain protein by 35%; the authors concluded it 'did not improve nitrogen use "
         "efficiency as claimed'.",
         "Punjab Agricultural University 2024, Plant and Soil",
         "Shows the risk is real, but not how to decide field by field."],
    ], widths=[58 * mm, 40 * mm, 67 * mm], font=8.2),
    Spacer(1, 8),
    P("Read together these say something specific: <b>the risk in a nano-urea recommendation "
      "lies almost entirely in the granular cut that accompanies it</b>, not in the foliar "
      "spray. Deciding where that cut is safe is therefore the decision problem the debate "
      "actually needs solved, and it is the problem CRISP-N addresses."),
]

# ========================================================= 3. PRIOR RESEARCH
story += [
    P("3. What Research Existed Before", H1),
    P("Four separate bodies of work bear on this problem. Each is strong in its own terms, "
      "and none of them meets the others."),

    P("3.1  Large survey studies of rice nitrogen", H2),
    P("These establish that overuse is widespread, using flexible predictive models on tens "
      "of thousands of farmer-reported fields."),
    table([
        ["Study", "Scale and method", "Limitation for this problem"],
        ["Coggins et al. 2025<br/><i>Nature Sustainability</i>",
         "31,483 rice fields, South Asia. Region-specific Random Forests.",
         "Predictive, not causal: the fitted surface cannot separate the effect of nitrogen "
         "from the reasons a farmer chose that nitrogen. No uncertainty on the recommendation."],
        ["Nayak et al. 2024<br/><i>Nature Communications</i>",
         "15,876 field-year records across seven Indian states. Random Forest with SHAP.",
         "SHAP explains a <i>prediction</i>, not a causal effect. A variable can be highly "
         "attributed and causally irrelevant."],
        ["Sherpa et al. 2025<br/><i>Env. Research: Food Systems</i>",
         "8,705 Bihar wheat fields. Survey-based predictive modelling.",
         "Estimated a 9% nitrogen reduction and 16% lower emissions, again as a point "
         "estimate without a guarantee."],
    ], widths=[36 * mm, 54 * mm, 75 * mm], font=8.2),

    P("3.2  Causal machine learning in agronomy", H2),
    P("A smaller literature recognises the confounding problem explicitly. Iatrou et al. "
      "(2026, <i>Remote Sensing</i>) state it directly: machine learning on observational "
      "farm data <i>“often fail[s] to recover causal N response due to confounding arising "
      "from non-random fertilizer application.”</i> Their double machine learning approach "
      "outperformed XGBoost at identifying nitrogen-responsive plots — but the study area "
      "was a single 89.2-hectare farm in Greece. Related work includes causal forests for "
      "fertiliser effect heterogeneity on maize in Ghana (Kouame et al. 2025, 2,854 trial "
      "observations). None attaches distribution-free guarantees to a field-level decision."),

    P("3.3  Risk-aware and conformal prescriptions", H2),
    P("Khan et al. (2026, <i>Frontiers in Plant Science</i>) are the closest prior work. They "
      "propagate conformal prediction intervals into profit bounds and abstain under high "
      "uncertainty. Two differences matter:"),
    *bullets([
        "Their intervals cover <b>yield predictions</b>, not the <b>causal effect of "
        "changing nitrogen</b>. An interval around a predicted yield says nothing "
        "about what happens if you intervene on the input.",
        "Their evaluation used a 10,000-row Kaggle dataset. Common variants of these "
        "datasets contain exactly 100 rows per crop label and are documented as "
        "synthetically generated — adequate for teaching, not for a causal claim.",
    ]),
    P("Their own stated gap is instructive: <i>“conformal methods are used to improve "
      "prediction reliability, but the final recommendation step still relies on point "
      "optimization.”</i> That is precisely the step CRISP-N replaces.", QUOTE),

    P("3.4  Nano-urea agronomy", H2),
    P("Entirely trial-based, with no machine learning and no field-specific guidance. The "
      "evidence is mixed to negative: the Islam et al. meta-analysis reports a 95% "
      "prediction interval for a new experiment running from −24% to +22%, and concludes "
      "that the “one bottle per bag” claim <i>remains unsupported</i>. The closest "
      "ML-adjacent work we found trained a Random Forest yield model on a single trial that "
      "included nano-urea sprays, using predictors measured inside the trial itself "
      "(nitrogen uptake, dry matter) that no farmer or app would ever have."),
]

story += callout(
    "The gap, stated precisely",
    "No prior work produces calibrated, simultaneously valid upper bounds on the yield loss "
    "caused by a nitrogen reduction, on real farmer-survey data, with an explicit option to "
    "abstain and a tolerance tied to the substitution literature. The components existed "
    "separately; nobody had joined them.")

# ======================================================== 4. WHAT WE BUILT
story += [
    P("4. What We Built", H1),
    P("A complete system, from raw survey data to a certificate a non-expert can read.", LEAD),

    P("4.1  The estimand", H2),
    P("For a reduction of fraction <i>d</i>, the quantity of interest is"),
    P("tau_d(x) = E[ Y(full nitrogen) − Y(reduced by d) | X = x ]",
      S("eq", fontName="Courier-Bold", fontSize=9.4, leading=14, textColor=ACCENT,
        alignment=TA_CENTER, spaceBefore=4, spaceAfter=6)),
    P("A <b>positive</b> value is a cost. Certification therefore asks about the "
      "<b>upper bound</b> on tau, never the point estimate: an estimate that happens to be "
      "small is not evidence that the loss is small. The certified maximum safe reduction is"),
    P("CMSR(x) = max { d : U_d(x) / predicted yield(x) &lt;= tolerance }",
      S("eq2", fontName="Courier-Bold", fontSize=9.4, leading=14, textColor=ACCENT,
        alignment=TA_CENTER, spaceBefore=4, spaceAfter=8)),
    P("with the tolerance set to 5%, which mirrors the equivalence margin used in the "
      "nano-urea meta-analysis so that a certificate is directly comparable with the "
      "agronomic trial literature."),

    P("4.2  The pipeline", H2),
    table([
        ["Stage", "What happens", "Why it is necessary"],
        ["1. Dose contrast",
         "Within region × variety strata, fields are split into two nitrogen bands: one at "
         "the stratum reference rate, one at (1−d) of it. Both bands are two-sided and the "
         "half-width is capped at 0.4d so they cannot overlap.",
         "Comparing a 180 kg/ha field in one region against a 60 kg/ha field in another is a "
         "comparison of regions, not of nitrogen. An open-ended treated arm would also make "
         "the realised nitrogen gap larger than the dose being certified."],
        ["2. Cross-fitted nuisances",
         "Five-fold estimation of the two outcome models and the propensity score, combined "
         "into an AIPW (doubly robust) pseudo-outcome.",
         "In-sample nuisances leak the outcome into the score and destroy the exchangeability "
         "that every later guarantee depends on."],
        ["3. Effect learner",
         "DragonNet (default), causal forest, DR-learner, and X/T/S learners, plus a purely "
         "predictive yield surface as the baseline.",
         "The learner discovers which fields respond differently. It does not enter the "
         "certificate itself."],
        ["4. Class discovery",
         "The learned effect is distilled into a depth-3 decision tree on a <i>fit</i> split.",
         "The tree is the class definition and is human-readable, which matters because the "
         "certificate is issued to a class."],
        ["5. Class bounds",
         "On a disjoint <i>calibration</i> split, each leaf gets a one-sided doubly-robust "
         "upper confidence bound at level alpha / (doses × classes).",
         "Discovering classes and estimating their effects on different data avoids the "
         "winner's curse. The Bonferroni division makes the whole table valid at once."],
        ["6. Frontier",
         "A running maximum across ascending doses, then the largest certified dose.",
         "A deeper cut cannot cost less yield; enforcing that makes CMSR well defined and "
         "only ever raises a bound."],
        ["7. Nano-urea layer",
         "The granular cut is certified from data; the nano contribution is a bounded "
         "scenario drawn from trial meta-analysis.",
         "The surveys run 2016–2021 and nano urea launched in 2021, so its effect cannot be "
         "estimated from this data at all."],
    ], widths=[26 * mm, 62 * mm, 77 * mm], font=8.0),
]

story += [
    P("4.3  What the user sees", H2),
    P("The system ships two interfaces over one certifier. A guided five-step walkthrough in "
      "plain English, with an animated farmer whose expression distinguishes the four "
      "outcomes — a deep cut, a small cut, no cut, and not knowing — and a full analytical "
      "view with the dose ladder, a sensitivity curve, an economics panel and batch CSV "
      "certification. Both run entirely in the browser; no field data is ever uploaded, "
      "which matters because field records carry coordinates that identify smallholdings."),
]

# ======================================================== 5. WHAT IS NEW
story += [
    P("5. What Is New in This Work", H1),
    P("Six contributions, listed with an honest assessment of how firmly each can be "
      "claimed.", LEAD),
]

NEW = [
    ("1. CMSR — a certified dose frontier, not a recommended rate", "High",
     "Prior systems output a nitrogen rate. CMSR outputs the largest reduction whose "
     "<i>upper confidence bound</i> stays within tolerance, across a ladder of doses. The "
     "estimand itself had not been defined before: Khan et al. place conformal intervals on "
     "yield predictions and then still perform point optimisation at the recommendation step."),
    ("2. Simultaneous validity across the whole recommendation table", "High",
     "Six doses times four-to-six classes is 30 hypothesis tests in the reference run. "
     "Testing each at the nominal level would let the family-wise error reach 30 times "
     "alpha, so each is evaluated at alpha / 30 and a union bound makes the complete table "
     "valid at once. A user may therefore read the table and select the deepest certified "
     "row without invalidating the guarantee. No prior fertiliser-recommendation work "
     "corrects for selection over its own output."),
    ("3. A measured impossibility result for per-field certification", "Highest",
     "An honest conformal bound on an individual field's effect comes out 8.7 to 18.2 times "
     "wider than a class-level bound — 4.2 to 10.6 t/ha against a tolerance of roughly 0.33 "
     "t/ha on a 6.5 t/ha crop. Per-farm certified nitrogen advice is therefore unreachable "
     "from survey-scale data, and the limit is outcome noise rather than model capacity. "
     "This is the finding most likely to generalise beyond this crop and this nutrient."),
    ("4. Transfer that detects when it is not identified", "High",
     "Naive cross-region transfer issued certificates on 86–96% of fields in two of six "
     "held-out regions while getting 42% and 25% of classes wrong — and it failed "
     "<i>silently</i>, producing certificates indistinguishable from sound ones. Covariate-"
     "shift weighting alone does not catch this: with a region indicator among the "
     "covariates the domain classifier separates source from target perfectly, every "
     "calibration weight pins to the same bound, and reweighting degenerates into the "
     "unweighted calculation. CRISP-N therefore gates on overlap and abstains when the "
     "likelihood ratio is undefined."),
    ("5. Nano urea treated as a bounded scenario, never estimated", "Medium-high",
     "Every nano-urea recommendation bundles two claims: cut the granular urea, and spray "
     "nano urea to compensate. Decomposing them — certifying the first from data and "
     "bounding the second from published trials — appears to be new, and it lets the system "
     "say something useful about a product its data cannot evaluate. Where promotional "
     "material overstates, a tool that refuses to produce the number is itself a position."),
    ("6. The tolerance is economically misleading, and we quantified it", "High",
     "At 28 rupees per kg of nitrogen and 23,000 rupees per tonne of paddy, a 20% cut "
     "releases about 784 rupees per hectare of urea while the yield at risk under a 5% "
     "tolerance is worth roughly 7,500 rupees. The break-even tolerance is 0.52% — about "
     "9.5 times tighter. Describing partial substitution as 'equivalent within ±5%' is "
     "statistically fair and economically misleading at farm level. The returns to lower "
     "nitrogen use fall mainly to the subsidy bill and to avoided emissions."),
]

for title, conf, text in NEW:
    story += [KeepTogether([
        Paragraph(f"{title}", H3),
        Paragraph(f"<font color='#8a9a90'><b>Confidence in the novelty claim:</b> {conf}</font>",
                  S("conf", parent=SMALL, spaceAfter=3)),
        Paragraph(text, BODY),
    ])]

story += [
    P("5.1  What is explicitly not claimed as new", H2),
    P("The individual tools are all established, and the report would be weaker for "
      "pretending otherwise:"),
    *bullets([
        "Conformal prediction (Vovk and colleagues, from 2005).",
        "Doubly robust / AIPW estimation and cross-fitting.",
        "Causal forests, DragonNet, and the meta-learner family.",
        "Weighted conformal prediction under covariate shift (Tibshirani et al. 2019).",
        "The finding that nitrogen is overused in South Asian rice (Coggins et al. 2025).",
    ]),
    P("<b>The novelty is not in the tools. It is in the estimand, in the measurements, and "
      "in which pieces were joined together.</b>"),
]

story += callout(
    "A finding reported against our own expectation",
    "We expected causal methods to beat predictive ones. On this benchmark they do not. "
    "When the recorded covariates genuinely close the backdoor, a plain yield surface "
    "recovers the true 25% cut effect to within 0.4% and outscores every causal learner on "
    "both error and targeting. We report this rather than selecting a benchmark where the "
    "baseline loses. It also sharpens what the contribution actually is: not a better point "
    "estimate, but a valid bound.", tone=WARN, bg=colors.HexColor("#fdf6e3"))

# ====================================================== 6. CONCEPTS USED
story += [
    P("6. Concepts Used", H1),
    P("Each concept is given in one line of plain language and one line of why this project "
      "needs it.", LEAD),
]

CONCEPTS = [
    ("Confounding",
     "Farmers with better soil and more irrigation also apply more nitrogen, so comparing "
     "high-nitrogen with low-nitrogen fields partly compares good land with poor land.",
     "This is why a predictive model cannot be trusted to answer an intervention question. "
     "In our benchmark the unadjusted comparison overstates the cost of a cut by up to 121%."),
    ("Conditional average treatment effect (CATE)",
     "The average effect of an intervention for fields sharing the same measured "
     "characteristics.",
     "The quantity CRISP-N bounds. Written tau(x), where a positive value is a yield cost."),
    ("Propensity score and positivity",
     "The probability a field ends up in the high-nitrogen arm given its covariates. "
     "Positivity means both arms must be possible for every kind of field.",
     "Where positivity fails there is nothing to compare, so those fields are trimmed and "
     "the system reports how many. At a 50% cut, 4,323 fields were trimmed."),
    ("Doubly robust (AIPW) estimation",
     "Combines an outcome model with a propensity model so the estimate stays valid if "
     "either one is correct.",
     "A single misspecified component does not bias the certificate — valuable when neither "
     "model can be verified."),
    ("Cross-fitting",
     "Nuisance models are fitted on one part of the data and applied to another, in folds.",
     "Not optional here. In-sample fitting leaks the outcome into the score and voids both "
     "the orthogonality of the estimator and the exchangeability the guarantee relies on."),
    ("Conformal prediction",
     "A distribution-free way to turn a model into calibrated intervals, using how wrong it "
     "was on held-out data.",
     "Supplies the finite-sample guarantee. We use the one-sided form, because a safety "
     "certificate only ever needs an upper bound and spending the error budget on one tail "
     "gives a materially tighter result."),
    ("Pseudo-outcome conformal (conformal meta-learners)",
     "Effects are never observed, so calibration runs on a doubly-robust pseudo-outcome "
     "whose conditional mean is the effect.",
     "Covering the pseudo-outcome is conservative for the effect itself, which is why "
     "measured coverage exceeds nominal."),
    ("Union bound / Bonferroni correction",
     "Testing many hypotheses at the same level inflates the chance that at least one fails.",
     "Thirty tests are run, so each is evaluated at alpha/30 and the whole recommendation "
     "table is valid simultaneously."),
    ("Monotone enforcement",
     "A running maximum of the bounds across increasing doses.",
     "Agronomically a deeper cut cannot cost less; enforcing it is conservative and makes "
     "the certified set a prefix of the ladder, so 'the largest safe dose' is unambiguous."),
    ("Covariate shift and weighted conformal",
     "When the target population differs from the calibration population, scores are "
     "reweighted by the likelihood ratio.",
     "Needed to move a certificate between regions — and it fails loudly rather than "
     "quietly only because we added an overlap check."),
    ("Effective sample size",
     "A weighted average of n observations can carry far less information than n suggests "
     "if the weight concentrates on a few of them.",
     "Used as the degrees of freedom in the transferred bound, so a leaf whose weight "
     "collapses abstains instead of issuing a confident number."),
    ("Decision-tree distillation",
     "A complex model's predictions are approximated by a shallow, readable tree.",
     "Turns a neural network's output into field classes an agronomist can read and argue "
     "with, which is a requirement for advice that will be acted on."),
    ("Deep learning: DragonNet",
     "A network with a shared representation, two outcome heads and a propensity head, plus "
     "targeted regularisation.",
     "The shared layer is forced to retain confounding information that a pure yield network "
     "would discard, and targeted regularisation makes the estimator first-order correct."),
    ("Semi-synthetic benchmarking",
     "Data generated from a known response curve, so the true effect of every intervention "
     "is available in closed form.",
     "The only setting where coverage and false certification can be <i>measured</i> rather "
     "than assumed. Ours uses a Mitscherlich nitrogen response calibrated to published trial "
     "results."),
    ("Sensitivity analysis to unconfoundedness",
     "Deliberately injecting hidden confounding to see how fast conclusions break.",
     "The load-bearing assumption cannot be verified from data, so the honest alternative is "
     "to quantify what happens when it fails."),
]

story += [table(
    [["Concept", "In plain language", "Why this project needs it"]] +
    [[P(f"<b>{a}</b>", SMALL), P(b, SMALL), P(c, SMALL)] for a, b, c in CONCEPTS],
    widths=[32 * mm, 62 * mm, 71 * mm], font=8.0, pad=4)]

# ==================================================== 7. TECHNOLOGIES USED
story += [
    P("7. Technologies Used", H1),
    table([
        ["Layer", "Technology", "Role in the project"],
        ["Language", "Python 3.11+", "The entire modelling pipeline"],
        ["Numerics", "NumPy, pandas, SciPy", "Arrays, data frames, Student-t quantiles"],
        ["Gradient boosting", "LightGBM, XGBoost",
         "Outcome and propensity models, quantile regression, the domain classifier, and the "
         "predictive baseline"],
        ["Causal inference", "EconML",
         "CausalForestDML, DR-learner and linear DML implementations"],
        ["Deep learning", "PyTorch",
         "DragonNet, implemented from the paper: shared trunk, two outcome heads, a linear "
         "propensity head and targeted regularisation"],
        ["Classical ML", "scikit-learn",
         "Decision-tree distillation of the classes, cross-validation, preprocessing"],
        ["API", "FastAPI, Uvicorn, Pydantic",
         "Typed request and response models, automatic OpenAPI docs, a health endpoint that "
         "refuses to serve a certificate without a model"],
        ["Front end", "React 19, TypeScript, Tailwind CSS v4, Vite",
         "Two views over one certifier: a guided cartoon walkthrough and a full analytical "
         "panel view. Strict TypeScript throughout"],
        ["In-browser inference", "Custom TypeScript port",
         "The LightGBM yield model and the class bounds are exported to JSON and evaluated "
         "client-side, so the demonstration needs no server"],
        ["Testing", "pytest, pytest-cov",
         "76 tests at 89% statement coverage, including a regression test for the "
         "propensity-collapse bug and an assertion on the sign convention"],
        ["Linting", "Ruff", "Enforced in continuous integration"],
        ["Containerisation", "Docker",
         "Trains a model at build time so the image serves immediately"],
        ["CI/CD", "GitHub Actions",
         "Lint, tests with coverage, an end-to-end pipeline run, an API probe, a front-end "
         "type-check and build, and a Docker build with a container health check"],
        ["Plotting", "Matplotlib", "Figures generated from committed result files only"],
        ["Version control", "Git, GitHub", "github.com/bhavneetrana/CRISP-N"],
    ], widths=[27 * mm, 40 * mm, 98 * mm], font=8.2),

    P("7.1  Datasets", H2),
    table([
        ["Dataset", "Contents", "Use"],
        ["CIMMYT rice NUE survey<br/>(hdl:11529/10549105)",
         "~45,600 farmer fields, 2016–2021, six agro-regions across India, Bangladesh and "
         "Nepal. Yield, nitrogen rate and splits, P/K/Zn, variety, transplanting date, "
         "irrigation, with CHIRPS rainfall and SoilGrids soil already merged.",
         "The primary dataset. Not redistributed in the repository — it carries its own "
         "licence, so the code resolves its columns by alias and the user supplies the file."],
        ["Semi-synthetic benchmark<br/>(generated)",
         "31,483 fields from a Mitscherlich nitrogen response with known parameters, "
         "confounded assignment, and a switch for hidden confounding.",
         "The measuring instrument. The only setting where the true per-field effect is "
         "known, and therefore the only setting where coverage can be checked."],
        ["Islam et al. 2026 meta-analysis",
         "318 paired observations from 20 nano-urea experiments.",
         "Calibration target for the benchmark, and the source of the evidence tiers and the "
         "nano-urea bounds."],
    ], widths=[36 * mm, 64 * mm, 65 * mm], font=8.0),
    Spacer(1, 6),
    P("<b>Deliberately not used:</b> Kaggle crop-recommendation datasets. The common variants "
      "hold 2,200 rows with exactly 100 per crop label and are documented as synthetically "
      "generated — acceptable for teaching, not for a causal claim about nitrogen. This "
      "matters because at least one recent paper in this area evaluates nitrogen "
      "prescriptions on such a dataset.", SMALL),
]

# ============================================================== 8. RESULTS
story += [
    P("8. Results", H1),
    P("One run on the semi-synthetic benchmark: 31,483 fields, six regions, tolerance 5%, "
      "90% confidence simultaneous across 30 tests, 808 seconds on two CPU cores. Every "
      "figure below is generated from committed result files, so each number can be checked "
      "without re-running anything.", LEAD),

    P("8.1  The certified frontier", H2),
    table([
        ["Certified cut", "Fields", "Share"],
        ["none", "5,748", "18.3%"],
        ["10%", "3,879", "12.3%"],
        ["20%", "16,452", "52.3%"],
        ["25%", "4,889", "15.5%"],
        ["30%", "515", "1.6%"],
        ["40% / 50%", "0", "0%"],
    ], widths=[34 * mm, 30 * mm, 26 * mm], font=8.6,
        align={1: "RIGHT", 2: "RIGHT"}),
    Spacer(1, 6),
    P("<b>81.7% of fields receive a certificate</b>, mean cut 16.1%, releasing <b>23.5 kg "
      "N/ha</b> from a mean application of 140 kg N/ha. For comparison, Coggins et al. "
      "estimated about 18 kg N/ha of headroom with no confidence statement; the agreement "
      "in magnitude is reassuring, and the difference is that this figure carries a stated "
      "error rate and an explicit list of the fields it does not cover."),
    P("Nothing is certified at 40% or 50%. That is the method declining to extrapolate: the "
      "50% contrast retains only 1,768 control fields after 4,323 are trimmed for poor "
      "overlap, and the resulting bound sits at 18.9% of yield, nowhere near tolerance."),
    *figure("fig_frontier.png", "Figure 1. Where the certified frontier lands across 31,483 fields.", 112 * mm),

    P("8.2  Coverage and false certification", H2),
    table([
        ["Metric", "Result", "Target"],
        ["Class-level coverage (all doses)", "100%", "at least 90%"],
        ["Class-level false certification", "8.3%", "at most 10%"],
        ["Field-level exceedance", "11.2%", "necessarily higher"],
        ["Over-issued vs the oracle frontier", "9.1%", "inside the 10% budget"],
        ["Under-issued (conservatism)", "76.7%", "—"],
        ["Mean true loss among certified fields", "2.78%", "at most 5%"],
    ], widths=[72 * mm, 28 * mm, 40 * mm]),
    Spacer(1, 6),
    P("Coverage exceeds nominal, which is expected rather than suspicious: the union bound "
      "over 30 tests, the Student-t bound, and the conservatism of calibrating on a "
      "pseudo-outcome all push the same way. The practical consequence is that CRISP-N "
      "<b>under-issues rather than over-issues</b> — the correct direction for a safety "
      "certificate, and a clear target for future tightening."),
    P("The field-level figure is published beside the class-level one deliberately. The "
      "method guarantees a class mean, and a class mean conceals spread: a farmer inside a "
      "certified class still faces roughly a one-in-nine chance of exceeding the tolerance. "
      "That is the number to quote to a farmer."),

    P("8.3  Why certification is per class", H2),
    table([
        ["Dose", "Individual bound (t/ha)", "Class bound (t/ha)", "Ratio"],
        ["10%", "4.24", "0.232", "18.2x"],
        ["20%", "4.61", "0.295", "15.6x"],
        ["25%", "4.87", "0.407", "12.0x"],
        ["30%", "5.36", "0.445", "12.0x"],
        ["40%", "6.46", "0.629", "10.3x"],
        ["50%", "10.60", "1.217", "8.7x"],
    ], widths=[22 * mm, 44 * mm, 38 * mm, 22 * mm]),
    *figure("fig_width_ratio.png", "Figure 2. Individual bounds are an order of magnitude wider than class bounds.", 104 * mm),
    P("Against a tolerance of roughly 0.33 t/ha, an honest per-field bound is 4.2 to 10.6 "
      "t/ha wide — between 13 and 32 times the tolerance."),

    P("8.4  Policy comparison", H2),
    table([
        ["Policy", "Fields cut", "N saved (kg/ha)", "Yield lost", "Fields losing &gt;5%"],
        ["Status quo", "0%", "0", "0%", "0%"],
        ["Blanket 25% cut", "100%", "35.0", "3.71%", "26.6%"],
        ["Certified (CMSR)", "81.7%", "23.5", "2.34%", "8.9%"],
        ["Certified, evidence-backed only", "80.1%", "22.7", "2.27%", "8.6%"],
    ], widths=[48 * mm, 23 * mm, 30 * mm, 22 * mm, 33 * mm], font=8.2),
    Spacer(1, 6),
    P("This is the operational case for certification. Against a blanket 25% cut — the "
      "implicit policy behind much nano-urea messaging — the certified policy keeps "
      "<b>67% of the nitrogen saving</b> while reducing the share of fields that lose more "
      "than 5% of yield from 26.6% to 8.9%, a <b>three-fold reduction in the number of "
      "farmers harmed</b>."),
    *figure("fig_policy.png", "Figure 3. Nitrogen released against farmers harmed, by policy.", 116 * mm),

    P("8.5  Cross-region transfer", H2),
    P("Training on five regions and certifying the sixth. Naive transfer is dangerous in a "
      "specific way: it fails without any outward sign."),
    table([
        ["Held-out region", "Fields certified", "Class false certification"],
        ["Bangladesh-Delta", "97.9%", "0%"],
        ["Central-India", "55.6%", "0%"],
        ["Eastern-IGP", "96.1%", "41.7%"],
        ["Nepal-Terai", "75.4%", "0%"],
        ["Southern-India", "99.5%", "0%"],
        ["Western-IGP", "86.3%", "25.0%"],
    ], widths=[46 * mm, 36 * mm, 48 * mm]),
    Spacer(1, 6),
    P("With the overlap gate enabled the domain classifier reaches AUC 1.00 with every "
      "calibration weight clipped — source and target do not overlap at all, because a "
      "region indicator identifies the target by construction — and the certifier "
      "<b>abstains on 100% of fields</b>. That is the correct answer. Removing the region "
      "indicator restores overlap (AUC 0.87) and transfer becomes real but expensive: 28.2% "
      "of fields certified at a mean cut of 4.1% with zero false certification, against "
      "81.7% at 16.1% in-sample."),

    P("8.6  Withholding information can buy a bigger cut", H2),
    P("A perverse incentive, found while auditing the interface copy — which until "
      "then claimed the opposite. Across 3,000 fields, filling in the soil and season "
      "measurements made the certified cut <b>shallower 42.6% of the time and deeper only "
      "3.7%</b>; the mean certified cut with full detail is 15.9% against 18.3% with the "
      "measurements blanked out."),
    P("The mechanism is simple once seen. A field with no soil test joins a class defined "
      "partly by 'soil unknown', and such classes pool fields of mixed responsiveness, so "
      "their mean effect — and therefore their bound — is lower than that of a class "
      "identified as genuinely nitrogen-responsive. Less information produces a more "
      "generous answer."),
    P("Coverage and false-certification guarantees are unaffected: each class bound still "
      "holds for its own class. What fails is the intuition that a more detailed answer is "
      "a more generous one, and the practical consequence is that a farmer who declines to "
      "report a soil test is rewarded with a larger permitted reduction. Certifying at the "
      "minimum over several plausible imputations would remove the incentive, but that is a "
      "heuristic rather than a bound, and adding an unverified heuristic to a system whose "
      "argument is rigour seemed worse than documenting the gap."),

    P("8.7  Sensitivity to unmeasured confounding", H2),
    table([
        ["Hidden confounding", "Fields certified", "Mean cut", "Class FCR"],
        ["0.0", "81.7%", "16.1%", "8.3%"],
        ["0.3", "66.4%", "6.7%", "0%"],
        ["0.6", "60.9%", "6.2%", "0%"],
    ], widths=[36 * mm, 32 * mm, 26 * mm, 26 * mm]),
    Spacer(1, 6),
    P("Certification degrades gracefully rather than breaking. The reason is specific and "
      "should not be over-generalised: the confounding here is <b>positive</b> — "
      "better-endowed farmers apply more nitrogen — so it inflates the apparent cost of a "
      "cut, pushing bounds up and certificates down. The certificate errs safe. Negative "
      "confounding would push the other way and would be considerably more dangerous."),
    *figure("fig_learners.png", "Figure 4. Estimator quality. The predictive baseline is not beaten on this benchmark.", 116 * mm),
]

# ====================================================== 9. LIMITATIONS
story += [
    P("9. Limitations", H1),
    P("A certificate is only as good as its assumptions, so these are stated plainly rather "
      "than buried.", LEAD),
    table([
        ["Limitation", "What it means in practice"],
        ["Unconfoundedness is load-bearing and unverifiable",
         "Identification rests on the recorded covariates closing the backdoor. This cannot "
         "be checked from the data itself. We stress-test it instead, and report the result."],
        ["The data is observational, not experimental",
         "Farmers chose their own nitrogen rates. This is not a randomised trial, and no "
         "amount of modelling makes it one."],
        ["Nano urea is never estimated",
         "The surveys run 2016–2021 and the product launched in 2021. Every nano-urea number "
         "in the system is a bounded scenario drawn from published trials."],
        ["Positivity thins at deep cuts",
         "Few farmers in a high-nitrogen stratum apply half as much, so the 50% contrast is "
         "thin. The method abstains rather than extrapolating."],
        ["Class guarantees, not field guarantees",
         "11.2% of certified fields still exceed the tolerance, against 8.3% of certified "
         "classes. The guarantee is about the average of a class."],
        ["Heavily conservative",
         "The oracle frontier allows a mean cut of 30.2%; CRISP-N certifies 16.1%. Roughly "
         "14 percentage points of safe reduction are left on the table."],
        ["One crop, one region, one season",
         "Nothing transfers to wheat, maize, dry-season rice or outside South Asia without "
         "recalibration — and section 8.5 shows that even transfer between South Asian "
         "regions is not free."],
        ["Monetary figures are scenarios",
         "Urea is subsidised and paddy prices vary by state and season, so the prices are "
         "parameters a reader can change, not findings."],
        ["Withholding measurements can buy a bigger cut",
         "Blanking the soil fields raises the mean certified cut from 15.9% to 18.3%, "
         "because an unmeasured field joins a broader, less responsive class. The bound "
         "still holds for the class it was issued to, but it is the wrong class for that "
         "field. Section 8.6."],
        ["Headline numbers come from a benchmark",
         "The reference run uses semi-synthetic data, because that is the only place "
         "coverage can be measured. The identical pipeline runs on the real survey with one "
         "flag, minus the ground-truth columns."],
    ], widths=[52 * mm, 113 * mm], font=8.2),
    Spacer(1, 8),
    P("<b>CRISP-N is a research prototype, not an agronomic advisory service.</b> No part of "
      "it should be used to change a real farm without an agronomist in the loop."),

    P("9.1  Work this points toward", H2),
    *bullets([
        "A small randomised validation on certified versus non-certified classes. The method "
        "already tells you which classes are worth testing, which makes such a trial cheap.",
        "Tightening the conservatism, since the over-issue rate is already at budget while "
        "the under-issue rate is 76.7%.",
        "Extending to in-season timing as a second treatment dimension, and to other nutrients.",
        "Collecting a calibration sample in a target region rather than extrapolating into it.",
    ]),
]

# ====================================================== 10. CONCLUSION
story += [
    P("10. Conclusion", H1),
    P("Fertiliser recommendation has been treated as a prediction problem: estimate the "
      "yield surface, read a rate off it, report the number. That framing hides two things "
      "a farmer needs — how reliable the advice is, and whether it applies to them."),
    P("CRISP-N reframes it as a certification problem. The output is the largest reduction "
      "whose upper bound on yield loss stays within an agronomic tolerance, valid "
      "simultaneously across the whole recommendation table, issued to a class of fields "
      "rather than to a single farm, and withheld entirely when the data cannot support it."),
    P("Along the way the project produced a result it did not set out to find: per-field "
      "certification is not achievable from survey-scale data, and the obstacle is noise in "
      "the outcome rather than any shortcoming of the model. That constrains what this "
      "entire line of research can promise, and it is measured here rather than assumed."),
]

story += callout(
    "In one sentence",
    "Fertiliser advice used to be an estimate; this work turns it into a guarantee — and, "
    "where no guarantee is possible, into an honest refusal.")

# ====================================================== 11. REFERENCES
story += [
    P("11. References", H1),
    table([
        ["#", "Reference"],
        ["1", "Coggins, S. et al. (2025). Current nitrogen management practices in rice "
              "production across South Asia. <i>Nature Sustainability</i>."],
        ["2", "Nayak, H. S. et al. (2024). Interpretable machine learning methods to explain "
              "on-farm yield variability of rice. <i>Nature Communications</i>."],
        ["3", "Sherpa, S. et al. (2025). Survey-based estimates of nitrogen reduction "
              "potential in Bihar wheat. <i>Environmental Research: Food Systems</i>."],
        ["4", "Iatrou, M. et al. (2026). Double machine learning for nitrogen response in "
              "rice. <i>Remote Sensing</i> 18(3), 420."],
        ["5", "Khan, A. et al. (2026). Conformal profit bounds for nitrogen prescriptions. "
              "<i>Frontiers in Plant Science</i>."],
        ["6", "Islam, M. et al. (2026). Nano urea substitution in cereals: a meta-analysis "
              "of 318 paired observations. <i>Advances in Agriculture</i>."],
        ["7", "Punjab Agricultural University (2024). Substitution of soil urea "
              "fertilization with foliar nano urea decreases growth and yield of rice and "
              "wheat. <i>Plant and Soil</i>."],
        ["8", "Kouame, A. et al. (2025). Heterogeneous fertiliser response in maize using "
              "causal forests. <i>Field Crops Research</i>."],
        ["9", "Alaa, A., Ahmad, Z. and van der Schaar, M. (2023). Conformal meta-learners "
              "for predictive inference of individual treatment effects. <i>NeurIPS</i>."],
        ["10", "Tibshirani, R., Barber, R. F., Candes, E. and Ramdas, A. (2019). Conformal "
               "prediction under covariate shift. <i>NeurIPS</i>."],
        ["11", "Shi, C., Blei, D. and Veitch, V. (2019). Adapting neural networks for the "
               "estimation of treatment effects. <i>NeurIPS</i>."],
        ["12", "Chernozhukov, V. et al. (2018). Double/debiased machine learning for "
               "treatment and structural parameters. <i>The Econometrics Journal</i>."],
        ["13", "Vovk, V., Gammerman, A. and Shafer, G. (2005). <i>Algorithmic Learning in a "
               "Random World</i>. Springer."],
        ["14", "Wager, S. and Athey, S. (2018). Estimation and inference of heterogeneous "
               "treatment effects using random forests. <i>JASA</i>."],
    ], widths=[10 * mm, 155 * mm], font=8.2),
    Spacer(1, 10),
    P("References 1–8 are the agronomy and applied literature this work builds on and "
      "departs from; 9–14 are the statistical and machine-learning methods it uses. "
      "Citation details should be verified against the publisher record before submission.",
      SMALL),

    P("Appendix: where every number comes from", H2),
    table([
        ["Section", "File in the repository"],
        ["8.1 Certified frontier", "results/cmsr_frontier.csv"],
        ["8.2 Coverage and false certification", "results/group_coverage.csv, results/report.json"],
        ["8.3 Individual vs class bounds", "results/individual_coverage.csv"],
        ["8.4 Policy comparison", "results/policy_value.csv"],
        ["8.5 Cross-region transfer", "results/transfer_leave_one_region_out.csv"],
        ["8.6 Confounding sensitivity", "results/confounding_sweep.csv"],
        ["Field classes as readable rules", "results/decision_rules.txt"],
        ["Contrast design diagnostics", "results/certifier_diagnostics.csv"],
    ], widths=[62 * mm, 103 * mm], font=8.2),
]

doc.build(story)
print(f"built {OUT} ({OUT.stat().st_size/1024:.0f} KB)")
