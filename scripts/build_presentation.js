// Build the project presentation:  node scripts/build_presentation.js
const pptxgen = require("pptxgenjs");
const path = require("path");

const FIG = path.join(__dirname, "..", "docs", "figures");

const THEME = {
  name: "CRISP-N Academic",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "17211C", lt1: "FFFFFF", dk2: "1E4034", lt2: "F1F6F3",
    accent1: "157F54", accent2: "8FC3AB", accent3: "8A6A1F",
    accent4: "5A6B62", accent5: "2C5F4F", accent6: "C9DCD3",
    hlink: "157F54", folHlink: "5A6B62",
  },
};

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";            // 13.3 x 7.5
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.author = "Bhavneet Rana";
pres.title = "CRISP-N";
pres.subject = "Certified safe nitrogen reduction in rice";
const C = pres.SchemeColor;

const FOOT = "B. Rana  |  Certified Safe Nitrogen Reduction in Rice";

// ------------------------------------------------------------------ layouts
pres.defineSlideMaster({
  title: "TITLE_SLIDE", background: { color: THEME.colors.dk2 },
  objects: [
    { rect: { x: 0, y: 0, w: 13.3, h: 7.5, fill: { color: THEME.colors.dk2 } } },
    { placeholder: { options: { name: "title", type: "title", x: 0.9, y: 1.75, w: 11.5,
        h: 1.6, fontSize: 36, bold: true, color: C.background1, align: "center" }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 1.4, y: 3.5, w: 10.5,
        h: 3.1, fontSize: 15, color: THEME.colors.accent2, align: "center" }, text: "" } },
  ],
});

pres.defineSlideMaster({
  title: "CONTENT", background: { color: C.background1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.62, y: 0.42, w: 12.1,
        h: 0.78, fontSize: 28, bold: true, color: THEME.colors.dk2, align: "left" }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.62, y: 1.38, w: 12.1,
        h: 5.3, fontSize: 15, color: C.text1, align: "left" }, text: "" } },
    { text: { text: FOOT, options: { x: 0.62, y: 6.92, w: 9.4, h: 0.32, fontSize: 9,
        color: THEME.colors.accent4, isTextBox: true, margin: 0 } } },
    { slideNumber: { x: 12.1, y: 6.92, w: 0.62, h: 0.32, fontSize: 9,
        color: THEME.colors.accent4, align: "right" } },
  ],
});

pres.defineSlideMaster({
  title: "TITLE_ONLY", background: { color: C.background1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.62, y: 0.42, w: 12.1,
        h: 0.78, fontSize: 28, bold: true, color: THEME.colors.dk2, align: "left" }, text: "" } },
    { text: { text: FOOT, options: { x: 0.62, y: 6.92, w: 9.4, h: 0.32, fontSize: 9,
        color: THEME.colors.accent4, isTextBox: true, margin: 0 } } },
    { slideNumber: { x: 12.1, y: 6.92, w: 0.62, h: 0.32, fontSize: 9,
        color: THEME.colors.accent4, align: "right" } },
  ],
});

pres.defineSlideMaster({
  title: "CLOSING", background: { color: THEME.colors.dk2 },
  objects: [
    { rect: { x: 0, y: 0, w: 13.3, h: 7.5, fill: { color: THEME.colors.dk2 } } },
    { placeholder: { options: { name: "title", type: "title", x: 0.9, y: 2.9, w: 11.5,
        h: 1.5, fontSize: 44, bold: true, color: C.background1, align: "center" }, text: "" } },
  ],
});

// ------------------------------------------------------------------ helpers
const bullets = (items, opt = {}) =>
  items.map((t, i) => {
    const o = { bullet: true, breakLine: i < items.length - 1,
                paraSpaceAfter: opt.gap === undefined ? 9 : opt.gap };
    if (typeof t === "string") return { text: t, options: o };
    return { text: t.text, options: Object.assign({}, o, t.options,
             { indentLevel: t.level || 0, bullet: true,
               breakLine: i < items.length - 1 }) };
  });

const tableHead = (cells) =>
  cells.map((t) => ({ text: t, options: { bold: true, color: "FFFFFF",
    fill: { color: THEME.colors.dk2 }, fontSize: 12, margin: 5 } }));

const tableOpts = (extra = {}) => Object.assign({
  border: { type: "solid", pt: 0.5, color: THEME.colors.accent6 },
  fontSize: 11.5, color: THEME.colors.dk1, valign: "top", margin: 5,
  autoPage: false,
}, extra);

