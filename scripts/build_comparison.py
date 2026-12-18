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
OUT = ROOT / "docs" / "v1" / "CRISP-N_Accuracy_Comparison.pdf"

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


def figure(name, caption, width=140 * mm, base="results/figures"):
    p = ROOT / base / name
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
NR = "<font color='#8a9a90'><i>not given in the paper</i></font>"

# ===================================================================== COVER
story += [
    Spacer(1, 22 * mm),
    P("How accurate is it?", TITLE),
    Spacer(1, 3 * mm),
    P("CRISP-N compared with the four published papers<br/>behind the data it uses",
      SUBTITLE),
    Spacer(1, 46 * mm),
    table([
        ["Project", "<b>CRISP-N</b> — certifying how far rice nitrogen can safely be cut"],
        ["Author", "Mikee · B.Tech CSE (AI/ML), Galgotias University"],
        ["Code", "github.com/bhavneetrana/CRISP-N"],
        ["Check it yourself", "notebooks/CRISP_N_Colab.ipynb — runs in a browser, "
                              "prints every number in this document"],
    ], widths=[34 * mm, 131 * mm], header=False, font=9.4, pad=6),
    NextPageTemplate("body"),
    PageBreak(),
]

# ============================================================ THE SHORT ANSWER
story += [
    P("If you read one page, read this one", H1),
    P("Our project does not do the same job as the papers we compare against. So "
      "“who is more accurate” is the wrong question. Here is the right one, "
      "and the answer.", LEAD),

    P("What everyone else built", H2),
    P("They built models that <b>guess the yield</b>. You give the model a field, it "
      "tells you how much rice that field will produce. Then a farmer looks at the guess "
      "and decides how much fertiliser to use.", BODY),

    P("What we built", H2),
    P("We built something that answers a different question: <b>how much fertiliser can "
      "this field lose before the crop actually suffers?</b> And it comes with a promise "
      "attached — a number saying how often that answer is right.", BODY),

    P("The three numbers that matter", H2),
    table([
        ["Number", "What it means", "Result"],
        ["<b>Promises kept</b>",
         "We promise the crop will not lose more than 5% yield. How often did that hold?",
         "<b>100%</b><br/>(we only promised 90%)"],
        ["<b>Promises broken</b>",
         "How often did we say “safe to cut” and the crop suffered anyway?",
         "<b>8.3%</b><br/>(we allowed up to 10%)"],
        ["<b>Fertiliser saved</b>",
         "On the fields we cleared, how much nitrogen did farmers not have to buy?",
         "<b>23.5 kg<br/>per hectare</b>"],
    ], widths=[32 * mm, 94 * mm, 39 * mm], font=8.8),

    P("The one comparison that is actually fair", H2),
    P("Only one of the four papers measures the same kind of thing we do. Khan et al. "
      "(2026) also attach a promise to their answer, and aim for the same 90% target.",
      BODY),
    table([
        ["", "Khan et al. 2026", "CRISP-N"],
        ["Promises kept (target 90%)", "91.2%", "<b>100%</b>"],
        ["Promise is about…", "what the yield <i>will be</i>",
         "<b>what happens <i>if you cut</i></b>"],
        ["Holds for a whole table of advice?", "no — one row at a time",
         "<b>yes — all 30 rows at once</b>"],
    ], widths=[62 * mm, 50 * mm, 53 * mm], font=8.8),
    P("The second row is the real difference. Knowing what your yield will be does not "
      "tell you what happens if you change something. Ours answers the change.", BODY),

    *callout(
        "And the honest part",
        "We are <b>not</b> claiming to be more accurate than these papers. We measured "
        "our main numbers on a simulated farm, not on real farmer records. Section 4 "
        "explains why — and it is a real reason, not an excuse."),
    *figure("accuracy_comparison.png",
            "The comparison in one picture. <b>(a)</b> The one directly comparable number: "
            "how often each method's promise held, against the same 0.90 target. "
            "<b>(b)</b> Yield prediction accuracy \u2014 same metric, different data, so the "
            "taller bar is not the better model. Hatched rows are papers that publish no "
            "yield R<super>2</super>; nothing was estimated for them. Sources in section 10.",
            width=150 * mm, base="docs/figures"),
]

