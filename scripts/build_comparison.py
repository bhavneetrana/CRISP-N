"""Build the accuracy-comparison PDF.

    python scripts/build_comparison.py

Compares CRISP-N against the published papers behind the dataset it uses.

The comparison is deliberately careful. Those papers measure different
quantities on different data, so a single side-by-side accuracy table would be
misleading rather than informative. Numbers are therefore grouped by whether
they are directly comparable, comparable in kind, or not comparable at all, and
figures the source papers do not report are marked as such instead of being
filled in.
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
OUT = ROOT / "docs" / "CRISP-N_Accuracy_Comparison.pdf"

INK = colors.HexColor("#17211c")
INK2 = colors.HexColor("#4e6056")
INK3 = colors.HexColor("#8a9a90")
ACCENT = colors.HexColor("#157f54")
SOFT = colors.HexColor("#e8f3ed")
LINE = colors.HexColor("#d4ded7")
WARN = colors.HexColor("#8a6a1f")
WARNBG = colors.HexColor("#fdf6e3")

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
    canvas.rect(0, A4[1] - 92 * mm, A4[0], 92 * mm, stroke=0, fill=1)
    canvas.setFillColor(ACCENT)
    canvas.rect(0, A4[1] - 96 * mm, A4[0], 4 * mm, stroke=0, fill=1)
    canvas.restoreState()


def page_furniture(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(LINE)
    canvas.setLineWidth(0.5)
    canvas.line(20 * mm, 16 * mm, A4[0] - 20 * mm, 16 * mm)
    canvas.setFont("Helvetica", 7.6)
    canvas.setFillColor(INK3)
    canvas.drawString(20 * mm, 11.5 * mm,
                      "CRISP-N — accuracy compared with the published literature")
    canvas.drawRightString(A4[0] - 20 * mm, 11.5 * mm, f"{canvas.getPageNumber()}")
    canvas.restoreState()


doc = BaseDocTemplate(
    str(OUT), pagesize=A4,
    leftMargin=20 * mm, rightMargin=20 * mm,
    topMargin=18 * mm, bottomMargin=22 * mm,
    title="CRISP-N — Accuracy Comparison with Published Literature",
    author="Mikee",
    subject="How CRISP-N's measured performance relates to the papers behind its dataset",
)
doc.addPageTemplates([
    PageTemplate(id="cover", frames=[Frame(20 * mm, 22 * mm, A4[0] - 40 * mm,
                                           A4[1] - 44 * mm, id="cover")],
                 onPage=cover_bg),
    PageTemplate(id="body", frames=[Frame(20 * mm, 22 * mm, A4[0] - 40 * mm,
                                          A4[1] - 40 * mm, id="body")],
                 onPage=page_furniture),
])

story = []
NR = "<font color='#8a9a90'><i>not reported</i></font>"

# ===================================================================== COVER
story += [
    Spacer(1, 22 * mm),
    P("Accuracy Comparison", TITLE),
    Spacer(1, 3 * mm),
    P("CRISP-N against the published work<br/>behind the dataset it uses", SUBTITLE),
    Spacer(1, 7 * mm),
    P("Why most of these numbers cannot be put in one column — and what<br/>"
      "the one genuine comparison shows.",
      S("tag", fontName="Helvetica-Oblique", fontSize=10.5, leading=15,
        textColor=colors.HexColor("#9fd4a7"))),
    Spacer(1, 40 * mm),
    table([[P(k, METAB), P(v, META)] for k, v in [
        ["Project", "CRISP-N — Certified Maximum Safe Reduction of Granular Urea in Rice"],
        ["Author", "Mikee, B.Tech CSE (AI/ML), Galgotias University"],
        ["Compared against", "Coggins et al. 2025 · Nayak et al. 2024 · Khan et al. 2026 · Iatrou et al. 2026"],
        ["Source code", "github.com/bhavneetrana/CRISP-N"],
    ]], widths=[38 * mm, 127 * mm], header=False, font=9.4, pad=4),
    Spacer(1, 8 * mm),
    P("All competitor figures in this document were read from the published papers and "
      "are cited. Where a paper does not report a number, it is marked "
      "<i>not reported</i> rather than estimated.", SMALL),
    NextPageTemplate("body"), PageBreak(),
]

# ============================================================= 1. THE PROBLEM
story += [
    P("1. Why a single accuracy table would be misleading", H1),
    P("The obvious thing to produce here is one table with a column of accuracy figures "
      "and CRISP-N at the bottom. That table would be easy to read and wrong, for three "
      "independent reasons.", LEAD),
    table([
        ["Obstacle", "Why it blocks a direct comparison"],
        ["<b>Different quantities</b>",
         "Coggins et al. classify whether a field is above or below average nitrogen use "
         "efficiency, and report classification accuracy. Nayak et al. predict yield and "
         "report explained variance. Khan et al. report conformal coverage. CRISP-N "
         "reports the coverage of a bound on a <i>causal effect</i>. An 85% classification "
         "accuracy and a 90% coverage level are not the same kind of number."],
        ["<b>Different data</b>",
         "Khan et al. use 10,000 rows of a Kaggle dataset. Iatrou et al. use one 89.2 ha "
         "farm in Greece. Nayak et al. use 15,876 Indian field-year records. The headline "
         "CRISP-N figures come from a semi-synthetic benchmark. Model accuracy is a "
         "property of a model <i>and</i> its data, and these four datasets differ in "
         "noise, scale and units."],
        ["<b>Most papers do not report it</b>",
         "Coggins et al. state that yield models were evaluated by out-of-bag R<super>2</super> but "
         "publish no R<super>2</super> values. Khan et al. report RMSE and MAE but no R<super>2</super>. The Iatrou et "
         "al. results section was not retrievable in full. A table with those cells filled "
         "in would be fabrication."],
    ], widths=[36 * mm, 129 * mm], font=8.4),
    Spacer(1, 6),
    P("What follows is therefore organised by <b>how comparable each number actually "
      "is</b>: one genuine like-for-like comparison, one comparison of the same metric on "
      "different data, and a capability comparison that does not depend on numbers at all."),
]

# ==================================================== 2. WHAT EACH PAPER DID
story += [
    P("2. What each paper reports", H1),
    table([
        ["Study", "Data", "Model", "What it reports", "Value"],
        ["<b>Coggins et al. 2025</b><br/><i>Nature Sustainability</i>",
         "31,483 monsoon rice fields, South Asia (28,865 after quality control). "
         "<b>This is the dataset CRISP-N is built for.</b>",
         "Region-specific Random Forest",
         "Out-of-bag accuracy of NUE classification (above / below average NUE)",
         "<b>82–88%</b><br/>across six regions<br/><br/>Yield model R<super>2</super>: " + NR],
        ["<b>Nayak et al. 2024</b><br/><i>Nature Communications</i>",
         "15,876 field-year records, seven Indian states",
         "Random Forest + SHAP",
         "Share of yield variation explained",
         "<b>29% – 52%</b><br/>(Odisha to Andhra Pradesh)"],
        ["<b>Khan et al. 2026</b><br/><i>Frontiers in Plant Science</i>",
         "10,000 samples, Kaggle yield dataset, leakage-free group split",
         "Tree ensemble + conformal prediction",
         "Achieved conformal coverage; abstention rate; yield RMSE/MAE",
         "coverage <b>0.912</b> at target 0.90<br/>coverage <b>0.963</b> at target 0.95<br/>"
         "abstention <b>18.4%</b> / <b>27.9%</b><br/>RMSE 1.531, MAE 1.214<br/>R<super>2</super>: " + NR],
        ["<b>Iatrou et al. 2026</b><br/><i>Remote Sensing</i>",
         "One 89.2 ha farm, Greece. 4,884 plot records on a 30 m grid, 2017–2021",
         "Double machine learning",
         "States it outperforms XGBoost at identifying nitrogen-responsive plots",
         "Results numbers: " + NR + "<br/>(section not retrievable)"],
        ["<b>CRISP-N</b><br/>(this work)",
         "31,483 fields, semi-synthetic benchmark calibrated to the trial literature",
         "DragonNet + doubly-robust class bounds + union bound",
         "Coverage of a bound on the <i>causal effect</i> of a nitrogen cut; false "
         "certification; yield model accuracy",
         "coverage <b>1.000</b> at target 0.90<br/>false certification <b>8.3%</b><br/>"
         "no cut certified <b>18.3%</b><br/>R<super>2</super> <b>0.591</b>, RMSE <b>0.760</b>"],
    ], widths=[31 * mm, 38 * mm, 29 * mm, 33 * mm, 34 * mm], font=7.6),
]

# ========================================= 3. THE ONE GENUINE COMPARISON
story += [
    P("3. The one genuine like-for-like comparison", H1),
    P("Khan et al. and CRISP-N both target a nominal 90% conformal guarantee for a "
      "nitrogen decision, and both allow the system to decline. That makes coverage and "
      "abstention directly comparable as <i>behaviours</i>, even though the underlying "
      "datasets differ.", LEAD),
    table([
        ["Metric at a 0.90 nominal target", "Khan et al. 2026", "CRISP-N", "Reading"],
        ["Achieved coverage", "0.912", "<b>1.000</b>",
         "Both meet the target. CRISP-N overshoots because of the union bound over 30 "
         "tests, the Student-t bound and the conservatism of calibrating on a "
         "pseudo-outcome."],
        ["What the interval covers",
         "a <b>yield prediction</b>",
         "the <b>causal effect</b> of a nitrogen cut",
         "The harder quantity. An interval around a predicted yield says nothing about "
         "what happens if you intervene on the input."],
        ["Declined to answer", "18.4%", "18.3% issued no cut<br/>(0% true abstention)",
         "Similar share, different mechanism: Khan et al. abstain under uncertainty; "
         "CRISP-N more often issues a certificate of zero."],
        ["Simultaneous over many tests", "no", "<b>yes</b> — 30 tests at alpha/30",
         "CRISP-N's guarantee survives a user reading the table and picking the deepest "
         "certified row."],
        ["Evaluation data", "10,000 Kaggle rows", "31,483 benchmark fields",
         "Neither is a real survey. Kaggle crop datasets are commonly documented as "
         "synthetically generated; the CRISP-N benchmark is synthetic by design, so the "
         "truth is known and coverage can be <i>measured</i>."],
    ], widths=[36 * mm, 26 * mm, 33 * mm, 70 * mm], font=8.0),
]

story += callout(
    "What this comparison does and does not show",
    "It shows that CRISP-N's guarantee holds, and holds more conservatively than the "
    "nearest published method, while covering a harder quantity and remaining valid "
    "across a whole table of decisions. It does not show that CRISP-N is 'more accurate' "
    "than Khan et al., because the two were measured on different data.")

# ======================================== 4. SAME METRIC, DIFFERENT DATA
story += [
    P("4. Same metric, different data: yield prediction", H1),
    P("Yield R<super>2</super> is the one conventional accuracy figure that appears on both sides. It is "
      "worth tabulating, with the caveat printed next to it rather than in a footnote.", LEAD),
    table([
        ["Study", "Data", "Yield R<super>2</super>", "RMSE"],
        ["Nayak et al. 2024", "15,876 real Indian field-year records",
         "<b>0.29 – 0.52</b>", NR],
        ["Coggins et al. 2025", "28,865 real South Asian fields", NR, NR],
        ["Khan et al. 2026", "10,000 Kaggle rows", NR, "1.531"],
        ["<b>CRISP-N</b>", "31,483 semi-synthetic fields", "<b>0.591</b>", "<b>0.760 t/ha</b>"],
    ], widths=[34 * mm, 58 * mm, 36 * mm, 37 * mm], font=8.4),
]

story += callout(
    "Do not read 0.591 as beating 0.29–0.52",
    "CRISP-N's yield model runs on synthetic fields whose noise level we chose. Nayak et "
    "al. run on real farmer-reported yields, which carry recall error, plot-size error "
    "and unrecorded management. A higher R<super>2</super> on easier data is not a better model. The "
    "honest statement is that the CRISP-N yield model sits in a plausible range for this "
    "kind of task, and that its RMSE of 0.760 t/ha is about 1.8x the benchmark's own "
    "irreducible noise floor of roughly 0.45-0.50 t/ha, so some headroom remains.",
    tone=WARN, bg=WARNBG)

story += [
    P("Why this number matters less than it looks", H2),
    P("In CRISP-N the yield model is <b>only a denominator</b>. It converts an absolute "
      "bound in tonnes per hectare into a percentage of yield so the result can be "
      "compared against the 5% tolerance. The certificates themselves come from the "
      "doubly-robust class bounds, which the yield model does not touch. Improving R<super>2</super> "
      "from 0.59 to 0.75 would barely move a single certificate."),
    P("For Nayak et al. and Coggins et al. the yield model <i>is</i> the product, because "
      "the recommendation is read off the fitted surface. That is the structural "
      "difference the next section makes concrete."),
]

# =========================================== 5. CAPABILITY COMPARISON
story += [
    P("5. What each method can and cannot do", H1),
    P("This comparison needs no shared dataset, and it is the one that actually "
      "distinguishes the work.", LEAD),
    table([
        ["Capability", "Coggins<br/>2025", "Nayak<br/>2024", "Khan<br/>2026",
         "Iatrou<br/>2026", "<b>CRISP-N</b>"],
        ["Predicts yield", "yes", "yes", "yes", "yes", "yes"],
        ["Estimates a causal effect of nitrogen", "no", "no", "no", "yes", "<b>yes</b>"],
        ["Attaches a calibrated guarantee", "no", "no", "yes", "no", "<b>yes</b>"],
        ["Guarantee covers the <i>effect</i>, not the prediction", "—", "—", "no", "—", "<b>yes</b>"],
        ["Valid across a whole table of decisions", "no", "no", "no", "no", "<b>yes</b>"],
        ["Can refuse to answer", "no", "no", "yes", "no", "<b>yes</b>"],
        ["Detects when it cannot transfer regions", "no", "no", "no", "no", "<b>yes</b>"],
        ["Evaluated on real farmer survey data", "<b>yes</b>", "<b>yes</b>", "no", "<b>yes</b>",
         "pipeline ready, headline run is synthetic"],
        ["Scale of evaluation", "28,865 fields", "15,876 records", "10,000 rows",
         "4,884 plots", "31,483 fields"],
    ], widths=[52 * mm, 20 * mm, 20 * mm, 20 * mm, 20 * mm, 33 * mm], font=7.6),
    Spacer(1, 6),
    P("The last row but one is the honest weak point, and it should be stated before a "
      "reviewer states it: three of the four comparison studies validated on real farmer "
      "data and CRISP-N's headline numbers do not. The pipeline runs on the real CIMMYT "
      "survey with a single flag, and every table has the same shape there — minus the "
      "ground-truth columns, which is exactly the point. Coverage and false certification "
      "<b>cannot be measured</b> on real data, because the true per-field effect is never "
      "observed. The synthetic benchmark is not a shortcut; it is the only instrument that "
      "can measure the thing this project claims."),
]

# ================================================ 6. AGREEMENT ON SUBSTANCE
story += [
    P("6. Where the results agree on substance", H1),
    P("The most reassuring comparison is not a metric at all. Two independent methods, on "
      "different data, arrive at a similar agronomic conclusion."),
    table([
        ["", "Coggins et al. 2025", "CRISP-N"],
        ["Headline nitrogen saving", "about <b>18 kg N/ha</b>", "<b>23.5 kg N/ha</b>"],
        ["Fields affected", "55% of farmers judged to overuse", "81.7% receive a certificate"],
        ["Method", "Predictive Random Forest on 28,865 real fields",
         "Doubly-robust class bounds on 31,483 benchmark fields"],
        ["Confidence attached", "none stated", "<b>90%, simultaneous over 30 tests</b>"],
        ["Fields it declines to advise", "not applicable", "18.3% receive no cut"],
    ], widths=[40 * mm, 60 * mm, 65 * mm], font=8.4),
    Spacer(1, 6),
    P("Agreement in magnitude between a predictive and a causal route is worth something: "
      "it suggests neither is wildly wrong about the size of the opportunity. The "
      "difference is that one figure is an estimate and the other is a bound with a "
      "stated error rate and an explicit list of the fields it does not cover."),
]

# ========================================================== 7. HONEST SUMMARY
story += [
    P("7. Summary", H1),
    table([
        ["Claim", "Supported?", "Evidence"],
        ["CRISP-N's guarantee is met", "<b>Yes</b>",
         "Class coverage 1.000 against a 0.90 target; false certification 8.3% against a "
         "10% budget; over-issue 9.1%, inside the error budget."],
        ["It is more conservative than the nearest published method", "<b>Yes</b>",
         "Coverage 1.000 versus Khan et al.'s 0.912 at the same nominal target, with a "
         "simultaneity correction they do not apply."],
        ["It guarantees a harder quantity", "<b>Yes</b>",
         "The bound covers the causal effect of a nitrogen change, not a yield prediction."],
        ["It is 'more accurate' than Coggins, Nayak, Khan or Iatrou", "<b>No</b>",
         "Different quantities on different data. Two of the four do not publish the "
         "comparable figure at all."],
        ["Its yield model beats published yield models", "<b>No</b>",
         "R<super>2</super> 0.591 on synthetic data is not comparable with 0.29–0.52 on real farmer "
         "reports, and the yield model is only a denominator here."],
        ["It is validated on real farmer survey data", "<b>Not yet</b>",
         "The pipeline runs on the CIMMYT survey with one flag, but the headline coverage "
         "numbers require known ground truth and so come from the benchmark."],
    ], widths=[52 * mm, 22 * mm, 91 * mm], font=8.2),
]

story += callout(
    "The sentence to use in a viva",
    "\"We do not claim higher accuracy than the prior work, because those papers measure "
    "different quantities on different data and two of them do not publish the comparable "
    "number. What we claim is a different output: a calibrated bound on the causal effect "
    "of a nitrogen reduction, simultaneously valid across the whole recommendation table, "
    "with coverage of 1.000 against a 0.90 target and 8.3% false certification against a "
    "10% budget. The nearest published method, Khan et al., achieves 0.912 coverage on a "
    "yield prediction rather than on an effect, and without a simultaneity correction.\"")

# =========================================================== 8. SOURCES
story += [
    PageBreak(),
    P("8. Reproducing these numbers yourself", H1),
    P("Every CRISP-N figure in this document comes from code in the repository, and the "
      "whole measurement can be re-run from a browser with no local setup. "
      "<b>notebooks/CRISP_N_Colab.ipynb</b> opens in Google Colab, clones the repository, "
      "fits the models from scratch and prints the table below. Nothing is read from a "
      "saved result file.", BODY),
    *callout(
        "Open it in Colab",
        "colab.research.google.com/github/bhavneetrana/CRISP-N/blob/main/notebooks/"
        "CRISP_N_Colab.ipynb &nbsp;·&nbsp; then Runtime → Run all. A free CPU runtime is "
        "enough; no GPU is needed."),
    P("The notebook defaults to 12,000 fields so that it finishes in a few minutes. The "
      "reference run in the repository uses 31,483. Both are shown, because the difference "
      "between them is itself a result.", BODY),
    table([
        ["Measured", "Notebook run<br/>12,000 fields", "Reference run<br/>31,483 fields", "What it means"],
        ["Yield R<super>2</super>", "0.575", "0.591", "prediction accuracy"],
        ["Yield RMSE", "0.774 t/ha", "0.760 t/ha", "prediction error"],
        ["Yield MAE", "0.616 t/ha", "0.607 t/ha", "prediction error"],
        ["Class coverage", "<b>1.000</b>", "<b>1.000</b>", "target 0.90 — the guarantee"],
        ["Class false certification", "<b>0.0%</b>", "<b>8.3%</b>", "budget 10%"],
        ["Simultaneous tests", "23", "30", "all valid at once"],
        ["Fields certified", "37.5%", "81.7%", "the rest receive no cut"],
        ["Mean certified cut", "3.8%", "16.1%", "of nitrogen applied"],
        ["Nitrogen released", "5.5 kg/ha", "23.5 kg/ha", ""],
        ["Over-issued", "<b>0.0%</b>", "<b>9.1%</b>", "the dangerous direction"],
        ["Under-issued", "94.0%", "76.7%", "the safe direction"],
        ["Runtime", "33 s", "808 s", "pipeline only"],
    ], widths=[40 * mm, 32 * mm, 32 * mm, 61 * mm], font=8.3),
    P("Read the two columns against each other rather than picking the flattering one. "
      "On a third of the data the method certifies less than half as many fields and cuts "
      "a quarter as much nitrogen. That is the design working: fewer rows mean wider "
      "conformal bounds, wider bounds clear the 5% tolerance less often, and the method "
      "responds by issuing fewer and smaller certificates rather than by lowering its "
      "confidence. The guarantee holds in both columns; what shrinks is how much it is "
      "willing to promise.", BODY),
    P("The policy comparison inside the notebook", H2),
    P("The notebook also prints the comparison that makes the point of the project "
      "concrete. On the same 12,000 fields, with the same 5% tolerance, the only "
      "difference being whether a calibrated bound is attached:", BODY),
    table([
        ["Policy", "Mean cut", "N saved", "Mean true loss", "Fields harmed"],
        ["Leave nitrogen alone", "0.0%", "0.0 kg/ha", "0.00%", "0.0%"],
        ["Blanket 25% cut", "25.0%", "35.1 kg/ha", "3.70%", "<b>26.4%</b>"],
        ["CRISP-N certificate", "3.8%", "5.5 kg/ha", "0.56%", "<b>0.0%</b>"],
    ], widths=[46 * mm, 26 * mm, 28 * mm, 32 * mm, 33 * mm], font=8.4),
    P("A blanket 25% cut saves six times more nitrogen and harms a quarter of the fields "
      "doing it. The certified policy saves less and harms none of them. Which is "
      "preferable is a policy question, not a modelling one — but only one of the two "
      "tells you in advance which fields it is about to damage.", BODY),
    *callout(
        "A correction this run produced",
        "An earlier draft of this document reported a yield R<super>2</super> of 0.602 and "
        "RMSE of 0.749 t/ha. Re-measuring under 5-fold cross-validation gave 0.591 and "
        "0.760. The figures in this document are the re-measured ones. The gap was small "
        "and did not change any conclusion, but a number that cannot be reproduced on "
        "demand should not be in a report, which is the reason the notebook exists.",
        tone=WARN, bg=WARNBG),

    P("9. What is new here", H1),
    P("The comparison above answers \u201chow accurate\u201d. This section answers the question a "
      "reviewer asks next: what did this project do that the prior work did not?", LEAD),
    P("The state of the field", H2),
    P("Work on nitrogen in rice splits into two groups, and neither produces what a farmer "
      "actually needs before cutting fertiliser.", BODY),
    *bullets([
        "<b>Large agronomic studies</b> — Coggins et al., Nayak et al. — fit a flexible "
        "yield model across thousands of surveyed fields and read a recommendation off the "
        "fitted surface. The models are good and the datasets are large, but the output is "
        "a point estimate with nothing attached: no statement of how often it is wrong, "
        "and no list of the fields it should not be applied to.",
        "<b>Uncertainty-aware precision agriculture</b> — Khan et al. — attaches a "
        "conformal interval, which is a real guarantee. But it is a guarantee about a "
        "<i>predicted yield</i>, one field at a time. A bound on what the yield will be is "
        "not a bound on what happens if you change the nitrogen.",
    ]),
    P("The gap between them is the whole project. Deciding whether to cut nitrogen is a "
      "question about an intervention, so the quantity that needs a guarantee is the "
      "<i>causal effect</i> of that cut — and it needs to hold across the whole table of "
      "recommendations, not one row at a time.", BODY),
    P("The four things this project adds", H2),
    table([
        ["", "What is new", "Why it had to be built"],
        ["1", "<b>A certified dose, not a predicted yield.</b> For each field class CRISP-N "
              "reports the largest nitrogen reduction whose <i>causal</i> yield loss is "
              "bounded below a 5% tolerance, at a stated confidence.",
              "A farmer does not need to know next season's yield. They need to know how "
              "far they can cut without being harmed. No prior paper bounds that quantity."],
        ["2", "<b>The guarantee covers the whole recommendation table at once.</b> A union "
              "bound across every dose and every field class — 30 tests in the reference "
              "run — so the 90% confidence applies to the table a farmer reads, not to one "
              "cell of it in isolation.",
              "Conformal methods calibrate one prediction at a time. Issue thirty and the "
              "error rates compound silently. Nobody in this literature corrects for it."],
        ["3", "<b>The method can refuse.</b> A covariate-shift overlap gate measures "
              "whether a new region resembles the training data, and abstains when it does "
              "not, instead of returning a confident wrong answer.",
              "Transferred naively to Eastern India the uncorrected method fails at a 42% "
              "false certification rate <i>without any warning</i>. The gate catches it: "
              "100% abstention where the data does not support an answer."],
        ["4", "<b>The bound is on a class, and the paper says so.</b> Individual field "
              "bounds came out 8.7–18.2x wider than class bounds — too wide to act on. "
              "Certifying field classes is what makes the numbers usable, and the "
              "weaker promise that buys is stated rather than hidden.",
              "An honest negative result. Most papers would have reported the individual "
              "bounds and left the reader to discover they are unusable."],
    ], widths=[8 * mm, 78 * mm, 79 * mm], font=8.2),
    P("The one-sentence version", H2),
    P("Prior work predicts yield and recommends a nitrogen rate. CRISP-N bounds the harm "
      "of reducing nitrogen and certifies how far it is safe to go — refusing to answer "
      "where the data cannot support one.", QUOTE),
    *callout(
        "What is deliberately not claimed",
        "CRISP-N is not more accurate than Coggins, Nayak, Khan or Iatrou, and this "
        "document does not argue that it is. Its headline numbers come from a benchmark "
        "rather than real survey data, because coverage cannot be measured where the true "
        "per-field effect is never observed. The contribution is a different output with a "
        "guarantee attached, not a better score on the same task."),

    P("10. Sources for every figure quoted", H1),
    table([
        ["Figure", "Source"],
        ["NUE classification accuracy 82–88%; 31,483 fields, 28,865 after QC; yield models "
         "evaluated by out-of-bag R<super>2</super> with no values published",
         "Coggins, S. et al. (2025). Data-driven strategies to improve nitrogen use "
         "efficiency of rice farming in South Asia. <i>Nature Sustainability</i> 8(1), "
         "22–33. doi:10.1038/s41893-024-01496-3 — Figure 5 and Methods"],
        ["Random forests explained 29% (Odisha) to 52% (Andhra Pradesh) of yield "
         "variation; 15,876 field-year records",
         "Nayak, H. S. et al. (2024). Context-dependent agricultural intensification "
         "pathways to increase rice production in India. <i>Nature Communications</i> 15, "
         "8403. doi:10.1038/s41467-024-52448-6"],
        ["Coverage 0.912 at target 0.90 and 0.963 at 0.95; abstention 18.4% and 27.9%; "
         "RMSE 1.531, MAE 1.214; 10,000-sample Kaggle split",
         "Khan, A. et al. (2026). Smart sensing-enabled risk-aware nitrogen prescriptions "
         "via conformal profit bounds for precision agriculture. <i>Frontiers in Plant "
         "Science</i> 17, 1821003. doi:10.3389/fpls.2026.1821003"],
        ["89.2 ha study area, 4,884 plot records on a 30 m grid, 2017–2021, 80/20 split",
         "Iatrou, M. et al. (2026). <i>Remote Sensing</i> 18(3), 420. "
         "doi:10.3390/rs18030420 — Methods. Results values were not retrievable from the "
         "accessible text."],
        ["All CRISP-N figures",
         "Reproduced end to end by notebooks/CRISP_N_Colab.ipynb (section 8). The "
         "reference-run figures are in results/report.json, results/group_coverage.csv, "
         "results/cmsr_frontier.csv and results/learner_comparison.csv in this "
         "repository; the yield metrics are a 5-fold cross-validated fit."],
    ], widths=[62 * mm, 103 * mm], font=8.0),
    Spacer(1, 8),
    P("Figures attributed to the published papers were read from those papers at the time "
      "of writing. Verify each against the publisher record before submission — page "
      "numbers and DOIs in particular.", SMALL),
]

doc.build(story)
print(f"built {OUT} ({OUT.stat().st_size/1024:.0f} KB)")