const stat = (slide, x, y, w, value, label, color) => {
  slide.addText(value, { x, y, w, h: 0.78, fontSize: 40, bold: true,
    color: color || THEME.colors.accent1, align: "center", isTextBox: true, margin: 0 });
  slide.addText(label, { x, y: y + 0.76, w, h: 0.62, fontSize: 11.5,
    color: THEME.colors.accent4, align: "center", isTextBox: true, margin: 0 });
};

// ====================================================================== 1
pres.addSection({ title: "Title" });
let s = pres.addSlide({ masterName: "TITLE_SLIDE", sectionTitle: "Title" });
s.addText("A Conformal Certification Approach for\nSafe Nitrogen Reduction in Rice Cultivation",
  { placeholder: "title", fontSize: 32 });
s.addText([
  { text: "Presented by", options: { fontSize: 13, breakLine: true, color: THEME.colors.accent2 } },
  { text: "Bhavneet Rana", options: { fontSize: 20, bold: true, color: "FFFFFF", breakLine: true } },
  { text: "23SCSE1180215", options: { fontSize: 13, color: THEME.colors.accent2, breakLine: true } },
  { text: " ", options: { fontSize: 8, breakLine: true } },
  { text: "Abhinav Kumar", options: { fontSize: 17, bold: true, color: "FFFFFF", breakLine: true } },
  { text: "Contributor", options: { fontSize: 12, color: THEME.colors.accent2, breakLine: true } },
  { text: " ", options: { fontSize: 10, breakLine: true } },
  { text: "B.Tech, Computer Science and Engineering (AI & ML)", options: { fontSize: 13, color: THEME.colors.accent2, breakLine: true } },
  { text: "School of Computing Science and Engineering", options: { fontSize: 13, color: THEME.colors.accent2, breakLine: true } },
  { text: "Galgotias University, Greater Noida", options: { fontSize: 13, color: THEME.colors.accent2 } },
], { placeholder: "body" });
s.addNotes("Introduce the problem in one line: Indian rice gets more nitrogen than it needs, and nobody can tell an individual farmer how much they can safely cut.");

// ====================================================================== 2
pres.addSection({ title: "Contents" });
s = pres.addSlide({ masterName: "TITLE_ONLY", sectionTitle: "Contents" });
s.addText("Contents", { placeholder: "title" });
const toc = [
  ["1.", "Introduction & Background", "Introduction · Problem Statement · Why QRS-level precision matters"],
  ["2.", "Literature & Gaps", "Literature Review · Limitations of Existing Methods"],
  ["3.", "Proposed Methodology", "Project Workflow · Algorithm Overview · Hyperparameters"],
  ["4.", "Experiments & Results", "Dataset & Setup · Evaluation Protocol · Results & Runtime"],
  ["5.", "Discussion", "Advantages · Limitations & Future Scope"],
  ["6.", "Conclusion & Publication", "Conclusion · Publication Plan · References"],
];
toc[0][2] = "Introduction · Problem Statement · Why Safe Reduction Matters";
toc.forEach((row, i) => {
  const y = 1.45 + i * 0.87;
  s.addText(row[0], { x: 0.75, y, w: 0.55, h: 0.5, fontSize: 19, bold: true,
    color: THEME.colors.accent1, isTextBox: true, margin: 0 });
  s.addText(row[1], { x: 1.35, y: y - 0.03, w: 5.0, h: 0.42, fontSize: 16, bold: true,
    color: THEME.colors.dk2, isTextBox: true, margin: 0 });
  s.addText(row[2], { x: 6.35, y: y + 0.02, w: 6.3, h: 0.46, fontSize: 11.5,
    color: THEME.colors.accent4, isTextBox: true, margin: 0 });
});