# ==================================================================== GLOSSARY
story += [
    P("Six words you will see", H1),
    table([
        ["Word", "What it actually means"],
        ["<b>Yield</b>", "How much rice a field produces, in tonnes per hectare."],
        ["<b>Nitrogen (N)</b>",
         "The main nutrient in urea fertiliser. Too little and the crop is small. Too "
         "much is wasted money and pollution."],
        ["<b>Certificate</b>",
         "Our output. It says: <i>on this kind of field you can cut nitrogen by X% and "
         "the crop will still be fine.</i>"],
        ["<b>Coverage</b>",
         "Promises kept. Out of all certificates we issued, the share where the crop "
         "really was fine."],
        ["<b>False certification</b>",
         "Promises broken. The share where we said “safe” and the crop lost "
         "more than 5%."],
        ["<b>R<super>2</super></b> (“R squared”)",
         "A score from 0 to 1 for how well a model guesses yield. 1 is perfect. 0.5 means "
         "it explains half of why fields differ."],
    ], widths=[34 * mm, 131 * mm], font=8.8),
]

# ================================================== WHY NOT ONE SIMPLE TABLE
story += [
    P("1. Why there is no single league table", H1),
    P("The obvious thing to make would be one table with every paper's accuracy, and ours "
      "at the bottom. We did not make it, for three reasons.", BODY),

    *bullets([
        "<b>They measure different things.</b> One paper scores how well it sorts fields "
        "into efficiency groups. One scores how well it guesses yield. One scores how "
        "often its safety margin holds. Putting 85% next to 0.90 next to 0.42 in one "
        "column would look like a ranking. It would not be one.",
        "<b>They use different data.</b> Ten thousand rows from a public dataset. One "
        "89-hectare farm in Greece. Sixteen thousand real farmer records from India. A "
        "model scoring well on easy data is not better than one scoring lower on hard "
        "data.",
        "<b>Half the numbers were never published.</b> Two of the four papers do not "
        "report the yield score at all. We could have filled those cells with a guess. "
        "We left them marked instead.",
    ]),
    *callout(
        "So what did we do?",
        "We grouped the numbers by how fairly they can be compared. Section 3 has the one "
        "genuine like-for-like comparison. Section 4 has a same-metric-different-data "
        "comparison, with a warning attached. Section 5 compares what each method can "
        "<i>do</i>, which is where the real difference shows up."),
]

# ================================================= WHAT EACH PAPER REPORTS
story += [
    P("2. What each paper actually reports", H1),
    P("These are the published numbers, read from the papers themselves. Blank cells mean "
      "the paper does not give that number — not that we could not find it.", BODY),
    table([
        ["Paper", "What it does", "Its headline score", "Data"],
        ["<b>Coggins et al.</b><br/>2025, <i>Nature Sustainability</i>",
         "Sorts fields into nitrogen-efficiency groups",
         "<b>82–88%</b> correct<br/>sorting",
         "31,483 monsoon fields<br/>(28,865 after cleaning)"],
        ["<b>Nayak et al.</b><br/>2024, <i>Nature Communications</i>",
         "Guesses yield from farm and weather data",
         "explains <b>29–52%</b><br/>of why yields differ",
         "15,876 real farmer<br/>records, India"],
        ["<b>Khan et al.</b><br/>2026, <i>Frontiers in Plant Sci.</i>",
         "Guesses yield <i>and</i> attaches a safety margin",
         "<b>91.2%</b> promises kept<br/>(target 90%)",
         "10,000 rows,<br/>public dataset"],
        ["<b>Iatrou et al.</b><br/>2026, <i>Remote Sensing</i>",
         "Maps nitrogen need from satellite images",
         NR,
         "one 89-hectare farm<br/>in Greece"],
        ["<b>CRISP-N</b><br/>this project",
         "Certifies how far nitrogen can be cut safely",
         "<b>100%</b> promises kept<br/>(target 90%)",
         "31,483 simulated fields<br/>built from Coggins"],
    ], widths=[39 * mm, 44 * mm, 41 * mm, 41 * mm], font=8.0),
    P("Look down the third column. Four different kinds of number. That is the whole "
      "problem with ranking them.", BODY),
]

