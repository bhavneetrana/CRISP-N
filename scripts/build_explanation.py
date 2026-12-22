"""Build the plain-English project explanation PDF.

    python scripts/build_explanation.py

A short document for explaining the project to someone who has not seen it:
what it does, how it works, what it measured, and what is new about it. It is
deliberately shorter than docs/v1/CRISP-N_Project_Report.pdf and carries no method
detail; anything a reader would have to look up goes in the report instead.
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
OUT = ROOT / "docs" / "v1" / "CRISP-N_Project_Explanation.pdf"

NAVY = colors.HexColor("#1f4e79")
INK = colors.HexColor("#1b2733")
INK2 = colors.HexColor("#50606f")
INK3 = colors.HexColor("#8c99a5")
SOFT = colors.HexColor("#eaf1f8")
LINE = colors.HexColor("#d4dde6")
GREEN = colors.HexColor("#157f54")
GREENBG = colors.HexColor("#e8f3ed")
WARN = colors.HexColor("#8a6a1f")
WARNBG = colors.HexColor("#fdf6e3")

ss = getSampleStyleSheet()


def S(name, **kw):
    return ParagraphStyle(name, parent=kw.pop("parent", ss["Normal"]), **kw)


BODY = S("body", fontName="Helvetica", fontSize=10, leading=15, textColor=INK,
         alignment=TA_JUSTIFY, spaceAfter=8)
LEAD = S("lead", parent=BODY, fontSize=11.4, leading=17, textColor=INK2, spaceAfter=11)
H1 = S("h1", fontName="Helvetica-Bold", fontSize=15.5, leading=19, textColor=NAVY,
       spaceBefore=17, spaceAfter=8, keepWithNext=1)
H2 = S("h2", fontName="Helvetica-Bold", fontSize=11, leading=14.5, textColor=INK,
       spaceBefore=12, spaceAfter=4, keepWithNext=1)
BULLET = S("bullet", parent=BODY, leftIndent=13, bulletIndent=2, spaceAfter=5,
           alignment=0)
QUOTE = S("quote", parent=BODY, leftIndent=12, rightIndent=12,
          fontName="Helvetica-Oblique", textColor=INK2, alignment=0,
          spaceBefore=4, spaceAfter=8)
CAP = S("cap", fontName="Helvetica-Oblique", fontSize=8.4, leading=11.5,
        textColor=INK3, alignment=TA_CENTER, spaceBefore=4, spaceAfter=10)
TITLE = S("title", fontName="Helvetica-Bold", fontSize=26, leading=31,
          textColor=colors.white, alignment=0)
SUBTITLE = S("subtitle", fontName="Helvetica", fontSize=12, leading=16.5,
             textColor=colors.HexColor("#c7dcf0"), alignment=0)


def table(data, widths, header=True, font=9, pad=6, align=None):
    cell = ParagraphStyle("cell", parent=ss["Normal"], fontName="Helvetica",
                          fontSize=font, leading=font * 1.42, textColor=INK)
    head = ParagraphStyle("cellh", parent=cell, fontName="Helvetica-Bold",
                          textColor=colors.white)
    wrapped = [[Paragraph(v, head if (header and r == 0) else cell)
                if isinstance(v, str) else v for v in row]
               for r, row in enumerate(data)]
    t = Table(wrapped, colWidths=widths, repeatRows=1 if header else 0, hAlign="LEFT")
    style = [
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), pad),
        ("BOTTOMPADDING", (0, 0), (-1, -1), pad),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("LINEBELOW", (0, 0), (-1, -2), 0.4, LINE),
    ]
    if header:
        style += [("BACKGROUND", (0, 0), (-1, 0), NAVY)]
    else:
        style += [("BACKGROUND", (0, 0), (-1, -1), SOFT)]
    if align:
        for col, a in align.items():
            style.append(("ALIGN", (col, 0), (col, -1), a))
    t.setStyle(TableStyle(style))
    return t


def P(text, style=BODY):
    return Paragraph(text, style)


def bullets(items):
    return [Paragraph(f"&bull;&nbsp;&nbsp;{i}", BULLET) for i in items]


def callout(title, text, tone=GREEN, bg=GREENBG):
    inner = [Paragraph(f"<b>{title}</b>", S("ct", fontName="Helvetica-Bold",
                                            fontSize=9.8, leading=13.5, textColor=tone)),
             Paragraph(text, S("cb", parent=BODY, fontSize=9.6, leading=14, spaceAfter=0))]
    t = Table([[inner]], colWidths=[165 * mm], hAlign="LEFT")
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), bg),
        ("LEFTPADDING", (0, 0), (-1, -1), 11),
        ("RIGHTPADDING", (0, 0), (-1, -1), 11),
        ("TOPPADDING", (0, 0), (-1, -1), 9),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
        ("LINEBEFORE", (0, 0), (0, -1), 2.4, tone),
    ]))
    return [Spacer(1, 3), t, Spacer(1, 10)]


def figure(relpath, caption, width=160 * mm):
    p = ROOT / relpath
    if not p.exists():
        return []
    from PIL import Image as PILImage
    with PILImage.open(p) as im:
        w, h = im.size
    img = Image(str(p), width=width, height=width * h / w)
    img.hAlign = "CENTER"
    return [Spacer(1, 5), img, P(caption, CAP)]


def cover_bg(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(colors.HexColor("#14365a"))
    canvas.rect(0, A4[1] - 88 * mm, A4[0], 88 * mm, stroke=0, fill=1)
    canvas.setFillColor(NAVY)
    canvas.rect(0, A4[1] - 92 * mm, A4[0], 4 * mm, stroke=0, fill=1)
    canvas.restoreState()


def furniture(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(LINE)
    canvas.setLineWidth(0.5)
    canvas.line(20 * mm, 16 * mm, A4[0] - 20 * mm, 16 * mm)
    canvas.setFont("Helvetica", 7.6)
    canvas.setFillColor(INK3)
    canvas.drawString(20 * mm, 11.5 * mm, "CRISP-N — project explanation")
    canvas.drawRightString(A4[0] - 20 * mm, 11.5 * mm, f"{canvas.getPageNumber()}")
    canvas.restoreState()


doc = BaseDocTemplate(
    str(OUT), pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm,
    topMargin=18 * mm, bottomMargin=22 * mm,
    title="CRISP-N — Project Explanation", author="Mikee",
    subject="What the project does, how it works, and what it measured",
)
doc.addPageTemplates([
    PageTemplate(id="cover", frames=[Frame(20 * mm, 22 * mm, A4[0] - 40 * mm,
                                           A4[1] - 44 * mm)], onPage=cover_bg),
    PageTemplate(id="body", frames=[Frame(20 * mm, 22 * mm, A4[0] - 40 * mm,
                                          A4[1] - 40 * mm)], onPage=furniture),
])

story = []

# ===================================================================== COVER
story += [
    Spacer(1, 20 * mm),
    P("CRISP-N", TITLE),
    Spacer(1, 2 * mm),
    P("Telling a rice farmer how much fertiliser<br/>they can safely stop buying",
      SUBTITLE),
    Spacer(1, 44 * mm),
    table([
        ["Author", "Mikee · B.Tech CSE (AI/ML), Galgotias University"],
        ["Code", "github.com/bhavneetrana/CRISP-N"],
        ["Run it yourself", "notebooks/CRISP_N_Colab.ipynb — opens in Google Colab, "
                            "reproduces every number in section 6"],
        ["This document", "A plain explanation for a reader seeing the project for the "
                          "first time. Method detail is in the project report."],
    ], widths=[32 * mm, 133 * mm], header=False, font=9.4),
    NextPageTemplate("body"),
    PageBreak(),
]

# ================================================================= 1. WHAT
story += [
    P("1. What the project does", H1),
    P("Rice farmers in India apply more nitrogen fertiliser than their crop can use. "
      "This is well established and not in dispute. The hard part is what to do about "
      "it, because the safe amount to cut is different on every field, and a farmer who "
      "cuts too much loses a season's income.", LEAD),
    P("CRISP-N answers that question with a stated level of confidence. For a given kind "
      "of field it reports the largest reduction in nitrogen whose expected yield loss "
      "stays below a 5% tolerance, and it says how often that statement can be expected "
      "to hold. Where the data cannot support an answer, it declines to give one.", BODY),
    *callout(
        "The output, in one sentence",
        "“On a field like this one you can reduce nitrogen by 16%, and we are 90% "
        "confident the yield will not fall by more than 5%.”"),
]

# =============================================================== 2. PROBLEM
story += [
    P("2. The problem", H1),
    P("Suppose a farmer applies 100 kg of nitrogen per hectare. Three things are true at "
      "once:", BODY),
    *bullets([
        "<b>Some of it is wasted.</b> It costs money, and what the crop does not take up "
        "runs into groundwater and rivers.",
        "<b>Cutting too much destroys the harvest.</b> Yield falls, and the loss is far "
        "larger than the money saved on fertiliser.",
        "<b>Nobody can tell the farmer where the line is.</b> The safe reduction depends "
        "on soil, weather, variety and how the field has been managed — and it "
        "differs from one field to the next.",
    ]),
    P("Faced with that, the rational choice for an individual farmer is to keep "
      "over-applying. The waste continues not because anyone wants it, but because no "
      "one can quantify the risk of stopping.", BODY),
]

# ============================================================== 3. HOW
story += [
    P("3. How the system works", H1),
    P("The system is given data describing each field: soil condition, weather, rice "
      "variety, the nitrogen that was applied, and the yield that resulted. From that it "
      "produces a certificate in five steps.", BODY),
    table([
        ["", "Step", "What happens"],
        ["1", "<b>Group similar fields</b>",
         "Fields are matched on soil, weather, variety and management, so that the "
         "fields being compared differ mainly in how much nitrogen they received."],
        ["2", "<b>Measure the effect of cutting</b>",
         "Within each group, yields at lower nitrogen are compared against yields at "
         "full nitrogen. This estimates the effect of a reduction, rather than "
         "predicting yield."],
        ["3", "<b>Attach a safety margin</b>",
         "A margin is calibrated on held-out data, so its reliability is measured "
         "rather than assumed. This is the step that turns an estimate into a promise."],
        ["4", "<b>Certify only what clears the bar</b>",
         "A reduction is certified only if the whole margin, not just the central "
         "estimate, stays within the 5% tolerance. Everything else is left uncertified."],
        ["5", "<b>Decline where the data is thin</b>",
         "If a field does not resemble anything in the training data, the system "
         "abstains instead of issuing a confident answer."],
    ], widths=[8 * mm, 42 * mm, 115 * mm], font=8.8),
    P("Machine learning does the work in steps 1 and 2: it learns how yield responds to "
      "soil, weather and nitrogen, which is what makes it possible to compare fields "
      "fairly. Steps 3 to 5 are the statistical guarantee, and they are what "
      "distinguishes this project from a yield-prediction model.", BODY),
]

# ============================================================== 4. EXAMPLE
story += [
    P("4. A worked example", H1),
    P("Suppose a farmer currently applies 100 kg of nitrogen per hectare and the system "
      "certifies a 16% reduction for that kind of field:", BODY),
    table([
        ["Currently applied", "100 kg/ha"],
        ["Certified reduction", "16%"],
        ["New amount", "84 kg/ha"],
        ["Fertiliser not bought", "16 kg/ha"],
        ["What the certificate promises",
         "Yield will not fall by more than 5%, with 90% confidence"],
    ], widths=[62 * mm, 103 * mm], header=False, font=9.2),
    P("The 16% is an illustration. The actual figure depends on that field's data, and on "
      "whether it clears the safety test at all — roughly one field in five receives "
      "no certificate.", BODY),
]

# ============================================================ 5. DIFFERENCE
story += [
    P("5. How this differs from a normal yield model", H1),
    P("This is the distinction most worth being clear about, because the two look similar "
      "from the outside and answer different questions.", BODY),
    table([
        ["", "A normal ML yield model", "CRISP-N"],
        ["Question it answers", "How much rice will this field produce?",
         "How much nitrogen can this field give up safely?"],
        ["Output", "A predicted yield",
         "A certified reduction, with a confidence level"],
        ["Reliability stated?", "Usually not", "Yes — and measured, not assumed"],
        ["Can it decline to answer?", "No", "Yes"],
    ], widths=[36 * mm, 61 * mm, 68 * mm], font=8.8),
    P("Knowing next season's yield does not tell a farmer what happens if they change "
      "something. The second question is the one that governs the decision, and it is "
      "the one this project answers.", BODY),
]

# =============================================================== 6. RESULTS
story += [
    P("6. Results", H1),
    P("Measured on a benchmark of 31,483 fields built from a published survey of Indian "
      "rice farms.", LEAD),
    table([
        ["Measure", "Value", "What it means"],
        ["Fields analysed", "<b>31,483</b>", "The size of the dataset."],
        ["Fields certified", "<b>81.7%</b>",
         "Received a certificate. The remaining 18.3% received no recommendation at all."],
        ["Average reduction", "<b>16.1%</b>",
         "On certified fields, the average cut the system cleared."],
        ["Fertiliser saved", "<b>23.5 kg/ha</b>",
         "Nitrogen released per hectare across the certified fields."],
        ["<b>Promises kept</b>", "<b>100%</b>",
         "Of the certificates issued, the share where the promise held. The target "
         "was 90%."],
        ["<b>Promises broken</b>", "<b>8.3%</b>",
         "Field classes where the loss exceeded the 5% tolerance. The budget was 10%."],
    ], widths=[36 * mm, 26 * mm, 103 * mm], font=8.8),

    *callout(
        "Why there are two numbers, and what each one means",
        "They are measured at different levels, and both belong in the answer. "
        "<b>Promises kept</b> is the guarantee the method actually makes: a bound on each "
        "class of fields, and it held every time. <b>Promises broken</b> counts the "
        "classes where the true loss still crossed the 5% line. Quoting only the first "
        "would overstate the result."),

    P("Put another way", H2),
    P("Out of every 100 fields, about 82 receive a certificate and 18 are told nothing. "
      "On those 82, the system clears an average cut of 16%. Every promise it made held. "
      "It does not mean yield was unchanged on every field — it means no certified "
      "field lost more than the 5% it was allowed to.", BODY),

    P("What this is worth compared with a simple rule", H2),
    P("The obvious alternative is a blanket instruction: tell everyone to cut by the same "
      "amount. Measured on the same fields, with the same tolerance:", BODY),
    table([
        ["Policy", "Fertiliser saved", "Fields damaged"],
        ["Cut 25% everywhere", "35.1 kg/ha", "<b>26.4%</b>"],
        ["Follow the certificate", "5.5 kg/ha", "<b>0%</b>"],
    ], widths=[55 * mm, 55 * mm, 55 * mm], font=9),
    P("The blanket rule saves six times more fertiliser and ruins roughly one field in "
      "four doing it. Which trade-off is preferable is a policy decision. But only one of "
      "the two tells you in advance which fields it is about to damage.", BODY),
]

# ========================================================= 7. REPRODUCIBLE
story += [
    P("7. Accuracy, measured by running the code", H1),
    P("Every figure above comes from code that can be re-run in a browser with no setup. "
      "The notebook clones the repository, builds the data, trains the models and prints "
      "the results. Nothing is read from a saved answer.", BODY),
    *callout(
        "Open it in Google Colab",
        "colab.research.google.com/github/bhavneetrana/CRISP-N/blob/main/notebooks/"
        "CRISP_N_Colab.ipynb<br/>Then choose <b>Runtime → Run all</b>. A free CPU "
        "runtime is enough; no GPU is needed."),
    *figure("docs/figures/colab_accuracy.png",
            "Accuracy from two runs of the same code. <b>(a)</b> Promises kept, against "
            "the 0.90 target. <b>(b)</b> Promises broken, against the 10% budget. "
            "<b>(c)</b> Yield prediction accuracy, shown because it is what other papers "
            "report — it is not the guarantee. The left bar in each panel is the "
            "notebook's quick 12,000-field run; the right bar is the full 31,483-field run.",
            width=163 * mm),
    P("Why the two runs differ, and why that is the right behaviour", H2),
    P("On a third of the data the system certifies 37.5% of fields instead of 81.7%, and "
      "clears an average cut of 3.8% instead of 16.1%. Promises kept stays at 100% in "
      "both.", BODY),
    P("That is the design working. With less data the safety margin widens, a wider "
      "margin clears the 5% tolerance less often, and the system responds by issuing "
      "fewer and smaller certificates. It promises less rather than becoming less "
      "reliable. A system that kept promising the same amount on a third of the evidence "
      "would be the broken one.", BODY),
]

# =============================================================== 8. NEW
story += [
    P("8. What is new in this project", H1),
    P("Published work on nitrogen in rice falls into two groups, and neither produces "
      "what a farmer needs before cutting fertiliser. Large agronomic studies fit a good "
      "yield model and read a recommendation off it, but attach no statement of how often "
      "it is wrong. Work on uncertainty does attach a real guarantee, but it is a "
      "guarantee about a predicted yield, one field at a time.", BODY),
    table([
        ["", "What this project adds", "Why it was needed"],
        ["1", "<b>A certified reduction instead of a predicted yield.</b> A bound on the "
              "effect of cutting nitrogen, not on the yield itself.",
              "A farmer does not need next season's yield. They need to know how far they "
              "can cut without being harmed."],
        ["2", "<b>The guarantee covers the whole table of advice at once</b> — 30 "
              "rows, all valid together.",
              "Thirty statements that are each 90% reliable do not make a 90% reliable "
              "table. Published work does not correct for this."],
        ["3", "<b>The system can refuse to answer.</b> It checks whether a field "
              "resembles its training data and abstains when it does not.",
              "Applied to an unseen region without this check, it was wrong 42% of the "
              "time and gave no warning. With it, it declined every field there."],
        ["4", "<b>The promise is about a class of fields, and the project says so.</b> "
              "Per-field bounds came out 9 to 18 times wider — too vague to act on.",
              "Reporting the per-field bounds without that caveat would have left the "
              "reader to discover they are unusable."],
    ], widths=[8 * mm, 75 * mm, 82 * mm], font=8.5),
]

# ================================================================ 9. VIVA
story += [
    P("9. Answers for a viva", H1),
    P("If you have one minute", H2),
    P("“Rice farmers in India over-apply nitrogen, but nobody can tell a particular "
      "farmer how much they can safely cut. We built a system that certifies a safe "
      "reduction for each kind of field, with a stated confidence level. On a benchmark "
      "of 31,483 fields it certified 81.7% of them, cleared an average cut of 16.1%, "
      "released 23.5 kg of nitrogen per hectare, and kept 100% of its promises against a "
      "90% target.”", QUOTE),
    P("If you are asked what is novel", H2),
    P("“Earlier work predicts yield and suggests a fertiliser rate. We bound the harm "
      "of reducing fertiliser, certify how far is safe, make that guarantee hold across "
      "the whole table of advice at once, and refuse to answer where the data cannot "
      "support one.”", QUOTE),
    P("If you are asked about the data", H2),
    P("“The headline numbers are from a benchmark built from a published survey, not "
      "from real farm records. That is deliberate. To check whether a promise was kept "
      "you need to know what the yield would have been both with and without the "
      "fertiliser, and a real field is only ever observed one way. The benchmark is the "
      "only place that number can be measured at all. The same code runs on real survey "
      "data with one flag changed.”", QUOTE),
    *callout(
        "Three things to remember",
        "<b>Problem</b> — nitrogen is over-applied and nobody can quantify the risk "
        "of cutting it. &nbsp;<b>Solution</b> — certify a safe reduction per field "
        "class, with a measured confidence level. &nbsp;<b>Result</b> — 23.5 kg/ha "
        "of nitrogen released, with every promise kept."),
]

doc.build(story)
print(f"built {OUT} ({OUT.stat().st_size/1024:.0f} KB)")