// ====================================================================== 3
pres.addSection({ title: "Introduction & Background" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Introduction & Background" });
s.addText("Introduction", { placeholder: "title" });
s.addText(bullets([
  "Nitrogen fertiliser is the input that governs rice yield, and across the Indo-Gangetic Plain it is applied well beyond what the crop can take up.",
  "The surplus is a direct financial loss to the farmer and an environmental one downstream: unused nitrogen leaches into groundwater or escapes as nitrous oxide.",
  "That surplus exists at an aggregate level is settled science and is not in dispute.",
  "What is missing is advice an individual farmer can act on, because the safe reduction differs from field to field.",
]), { placeholder: "body", w: 7.4 });
[["~18", "kg N/ha spare\n(Coggins et al., 2025)"],
 ["31,483", "fields in the\nsource survey"]].forEach((d, i) =>
  stat(s, 8.5, 1.75 + i * 2.1, 3.9, d[0], d[1]));

// ====================================================================== 4
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Introduction & Background" });
s.addText("Problem Statement", { placeholder: "title" });
s.addText(bullets([
  "The safe reduction depends on soil nitrogen supply, water regime, variety, sowing date and management history — all of which vary between neighbouring plots.",
  "A recommendation that is correct on average can destroy the harvest on a field that was already nitrogen-limited.",
  "The payoff is asymmetric: modest savings on one side, the loss of an entire season on the other.",
  "Faced with that asymmetry, the rational response for an individual farmer is to keep over-applying.",
]), { placeholder: "body", h: 3.0 });
s.addShape(pres.ShapeType.roundRect, { x: 0.62, y: 4.72, w: 12.1, h: 1.55,
  fill: { color: THEME.colors.lt2 }, line: { color: THEME.colors.accent2, width: 1 },
  rectRadius: 0.08 });
s.addText([
  { text: "Therefore: ", options: { bold: true, color: THEME.colors.accent1 } },
  { text: "a method is required that certifies how far nitrogen can be reduced on a given kind of field, with a stated and verifiable error rate, and that declines to answer where the evidence does not support one.", options: {} },
], { x: 1.0, y: 4.95, w: 11.4, h: 1.1, fontSize: 15, color: THEME.colors.dk1,
     isTextBox: true, margin: 0 });

// ====================================================================== 5
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Introduction & Background" });
s.addText("Why Safe Reduction Matters", { placeholder: "title" });
s.addText(bullets([
  { text: "Economic", options: { bold: true, color: THEME.colors.accent1 } },
  { text: "Urea is a recurring input cost; nitrogen that the crop cannot use is money spent for nothing.", level: 1 },
  { text: "Environmental", options: { bold: true, color: THEME.colors.accent1 } },
  { text: "Leaching into groundwater, nitrous oxide emission, and downstream eutrophication.", level: 1 },
  { text: "Policy", options: { bold: true, color: THEME.colors.accent1 } },
  { text: "Fertiliser subsidy is a major public expenditure; targeted reduction is a lever on it.", level: 1 },
  { text: "Risk", options: { bold: true, color: THEME.colors.accent1 } },
  { text: "Unguaranteed advice transfers the entire downside risk onto the farmer, which is why it is not followed.", level: 1 },
], { gap: 5 }), { placeholder: "body", h: 4.6 });

// ====================================================================== 6
pres.addSection({ title: "Literature & Gaps" });
s = pres.addSlide({ masterName: "TITLE_ONLY", sectionTitle: "Literature & Gaps" });
s.addText("Literature Review", { placeholder: "title" });
s.addTable([
  tableHead(["Author & Year", "Method / Approach", "Key Limitation"]),
  ["Coggins et al., 2025\n(Nature Sustainability)", "Random forest NUE classification on 31,483 South Asian rice fields; 82–88% accuracy",
   "Predictive only — no reliability statement attached to any field or class"],
  ["Nayak et al., 2024\n(Nature Communications)", "Random forest with SHAP on 15,876 field-year records; explains 29–52% of yield variation",
   "Point recommendation; no bound on the effect of actually changing nitrogen"],
  ["Iatrou et al., 2026\n(Remote Sensing)", "Double machine learning vs XGBoost for nitrogen requirement; correct causal framing",
   "Single 89.2 ha farm; no calibrated bounds and no transfer evaluation"],
  ["Khan et al., 2026\n(Frontiers in Plant Sci.)", "Conformal yield intervals into profit bounds with abstention; coverage 0.912 at 0.90 target",
   "Bounds a yield prediction, not the effect of a cut; calibrated one row at a time"],
], tableOpts({ x: 0.62, y: 1.42, w: 12.1, colW: [2.9, 4.6, 4.6], fontSize: 11,
               rowH: [0.38, 0.86, 0.86, 0.86, 0.86] }));
s.addText([
  { text: "Common to all four:  ", options: { bold: true, color: THEME.colors.accent1 } },
  { text: "the recommendation a farmer receives carries no statement of how often it is wrong, and none of the four bounds the effect of actually reducing nitrogen.", options: {} },
], { x: 0.62, y: 5.72, w: 12.1, h: 0.8, fontSize: 14, color: THEME.colors.dk1,
     isTextBox: true, margin: 0 });

// ====================================================================== 7
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Literature & Gaps" });
s.addText("Limitations of Existing Methods", { placeholder: "title" });
s.addText(bullets([
  { text: "Predictive survey studies", options: { bold: true, color: THEME.colors.accent1 } },
  { text: "Fit a yield surface and read a recommendation off it; no statement of how often it is wrong.", level: 1 },
  { text: "Causal ML at small scale", options: { bold: true, color: THEME.colors.accent1 } },
  { text: "Recovers the right quantity, but on single farms and without calibrated bounds.", level: 1 },
  { text: "Uncertainty-aware prescription", options: { bold: true, color: THEME.colors.accent1 } },
  { text: "Bounds the predicted yield rather than the effect of changing nitrogen; valid one prediction at a time.", level: 1 },
], { gap: 6 }), { placeholder: "body", h: 3.3 });
s.addShape(pres.ShapeType.roundRect, { x: 0.62, y: 4.95, w: 12.1, h: 1.35,
  fill: { color: THEME.colors.lt2 }, line: { color: THEME.colors.accent1, width: 1.2 },
  rectRadius: 0.08 });
s.addText([
  { text: "Gap:  ", options: { bold: true, color: THEME.colors.accent1 } },
  { text: "no calibrated, simultaneously valid upper bound on the yield loss caused by a nitrogen reduction, with explicit abstention and an agronomically grounded tolerance.", options: {} },
], { x: 1.0, y: 5.16, w: 11.4, h: 0.95, fontSize: 15, color: THEME.colors.dk1,
     isTextBox: true, margin: 0 });

// ====================================================================== 8
pres.addSection({ title: "Proposed Methodology" });
s = pres.addSlide({ masterName: "TITLE_ONLY", sectionTitle: "Proposed Methodology" });
s.addText("Project Workflow", { placeholder: "title" });
s.addImage({ path: path.join(FIG, "crispn_flowchart.png"), x: 0.72, y: 1.3, w: 3.95, h: 5.53 });
s.addText(bullets([
  { text: "Preprocessing", options: { bold: true, color: THEME.colors.accent1 } },
  { text: "Units corrected, impossible records removed, nitrogen-derived columns excluded from the adjustment set.", level: 1 },
  { text: "Dose contrast", options: { bold: true, color: THEME.colors.accent1 } },
  { text: "Fields stratified by region × variety; two disjoint nitrogen bands around the stratum reference rate.", level: 1 },
  { text: "Effect estimation", options: { bold: true, color: THEME.colors.accent1 } },
  { text: "Doubly-robust pseudo-outcomes with five-fold cross-fitting.", level: 1 },
  { text: "Certification", options: { bold: true, color: THEME.colors.accent1 } },
  { text: "One-sided conformal upper bound per field class, union-bounded across the whole table.", level: 1 },
  { text: "Abstention", options: { bold: true, color: THEME.colors.accent1 } },
  { text: "Overlap gate declines fields unlike anything in the calibration data.", level: 1 },
], { gap: 5 }), { x: 5.15, y: 1.42, w: 7.5, h: 5.3, fontSize: 13.5,
     color: THEME.colors.dk1, isTextBox: true });

// ====================================================================== 9
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Proposed Methodology" });
s.addText("Proposed Method Overview (1/2)", { placeholder: "title" });
s.addText(bullets([
  { text: "Input:  field survey records — soil, weather, variety, nitrogen applied, yield.", options: { bold: true } },
  { text: "Step 1 — Preprocessing.  Unit correction, physiological range filters, and exclusion of every nitrogen-derived column from the confounder set. Conditioning on those collapses the propensity onto {0, 1} and destroys overlap.", options: {} },
  { text: "Step 2 — Stratification.  Fields grouped by region × variety type. Within each stratum the reference nitrogen rate is the 60th percentile of what farmers actually applied.", options: {} },
  { text: "Step 3 — Dose contrast.  For a target reduction d, a full-N band around n_ref and a reduced-N band around (1 − d)·n_ref, with half-width min(0.10, 0.40·d) so the two stay disjoint.", options: {} },
], { gap: 11 }), { placeholder: "body" });

// ===================================================================== 10
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Proposed Methodology" });
s.addText("Proposed Method Overview (2/2)", { placeholder: "title" });
s.addText(bullets([
  { text: "Step 4 — Doubly-robust effect estimation.  Outcome and propensity models fitted by five-fold cross-fitting; an AIPW pseudo-outcome that stays consistent if either model is correct. Propensities trimmed at 0.02.", options: {} },
  { text: "Step 5 — Conformal certification.  A one-sided upper bound calibrated on held-out pseudo-outcomes. A dose is certified only if the entire bound — not the point estimate — falls within the 5% tolerance.", options: {} },
  { text: "Step 6 — Simultaneity and monotonicity.  A union bound across all 30 dose × class tests makes the whole table valid at once; a running maximum along the dose ladder keeps the certified set a prefix.", options: {} },
  { text: "Step 7 — Abstention.  A cross-fitted domain classifier measures overlap with the calibration data; above 0.95 AUC the system declines to answer.", options: {} },
  { text: "Output:  the largest certified safe nitrogen reduction, or an explicit refusal.", options: { bold: true } },
], { gap: 9 }), { placeholder: "body" });

// ===================================================================== 11
s = pres.addSlide({ masterName: "TITLE_ONLY", sectionTitle: "Proposed Methodology" });
s.addText("Hyperparameters of the Proposed Method", { placeholder: "title" });
s.addTable([
  tableHead(["Parameter", "Value", "Purpose / Justification"]),
  ["Agronomic tolerance", "5% of yield", "Largest loss a certificate may permit; grounded in the substitution meta-analysis"],
  ["Confidence level α", "0.10", "Error budget for the entire recommendation table"],
  ["Dose grid", "10 – 50%", "Reductions considered, from partial substitution to half replacement"],
  ["Reference quantile", "0.60", "Defines the full-nitrogen arm within each stratum; robust to outliers"],
  ["Band half-width", "min(0.10, 0.4d)", "Keeps treated and control bands disjoint by a margin of 0.2d"],
  ["Minimum stratum size", "40 fields", "Below this the within-stratum quantile is unstable"],
  ["Propensity trimming", "0.02", "Prevents a near-zero denominator dominating the estimate"],
  ["Cross-fitting folds", "5", "No field is scored by a model that was trained on it"],
  ["Union bound tests", "30", "Doses × field classes, all valid simultaneously"],
  ["Overlap AUC limit", "0.95", "Above this the populations are separable and the system abstains"],
], tableOpts({ x: 0.62, y: 1.4, w: 12.1, colW: [2.9, 2.0, 7.2], fontSize: 11, rowH: 0.48 }));

// ===================================================================== 12
pres.addSection({ title: "Experiments & Results" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Experiments & Results" });
s.addText("Dataset and Experimental Setup", { placeholder: "title" });
s.addText(bullets([
  { text: "Dataset", options: { bold: true, color: THEME.colors.accent1 } },
  { text: "Semi-synthetic benchmark of 31,483 fields, calibrated to the South Asian rice survey of Coggins et al. (2025), with a Mitscherlich nitrogen response and a controllable confounding parameter.", level: 1 },
  { text: "Why a benchmark — a methodological necessity, not a convenience", options: { bold: true, color: THEME.colors.accent3 } },
  { text: "Verifying coverage requires the yield a field would have produced both with and without the reduction. A real field is observed under one treatment only, so the counterfactual exists in no dataset. The benchmark is the only setting where coverage can be measured at all.", level: 1 },
  { text: "Hardware and software", options: { bold: true, color: THEME.colors.accent1 } },
  { text: "Python with NumPy, pandas, scikit-learn, PyTorch and EconML. Single machine, CPU only, no GPU.", level: 1 },
], { gap: 6 }), { placeholder: "body" });

// ===================================================================== 13
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Experiments & Results" });
s.addText("Evaluation Protocol", { placeholder: "title" });
s.addText(bullets([
  { text: "Coverage (promises kept)", options: { bold: true, color: THEME.colors.accent1 } },
  { text: "Of the certificates issued, the share whose promise held against the known true effect. Target 0.90.", level: 1 },
  { text: "False certification (promises broken)", options: { bold: true, color: THEME.colors.accent1 } },
  { text: "Share of certified field classes whose true loss exceeded the 5% tolerance. Budget 10%.", level: 1 },
  { text: "Decision accuracy", options: { bold: true, color: THEME.colors.accent1 } },
  { text: "Certified reduction compared against the true safe reduction; over-issued and under-issued shares reported separately, because only one of the two directions is dangerous.", level: 1 },
  { text: "Transfer", options: { bold: true, color: THEME.colors.accent1 } },
  { text: "The certifier is applied to a region held out entirely, with the abstention gate switched off and on.", level: 1 },
], { gap: 5 }), { placeholder: "body" });

// ===================================================================== 14
s = pres.addSlide({ masterName: "TITLE_ONLY", sectionTitle: "Experiments & Results" });
s.addText("Measured Accuracy — Reproducible from a Notebook", { placeholder: "title" });
s.addImage({ path: path.join(FIG, "colab_accuracy.png"), x: 0.85, y: 1.45, w: 11.6, h: 4.3 });
s.addText("Both runs keep every promise. With a third of the data the method certifies 37.5% of fields rather than 81.7% — it promises less rather than becoming less reliable.",
  { x: 0.85, y: 5.95, w: 11.6, h: 0.6, fontSize: 13, italic: true,
    color: THEME.colors.accent4, align: "center", isTextBox: true, margin: 0 });

// ===================================================================== 15
s = pres.addSlide({ masterName: "TITLE_ONLY", sectionTitle: "Experiments & Results" });
s.addText("Results on the 31,483-Field Benchmark", { placeholder: "title" });
[["81.7%", "fields\ncertified"], ["16.1%", "mean certified\nreduction"],
 ["23.5", "kg N/ha\nreleased"], ["1.000", "coverage\n(target 0.90)"]]
  .forEach((d, i) => stat(s, 0.7 + i * 3.1, 1.42, 2.85, d[0], d[1]));
s.addTable([
  tableHead(["Measure", "Value", "Target", "Interpretation"]),
  ["Class coverage", "1.000", "0.90", "Share of certificates whose promise held"],
  ["Class false certification", "8.3%", "≤ 10%", "Classes where true loss exceeded the tolerance"],
  ["Simultaneous tests", "30", "—", "Every row of the table valid at once"],
  ["Over-issued", "9.1%", "—", "Certified beyond the true safe cut — the dangerous direction"],
  ["Under-issued", "76.7%", "—", "Certified below it — the safe direction"],
], tableOpts({ x: 0.7, y: 3.25, w: 11.95, colW: [2.9, 1.5, 1.3, 6.25], fontSize: 11.5,
               rowH: 0.42 }));
s.addText("The asymmetry between over- and under-issuing is the design behaving as intended: a cautious error forgoes yield that was never at risk, the opposite error costs a real harvest.",
  { x: 0.7, y: 6.1, w: 11.95, h: 0.6, fontSize: 12.5, italic: true,
    color: THEME.colors.accent4, isTextBox: true, margin: 0 });

// ===================================================================== 16
s = pres.addSlide({ masterName: "TITLE_ONLY", sectionTitle: "Experiments & Results" });
s.addText("Runtime and Complexity Analysis", { placeholder: "title" });
s.addText([
  { text: "Training:  ", options: { bold: true } },
  { text: "808 s for 31,483 fields · 33 s for 12,000 fields          ", options: {} },
  { text: "Inference:  ", options: { bold: true } },
  { text: "24 ms for a single field · 0.11 ms per field at scale", options: {} },
], { x: 0.62, y: 1.4, w: 12.1, h: 0.45, fontSize: 14, color: THEME.colors.dk1,
     isTextBox: true, margin: 0 });
s.addTable([
  tableHead(["Method", "Technique", "Complexity", "Bounds the effect?", "Remarks"]),
  ["Coggins et al.", "Random forest NUE classes", "O(N log N)", "No", "Predictive; no reliability statement"],
  ["Nayak et al.", "Random forest + SHAP", "O(N log N)", "No", "Attribution, not a guarantee"],
  ["Iatrou et al.", "Double ML", "O(N log N)", "No", "Correct estimand, no calibrated bound"],
  ["Khan et al.", "Conformal yield intervals", "O(N log N)", "No", "Bounds the prediction, one row at a time"],
  ["Proposed", "DR + conformal + union bound", "O(D·N log N)", "Yes", "30 tests valid simultaneously; abstains"],
], tableOpts({ x: 0.62, y: 2.1, w: 12.1, colW: [2.0, 3.0, 1.75, 1.85, 3.5], fontSize: 11,
               rowH: 0.62 }));
s.addText("Inference is a decision-tree lookup followed by a table read, which is what makes deployment on a field advisory system practical.",
  { x: 0.62, y: 6.1, w: 12.1, h: 0.5, fontSize: 12.5, italic: true,
    color: THEME.colors.accent4, isTextBox: true, margin: 0 });

// ===================================================================== 17
pres.addSection({ title: "Discussion" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Discussion" });
s.addText("Advantages of the Proposed Method", { placeholder: "title" });
s.addText(bullets([
  { text: "Bounds the quantity that matters", options: { bold: true, color: THEME.colors.accent1 } },
  { text: "A calibrated upper bound on the causal effect of a reduction, not on a predicted yield. Knowing next season's yield does not say what happens if the fertiliser is cut.", level: 1 },
  { text: "The guarantee covers the whole table", options: { bold: true, color: THEME.colors.accent1 } },
  { text: "Thirty statements that are each 90% reliable are not a 90% reliable table. A union bound corrects for this; no prior work in this area does.", level: 1 },
  { text: "The method can refuse", options: { bold: true, color: THEME.colors.accent1 } },
  { text: "On an unseen region without the gate it was wrong 42% of the time and gave no warning. With the gate it declined every field there.", level: 1 },
  { text: "Honest about its own level", options: { bold: true, color: THEME.colors.accent1 } },
  { text: "Per-field bounds came out 9–18× wider and were unusable. Class-level certification is what makes the numbers actionable, and the weaker promise is stated rather than hidden.", level: 1 },
], { gap: 15 }), { placeholder: "body" });

// ===================================================================== 18
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Discussion" });
s.addText("Limitations and Future Scope", { placeholder: "title" });
s.addText(bullets([
  { text: "Limitations", options: { bold: true, color: THEME.colors.accent3 } },
  { text: "The guarantee holds on field classes, not on individual fields.", level: 1 },
  { text: "Headline coverage is measured on a benchmark, because the counterfactual yield is unobservable on real farms.", level: 1 },
  { text: "No guarantee survives arbitrary unmeasured confounding, though the method degrades in the safe direction.", level: 1 },
  { text: "A research prototype — no recommendation has yet been tested on a working farm.", level: 1 },
  { text: "Future scope", options: { bold: true, color: THEME.colors.accent1 } },
  { text: "Validation on real survey data at the scale of the benchmark.", level: 1 },
  { text: "A field trial to test whether certified reductions hold in practice.", level: 1 },
  { text: "Narrowing the class-level bound towards the field level without losing validity.", level: 1 },
  { text: "Extension to phosphorus and potassium, and to other cereal systems.", level: 1 },
], { gap: 4 }), { placeholder: "body" });

// ===================================================================== 19
pres.addSection({ title: "Conclusion & Publication" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Conclusion & Publication" });
s.addText("Conclusion", { placeholder: "title" });
s.addText(bullets([
  "Presented CRISP-N, a method that certifies how far nitrogen can be reduced on a class of rice fields before yield loss exceeds a 5% tolerance, with a stated and verified error rate.",
  "The contribution is not a more accurate yield model but a different output: a calibrated bound on the causal effect of a reduction, valid simultaneously across the entire recommendation table, with explicit abstention.",
  "On 31,483 fields: 81.7% certified, mean reduction 16.1%, 23.5 kg N/ha released, class coverage 1.000 against a 0.90 target, false certification 8.3% against a 10% budget.",
  "The 23.5 kg/ha figure is consistent with the ~18 kg/ha reported independently by Coggins et al. (2025) — agreement on substance, arrived at by a different route.",
  "Against the nearest published method (0.912 coverage on a yield prediction), this attains 1.000 on a causal effect across 30 simultaneous tests.",
], { gap: 8 }), { placeholder: "body", h: 3.9 });
s.addShape(pres.ShapeType.roundRect, { x: 0.62, y: 5.25, w: 12.1, h: 1.1,
  fill: { color: THEME.colors.lt2 }, line: { color: THEME.colors.accent1, width: 1.2 },
  rectRadius: 0.08 });
s.addText("Prior work predicts yield and suggests a rate. This bounds the harm of a reduction, certifies how far is safe, and refuses to answer where the data cannot support one.",
  { x: 1.0, y: 5.45, w: 11.4, h: 0.72, fontSize: 15, bold: true,
    color: THEME.colors.dk2, isTextBox: true, margin: 0 });

// ===================================================================== 20
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Conclusion & Publication" });
s.addText("Publication Plan", { placeholder: "title" });
s.addText([{ text: "Status: manuscript in preparation. No paper has been submitted or accepted at this stage.",
  options: { italic: true, color: THEME.colors.accent3, bold: true } }],
  { x: 0.62, y: 1.38, w: 12.1, h: 0.4, fontSize: 13.5, isTextBox: true, margin: 0 });
s.addText(bullets([
  { text: "Working title", options: { bold: true, color: THEME.colors.accent1 } },
  { text: "“Certified Maximum Safe Reduction: simultaneously valid conformal bounds on the yield cost of nitrogen reduction in rice”", level: 1 },
  { text: "Authors", options: { bold: true, color: THEME.colors.accent1 } },
  { text: "Bhavneet Rana, Abhinav Kumar", level: 1 },
  { text: "Candidate venues", options: { bold: true, color: THEME.colors.accent1 } },
  { text: "Computers and Electronics in Agriculture · Field Crops Research · Precision Agriculture · a causal-inference or conformal-prediction workshop at a machine learning venue", level: 1 },
  { text: "Outstanding before submission", options: { bold: true, color: THEME.colors.accent3 } },
  { text: "Validation on the real survey at benchmark scale, and a field trial of certified reductions.", level: 1 },
], { gap: 14 }), { x: 0.62, y: 1.82, w: 12.1, h: 4.8, fontSize: 14,
     color: THEME.colors.dk1, isTextBox: true });

// ===================================================================== 21
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Conclusion & Publication" });
s.addText("References", { placeholder: "title" });
s.addText(bullets([
  "S. Coggins et al., “Data-driven strategies to improve nitrogen use efficiency of rice farming in South Asia,” Nature Sustainability, vol. 8, no. 1, pp. 22–33, 2025.",
  "H. S. Nayak et al., “Context-dependent agricultural intensification pathways to increase rice production in India,” Nature Communications, vol. 15, art. 8403, 2024.",
  "M. Iatrou, S. Mourelatos and C. Karydas, “Comparing XGBoost and Double Machine Learning for Predicting the Nitrogen Requirement of Rice,” Remote Sensing, vol. 18, no. 3, art. 420, 2026.",
  "A. Khan et al., “Smart sensing-enabled risk-aware nitrogen prescriptions via conformal profit bounds for precision agriculture,” Frontiers in Plant Science, vol. 17, art. 1821003, 2026.",
  "R. J. Tibshirani, R. F. Barber, E. J. Candès and A. Ramdas, “Conformal Prediction Under Covariate Shift,” NeurIPS, 2019.",
  "E. H. Kennedy, “Towards optimal doubly robust estimation of heterogeneous causal effects,” Electronic Journal of Statistics, vol. 17, no. 2, 2023.",
  "M. Islam et al., “Can Nano-Urea Partially Replace Conventional Urea in Rice Cultivation? A Systematic Review and Meta-Analysis,” Advances in Agriculture, 2026.",
], { gap: 7 }), { placeholder: "body", fontSize: 12.5 });

// ===================================================================== 22
s = pres.addSlide({ masterName: "CLOSING", sectionTitle: "Conclusion & Publication" });
s.addText("Thank You", { placeholder: "title" });
s.addText("Questions and discussion welcome", { x: 0.9, y: 4.4, w: 11.5, h: 0.5,
  fontSize: 16, color: THEME.colors.accent2, align: "center", isTextBox: true, margin: 0 });
s.addText("github.com/bhavneetrana/CRISP-N", { x: 0.9, y: 5.05, w: 11.5, h: 0.4,
  fontSize: 13, color: THEME.colors.accent2, align: "center", isTextBox: true, margin: 0 });

// ---------------------------------------------------------------- write out
(async () => {
  const out = path.join(__dirname, "..", "docs", "CRISP-N_Presentation.pptx");
  await pres.writeFile({ fileName: out });
  const { applyTheme } = require("/root/.claude/skills/synced/a9afbf30-2dc5-47fb-837a-9cf394b0be21_8e8b3640-e2fe-4841-9423-62cbd4b0c114/pptx/scripts/apply_theme.js");
  await applyTheme(out, THEME);
  console.log("built", out);
})();