# ======================================================= THE FAIR COMPARISON
story += [
    P("3. The one fair comparison", H1),
    P("Khan et al. is the closest paper to ours. Both of us attach a promise to our "
      "answer, both aim for 90%, and both are allowed to say “I don't know”. So "
      "these numbers can sit side by side honestly.", BODY),
    table([
        ["", "Khan et al. 2026", "CRISP-N", "Who is better?"],
        ["Promises kept", "0.912", "<b>1.000</b>", "us, clearly"],
        ["At a target of", "0.90", "0.90", "same bar"],
        ["Said “I don't know”", "18.4%", "18.3%", "basically equal"],
        ["Promise is about", "the yield it predicts",
         "<b>the effect of cutting N</b>", "us — harder problem"],
        ["Covers a whole table at once", "no", "<b>yes, 30 rows</b>", "us"],
        ["Tested on", "a public dataset", "a simulated farm",
         "<b>them</b> — real data"],
    ], widths=[42 * mm, 38 * mm, 42 * mm, 43 * mm], font=8.4),

    P("Why “one row at a time” is a real problem", H2),
    P("Imagine you flip a coin that lands heads 90% of the time. Flip it once and you will "
      "probably get heads. Flip it thirty times and you will almost certainly get at least "
      "one tail.", BODY),
    P("That is what happens when you issue thirty pieces of advice, each 90% reliable on "
      "its own. The table as a whole is far less than 90% reliable. We correct for this. "
      "The papers we compared against do not — and as far as we can tell, nobody in "
      "this area does.", BODY),
    *callout(
        "Read the last row too",
        "Khan et al. tested on a real dataset. We tested on a simulated one. That is a "
        "point in their favour and we are not hiding it. The next section explains why we "
        "had no choice."),
]

# =========================================================== SIMULATED DATA
story += [
    P("4. Why our main numbers come from a simulated farm", H1),
    P("This is the first question a reviewer will ask, so here is the answer plainly.",
      LEAD),
    P("To check whether a promise was kept, you need to know what <i>would</i> have "
      "happened. We promise that cutting nitrogen by 20% will not cost more than 5% of "
      "the yield. To check that, you need to know this field's yield <b>both</b> with the "
      "fertiliser and without it.", BODY),
    P("A real field only ever gets one of the two. The farmer either cut the nitrogen or "
      "did not. The other number does not exist anywhere, for any field, in any dataset "
      "in the world.", BODY),
    *callout(
        "So the simulation is not a shortcut",
        "It is the only place where “promises kept” can be measured at all. "
        "Build a farm where you know the true answer, run the method on it, and count how "
        "often it was right. That is what the 100% figure is."),
    P("The same code also runs on real survey data with one flag changed. On real data we "
      "can report how much nitrogen was saved — but not coverage, because there is "
      "nothing to check it against.", BODY),

    P("Our yield score, and why it does not mean what it looks like", H2),
    table([
        ["Model", "Tested on", "R<super>2</super>", "Error (RMSE)"],
        ["Nayak et al. 2024", "real farmer records", "0.29 – 0.52", NR],
        ["Khan et al. 2026", "public dataset", NR, "1.531 t/ha"],
        ["Coggins et al. 2025", "real survey", NR, NR],
        ["<b>CRISP-N</b>", "simulated fields", "<b>0.591</b>", "<b>0.760 t/ha</b>"],
    ], widths=[42 * mm, 48 * mm, 36 * mm, 39 * mm], font=8.6),
    *callout(
        "0.591 does not beat 0.29–0.52",
        "Our fields are simulated, so we chose how messy they are. Nayak et al. used real "
        "farmer-reported yields, which carry mistakes in memory, in plot size and in "
        "unrecorded field work. <b>A higher score on easier data is not a better model.</b> "
        "Anyone who tells you otherwise is misreading the table.",
        tone=WARN, bg=WARNBG),
    P("One more thing worth knowing: our simulated fields have built-in randomness of "
      "about 0.45–0.50 t/ha that no model could ever predict. Our error is 0.760, "
      "roughly 1.8 times that floor. So there is still room for a better yield model — "
      "we are not pretending otherwise.", BODY),
]

# ============================================================== CAPABILITIES
story += [
    P("5. What each method can actually do", H1),
    P("This is where the difference shows up. Not in the scores — in the list of "
      "things each method is able to tell you.", BODY),
    table([
        ["Can it…", "Coggins", "Nayak", "Khan", "Iatrou", "<b>CRISP-N</b>"],
        ["Guess the yield", "yes", "yes", "yes", "yes", "yes"],
        ["Suggest a nitrogen rate", "yes", "yes", "yes", "yes", "yes"],
        ["Attach a promise to that advice", "no", "no", "<b>yes</b>", "no", "<b>yes</b>"],
        ["Promise about the <i>effect of cutting</i>", "no", "no", "no", "no",
         "<b>yes</b>"],
        ["Keep the promise across a whole table", "no", "no", "no", "no", "<b>yes</b>"],
        ["Say “I don't know” on unfamiliar fields", "no", "no", "<b>yes</b>",
         "no", "<b>yes</b>"],
        ["Refuse a whole new region it cannot handle", "no", "no", "no", "no",
         "<b>yes</b>"],
    ], widths=[62 * mm, 19 * mm, 19 * mm, 19 * mm, 19 * mm, 27 * mm], font=8.0,
        align={1: "CENTER", 2: "CENTER", 3: "CENTER", 4: "CENTER", 5: "CENTER"}),
    P("The bottom four rows are the contribution. Everything above them already existed.",
      BODY),

    P("Why “refusing” matters more than it sounds", H2),
    P("We tested the method on a region it had never seen. Without the refusal check it "
      "kept giving confident advice — and <b>42% of those certificates were wrong</b>. "
      "It never warned anyone. It just carried on being wrong politely.", BODY),
    P("With the check switched on, it refused every single field in that region. Zero "
      "advice, zero wrong advice. A method that knows when to stay quiet is worth more "
      "than one that is confident everywhere.", BODY),
]

# ================================================================= AGREEMENT
story += [
    P("6. Where we agree with the published work", H1),
    P("A new method that disagrees with everyone is usually broken. So it is worth saying "
      "that on the main question, we land in the same place.", BODY),
    table([
        ["Finding", "Published work", "CRISP-N"],
        ["Indian rice gets more nitrogen than it needs",
         "yes — all four papers", "yes"],
        ["Roughly how much is spare",
         "about 18 kg/ha (Coggins)", "<b>23.5 kg/ha</b>"],
        ["The right cut differs field by field", "yes", "yes"],
        ["A single blanket rule is a bad idea", "yes", "yes — measured below"],
    ], widths=[62 * mm, 52 * mm, 51 * mm], font=8.6),
    P("Two independent methods landing on 18 and 23.5 kg per hectare is agreement, not "
      "conflict. What we add is knowing <i>which fields</i> the spare nitrogen is on.",
      BODY),
]

# ================================================================ REPRODUCE
story += [
    P("7. Check every number yourself", H1),
    P("Every figure for CRISP-N in this document comes from code you can run in a browser. "
      "No installing anything.", BODY),
    *callout(
        "Open it in Google Colab",
        "colab.research.google.com/github/bhavneetrana/CRISP-N/blob/main/notebooks/"
        "CRISP_N_Colab.ipynb<br/>Then click <b>Runtime → Run all</b> and wait about "
        "ten minutes. It downloads the code, builds the fields, trains the models and "
        "prints the table below. Nothing is loaded from a saved answer."),
    P("The notebook uses 12,000 fields so it finishes quickly. The main run uses 31,483. "
      "Both are shown, because the gap between them is interesting.", BODY),
    table([
        ["Measured", "Quick run<br/>12,000 fields", "Main run<br/>31,483 fields",
         "What it means"],
        ["Yield R<super>2</super>", "0.575", "0.591", "guessing accuracy"],
        ["Yield error", "0.774 t/ha", "0.760 t/ha", "guessing error"],
        ["<b>Promises kept</b>", "<b>100%</b>", "<b>100%</b>", "target was 90%"],
        ["<b>Promises broken</b>", "<b>0%</b>", "<b>8.3%</b>", "allowed up to 10%"],
        ["Rows of advice covered", "23", "30", "all valid together"],
        ["Fields cleared to cut", "37.5%", "81.7%", "the rest got no advice"],
        ["Average cut allowed", "3.8%", "16.1%", "of nitrogen used"],
        ["Fertiliser saved", "5.5 kg/ha", "23.5 kg/ha", ""],
        ["<b>Cut too much</b>", "<b>0%</b>", "<b>9.1%</b>", "the dangerous mistake"],
        ["Cut too little", "94.0%", "76.7%", "the safe mistake"],
        ["Time to run", "33 sec", "808 sec", ""],
    ], widths=[40 * mm, 32 * mm, 32 * mm, 61 * mm], font=8.3),

    P("Read both columns, not the nicer one", H2),
    P("With a third of the data, the method clears less than half as many fields and "
      "allows a quarter of the cut. That is not a failure. With less data it is less sure, "
      "so it <b>promises less</b> — but it still keeps every promise it makes. "
      "Promises kept stays at 100% in both columns.", BODY),
    P("A method that kept promising the same amount on less data would be the broken one.",
      BODY),

    P("The comparison that makes the point", H2),
    P("Same 12,000 fields. Same 5% limit on acceptable loss. The only difference is "
      "whether a tested promise is attached.", BODY),
    table([
        ["What the farmer does", "Cut", "Fertiliser saved", "Average loss",
         "Fields damaged"],
        ["Nothing — carry on", "0%", "0 kg/ha", "0.00%", "0%"],
        ["Cut 25% everywhere", "25%", "35.1 kg/ha", "3.70%", "<b>26.4%</b>"],
        ["Follow our certificate", "3.8%", "5.5 kg/ha", "0.56%", "<b>0%</b>"],
    ], widths=[46 * mm, 20 * mm, 32 * mm, 29 * mm, 38 * mm], font=8.4),
    P("Cutting 25% everywhere saves six times more fertiliser — and damages one "
      "field in four doing it. Ours saves less and damages none. Which you prefer is a "
      "choice. But only one of the two tells you in advance which fields it is about to "
      "ruin.", BODY),
]

# ================================================================= WHAT'S NEW
story += [
    P("8. What is new in this project", H1),
    P("Everything above answers “how accurate”. This answers the question a "
      "teacher or reviewer asks next: <b>what did you do that nobody had done?</b>", LEAD),

    P("What already existed", H2),
    *bullets([
        "<b>Big farm studies</b> (Coggins, Nayak) train a good model on thousands of "
        "fields and read a fertiliser recommendation off it. The models are solid. But "
        "the advice comes with nothing attached — no statement of how often it is "
        "wrong, and no list of fields where it should not be used.",
        "<b>Safety-margin work</b> (Khan) does attach a real promise. But the promise is "
        "about the <i>predicted yield</i>, for one field at a time. Knowing what your "
        "yield will be does not tell you what happens if you change the fertiliser.",
    ]),
    P("The gap between those two is this whole project.", BODY),

    P("The four things we added", H2),
    table([
        ["", "What we added", "Why it was needed"],
        ["1", "<b>We certify a safe cut, not a predicted yield.</b> For each kind of "
              "field we report the biggest nitrogen reduction whose real yield cost stays "
              "under 5%.",
              "A farmer does not need next season's yield. They need to know how far they "
              "can cut without getting hurt. No earlier paper puts a tested bound on "
              "that."],
        ["2", "<b>The promise covers the whole advice table at once.</b> Thirty rows, all "
              "valid together — not thirty separate 90% promises.",
              "Thirty promises that are each 90% reliable are not a 90% reliable table. "
              "Nobody in this area corrects for it."],
        ["3", "<b>The method can refuse to answer.</b> It checks whether a new field "
              "looks like anything it was trained on, and stays quiet if not.",
              "Moved to a new region without this check it was wrong 42% of the time and "
              "never said so. With it: refused everything, got nothing wrong."],
        ["4", "<b>We say out loud that the promise is about a group, not your exact "
              "field.</b> Per-field promises came out 9 to 18 times wider — too vague "
              "to use.",
              "An honest negative result. Most papers would have shown the per-field "
              "numbers and let the reader work out they are useless."],
    ], widths=[8 * mm, 78 * mm, 79 * mm], font=8.2),

    P("In one sentence", H2),
    P("Earlier work predicts yield and suggests a fertiliser rate. CRISP-N puts a tested "
      "limit on the damage of cutting fertiliser, says how far is safe, and refuses to "
      "answer where the data cannot support one.", QUOTE),
]

# ============================================================== NOT CLAIMED
story += [
    P("9. What we are not claiming", H1),
    P("Worth stating directly, so nobody has to catch it.", BODY),
    table([
        ["We do <b>not</b> claim", "Because"],
        ["That CRISP-N is more accurate than these four papers",
         "They measure different things on different data. Two of them do not publish a "
         "comparable number at all."],
        ["That our 0.591 yield score beats Nayak's 0.29–0.52",
         "Ours is on simulated fields we designed. Theirs is on real farmer reports, which "
         "are much messier. Easier data, higher score."],
        ["That the method is validated on real farms",
         "Not yet. Promises-kept cannot be measured on real data, because the "
         "“what if we had cut” yield is never observed."],
        ["That a farmer should use this tomorrow",
         "It is a research prototype. It needs a field trial before anyone acts on it."],
    ], widths=[62 * mm, 103 * mm], font=8.6),
    *callout(
        "What we do claim",
        "A different kind of output, with a tested promise attached: a limit on the harm "
        "of cutting nitrogen, valid across the whole advice table at once, that refuses to "
        "answer where the data cannot support one. Not a better score on the same task — "
        "a different task."),
]

# ================================================================== SOURCES
story += [
    P("10. Where every number came from", H1),
    table([
        ["Number used", "Source"],
        ["82–88% correct sorting; 31,483 fields (28,865 after cleaning); yield score "
         "not published",
         "Coggins, S. et al. (2025). Data-driven strategies to improve nitrogen use "
         "efficiency of rice farming in South Asia. <i>Nature Sustainability</i> 8(1), "
         "22–33. doi:10.1038/s41893-024-01496-3 — Figure 5 and Methods"],
        ["Explains 29% (Odisha) to 52% (Andhra Pradesh) of yield differences; 15,876 "
         "field-year records",
         "Nayak, H. S. et al. (2024). Context-dependent agricultural intensification "
         "pathways to increase rice production in India. <i>Nature Communications</i> 15, "
         "8403. doi:10.1038/s41467-024-52448-6"],
        ["0.912 promises kept at a 90% target, 0.963 at 95%; refused 18.4% and 27.9%; "
         "error 1.531 t/ha; 10,000 rows",
         "Khan, A. et al. (2026). Smart sensing-enabled risk-aware nitrogen prescriptions "
         "via conformal profit bounds for precision agriculture. <i>Frontiers in Plant "
         "Science</i> 17, 1821003. doi:10.3389/fpls.2026.1821003"],
        ["89.2 hectares, 4,884 plot records, 2017–2021",
         "Iatrou, M. et al. (2026). <i>Remote Sensing</i> 18(3), 420. "
         "doi:10.3390/rs18030420 — Methods. The results section was not retrievable, "
         "so its scores are left blank above."],
        ["Every CRISP-N number",
         "Reproduced start to finish by notebooks/CRISP_N_Colab.ipynb (section 7). The "
         "main-run figures are in results/report.json and the CSV files beside it; the "
         "yield scores are a 5-fold cross-validated fit."],
    ], widths=[62 * mm, 103 * mm], font=8.0),
    Spacer(1, 8),
    P("Figures credited to the published papers were read from those papers while writing "
      "this. Check each against the publisher's own page before you submit — page "
      "numbers and DOIs especially.", SMALL),
]

doc.build(story)
print(f"built {OUT} ({OUT.stat().st_size/1024:.0f} KB)")
