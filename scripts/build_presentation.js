// Build the project presentation:  node scripts/build_presentation.js
const pptxgen = require("pptxgenjs");
const path = require("path");

const FIG = process.env.CRISPN_FIG || path.join(__dirname, "..", "docs", "figures");
const BLUE = "3333B2";          // Beamer structure colour
const INK = "000000";

const THEME = {
  name: "CRISP-N", headFontFace: "Arial", bodyFontFace: "Arial",
  colors: { dk1: INK, lt1: "FFFFFF", dk2: BLUE, lt2: "FFFFFF",
            accent1: BLUE, accent2: BLUE, accent3: BLUE, accent4: BLUE,
            accent5: BLUE, accent6: BLUE, hlink: BLUE, folHlink: BLUE },
};

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";
pres.theme = { headFontFace: "Arial", bodyFontFace: "Arial" };
pres.author = "Bhavneet Rana";
pres.title = "CRISP-N";

const AUTHOR = "B. Rana, A. Kumar  (Galgotias University)";
const SHORT = "Certified Safe Nitrogen Reduction in Rice";
const TOTAL = 22;

// ------------------------------------------------------------------ layouts
pres.defineSlideMaster({
  title: "TITLE_SLIDE", background: { color: "FFFFFF" },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 0.55, w: 11.7,
        h: 1.3, fontSize: 24, bold: true, color: BLUE, align: "center",
        fontFace: "Arial" }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 1.5, y: 2.1, w: 10.3,
        h: 4.9, fontSize: 14, color: INK, align: "center", fontFace: "Arial" }, text: "" } },
  ],
});

const bars = [
  { rect: { x: 0, y: 0, w: 13.333, h: 0.62, fill: { color: BLUE } } },
  { rect: { x: 0, y: 7.17, w: 13.333, h: 0.33, fill: { color: BLUE } } },
  { text: { text: AUTHOR, options: { x: 0.12, y: 7.19, w: 4.3, h: 0.29, fontSize: 8,
      color: "FFFFFF", fontFace: "Arial", isTextBox: true, margin: 0, valign: "middle" } } },
  { text: { text: SHORT, options: { x: 4.5, y: 7.19, w: 6.2, h: 0.29, fontSize: 8,
      color: "FFFFFF", fontFace: "Arial", align: "center", isTextBox: true, margin: 0,
      valign: "middle" } } },
  { placeholder: { options: { name: "title", type: "title", x: 0.3, y: 0.09, w: 12.7,
      h: 0.46, fontSize: 19, color: "FFFFFF", align: "left", fontFace: "Arial",
      valign: "middle" }, text: "" } },
];

pres.defineSlideMaster({ title: "CONTENT", background: { color: "FFFFFF" },
  objects: bars.concat([
    { placeholder: { options: { name: "body", type: "body", x: 0.55, y: 0.95, w: 12.2,
        h: 6.05, fontSize: 14, color: INK, align: "left", fontFace: "Arial" }, text: "" } },
  ]) });

pres.defineSlideMaster({ title: "PLAIN", background: { color: "FFFFFF" },
  objects: bars.slice() });

// ------------------------------------------------------------------ helpers
const B = (items, size) => items.map((t, i) => {
  const o = typeof t === "string" ? {} : (t.options || {});
  const lvl = typeof t === "string" ? 0 : (t.level || 0);
  return {
    text: typeof t === "string" ? t : t.text,
    options: Object.assign({ fontSize: size || 14 }, o, {
      bullet: { code: lvl ? "2013" : "25CF" },
      indentLevel: lvl, breakLine: i < items.length - 1, paraSpaceAfter: lvl ? 5 : 8,
    }),
  };
});

const head = (cells) => cells.map((t) => ({ text: t,
  options: { bold: true, color: INK, fontSize: 11, margin: 4, valign: "middle" } }));

const TBL = (extra = {}) => Object.assign({
  border: { type: "solid", pt: 0.5, color: "000000" },
  fontSize: 10.5, color: INK, valign: "top", margin: 4, autoPage: false,
  fontFace: "Arial",
}, extra);

let N = 0;
const addS = (master) => {
  const sl = pres.addSlide({ masterName: master });
  N += 1;
  if (master !== "TITLE_SLIDE") {
    sl.addText(`${N} / ${TOTAL}`, { x: 11.3, y: 7.19, w: 1.9, h: 0.29, fontSize: 8,
      color: "FFFFFF", fontFace: "Arial", align: "right", isTextBox: true, margin: 0,
      valign: "middle" });
  }
  return sl;
};

let s;
// ========================================================== 1  Title
s = addS("TITLE_SLIDE");
s.addText("A Conformal Certification Approach for\nSafe Nitrogen Reduction in Rice Cultivation",
  { placeholder: "title" });
s.addText([
  { text: "Presented by", options: { fontSize: 13, breakLine: true } },
  { text: "Bhavneet Rana (23SCSE1180215)", options: { fontSize: 15, breakLine: true } },
  { text: "Abhinav Kumar", options: { fontSize: 15, breakLine: true } },
  { text: "B.Tech 3rd Year", options: { fontSize: 13, breakLine: true } },
  { text: " ", options: { fontSize: 22, breakLine: true } },
  { text: "School of Computing Science and Engineering", options: { fontSize: 13, breakLine: true } },
  { text: "Galgotias University, Greater Noida", options: { fontSize: 13, breakLine: true } },
  { text: "Uttar Pradesh – 203201, India", options: { fontSize: 13 } },
], { placeholder: "body" });

// ========================================================== 2  Contents
s = addS("PLAIN");
s.addText("Contents", { placeholder: "title" });
const col = [
  [["1. Introduction & Background", ["Introduction", "Problem Statement",
     "Importance of Safe Nitrogen Reduction"]],
   ["2. Literature & Gaps", ["Literature Review", "Limitations of Existing Methods"]],
   ["3. Proposed Methodology", ["Project Workflow", "Algorithm Overview", "Hyperparameters"]]],
  [["4. Experiments & Results", ["Dataset & Experimental Setup", "Evaluation Protocol",
     "Results & Runtime Analysis"]],
   ["5. Discussion", ["Advantages", "Limitations & Future Scope"]],
   ["6. Conclusion & Publication", ["Conclusion", "Publication", "References"]]],
];
col.forEach((c, ci) => {
  let y = 1.05;
  c.forEach(([hdr, subs]) => {
    s.addText(hdr, { x: 0.55 + ci * 6.3, y, w: 5.9, h: 0.32, fontSize: 14, bold: true,
      color: INK, fontFace: "Arial", isTextBox: true, margin: 0 });
    y += 0.42;
    s.addText(B(subs, 12.5), { x: 0.95 + ci * 6.3, y, w: 5.5, h: subs.length * 0.36,
      fontFace: "Arial", isTextBox: true, margin: 0 });
    y += subs.length * 0.36 + 0.3;
  });
});

// ========================================================== 3  Introduction
s = addS("CONTENT");
s.addText("Introduction", { placeholder: "title" });
s.addText(B([
  "Nitrogen fertiliser is the input that governs rice yield, and across the Indo-Gangetic Plain it is applied beyond what the crop can take up.",
  "The surplus is a direct financial loss to the farmer and an environmental one downstream:",
  { text: "unused nitrogen leaches into groundwater,", level: 1 },
  { text: "or escapes to the atmosphere as nitrous oxide.", level: 1 },
  "Coggins et al. (2025) estimate about 18 kg N/ha could be released across South Asia without loss of yield.",
  "That the surplus exists in aggregate is settled and is not in dispute.",
  "What is missing is advice an individual farmer can act on, because the safe reduction differs from field to field.",
]), { placeholder: "body" });

// ========================================================== 4  Problem
s = addS("CONTENT");
s.addText("Problem Statement", { placeholder: "title" });
s.addText(B([
  "The safe reduction depends on soil nitrogen supply, water regime, variety, sowing date and management history, all of which vary between neighbouring plots.",
  "A recommendation that is correct on average can destroy the harvest on a field that was already nitrogen-limited.",
  "The payoff is asymmetric: modest savings on one side, the loss of a whole season on the other.",
  "Faced with that asymmetry, the rational response for an individual farmer is to keep over-applying.",
  "Therefore, a method is required that certifies how far nitrogen can be reduced on a given kind of field, with a stated and verifiable error rate, and that declines to answer where the evidence does not support one.",
]), { placeholder: "body" });

// ========================================================== 5  Importance
s = addS("CONTENT");
s.addText("Importance of Safe Nitrogen Reduction", { placeholder: "title" });
s.addText(B([
  "Economic: urea is a recurring input cost, and nitrogen the crop cannot use is money spent for nothing.",
  "Environmental: nitrate leaching into groundwater, nitrous oxide emission, and downstream eutrophication.",
  "Policy: fertiliser subsidy is a major public expenditure, so targeted reduction is a lever on it.",
  "Risk: unguaranteed advice transfers the entire downside onto the farmer, which is why it is not followed.",
  "A certified reduction is therefore useful in three ways at once:",
  { text: "it saves input cost,", level: 1 },
  { text: "it reduces environmental loading,", level: 1 },
  { text: "and it states the risk the farmer is being asked to take.", level: 1 },
]), { placeholder: "body" });

// ========================================================== 6  Lit review
s = addS("PLAIN");
s.addText("Literature Review on Nitrogen Recommendation", { placeholder: "title" });
s.addTable([
  head(["Author & Year", "Method / Approach", "Key Limitation"]),
  ["Coggins et al., 2025", "Random forest NUE classification on 31,483 South Asian rice fields",
   "Predictive only; no reliability statement attached"],
  ["Nayak et al., 2024", "Random forest with SHAP on 15,876 field-year records",
   "Point recommendation; no bound on the effect of a change"],
  ["Iatrou et al., 2026", "Double machine learning vs XGBoost for nitrogen requirement",
   "Single 89.2 ha farm; no calibrated bounds"],
  ["Khan et al., 2026", "Conformal yield intervals into profit bounds with abstention",
   "Bounds a prediction, not the effect; one row at a time"],
], TBL({ x: 1.1, y: 1.25, w: 11.1, colW: [2.5, 4.3, 4.3], rowH: 0.52 }));
s.addText("None of the four bounds the effect of actually reducing nitrogen, and none states how often its recommendation is wrong.",
  { x: 1.1, y: 4.45, w: 11.1, h: 0.4, fontSize: 13, color: INK, fontFace: "Arial",
    isTextBox: true, margin: 0 });

// ========================================================== 7  Limitations
s = addS("CONTENT");
s.addText("Limitations of Existing Methods", { placeholder: "title" });
s.addText(B([
  "Predictive survey studies fit a yield surface and read a recommendation off it:",
  { text: "no statement of how often the recommendation is wrong,", level: 1 },
  { text: "no list of fields on which it should not be applied.", level: 1 },
  "Causal machine learning recovers the right quantity, but at small scale and without calibrated bounds.",
  "Uncertainty-aware prescription attaches a real guarantee, but:",
  { text: "it bounds the predicted yield, not the effect of changing nitrogen,", level: 1 },
  { text: "and it is calibrated one prediction at a time.", level: 1 },
  "Gap: no calibrated, simultaneously valid upper bound on the yield loss caused by a nitrogen reduction, with explicit abstention.",
]), { placeholder: "body" });

// ========================================================== 8  Workflow
s = addS("PLAIN");
s.addText("Project Workflow", { placeholder: "title" });
s.addImage({ path: path.join(FIG, "crispn_flowchart.png"), x: 0.75, y: 0.85, w: 4.3, h: 6.02 });
s.addText(B([
  "Preprocessing: units corrected, impossible records removed, nitrogen-derived columns excluded from the adjustment set.",
  "Dose contrast: fields stratified by region and variety; two disjoint nitrogen bands around the stratum reference rate.",
  "Effect estimation: doubly-robust pseudo-outcomes with five-fold cross-fitting.",
  "Certification: one-sided conformal upper bound per field class, union-bounded across the whole table.",
  "Abstention: the overlap gate declines fields unlike anything in the calibration data.",
], 13.5), { x: 5.5, y: 1.15, w: 7.4, h: 5.4, fontFace: "Arial", isTextBox: true });

// ========================================================== 9  Method 1/2
s = addS("CONTENT");
s.addText("Proposed Method Overview (1/2)", { placeholder: "title" });
s.addText(B([
  "Input: field survey records giving soil, weather, variety, nitrogen applied and yield.",
  "Step 1, Preprocessing. Unit correction, physiological range filters, and exclusion of every nitrogen-derived column from the confounder set. Conditioning on those collapses the propensity onto {0, 1} and destroys overlap.",
  "Step 2, Stratification. Fields grouped by region and variety type. Within each stratum the reference nitrogen rate is the 60th percentile of what farmers actually applied.",
  "Step 3, Dose contrast. For a target reduction d, a full-N band around n_ref and a reduced-N band around (1 - d) n_ref, with half-width min(0.10, 0.40 d) so the two stay disjoint.",
], 13.5), { placeholder: "body" });

// ========================================================== 10 Method 2/2
s = addS("CONTENT");
s.addText("Proposed Method Overview (2/2)", { placeholder: "title" });
s.addText(B([
  "Step 4, Effect estimation. Outcome and propensity models fitted by five-fold cross-fitting, combined in a doubly-robust pseudo-outcome that stays consistent if either model is correct. Propensities trimmed at 0.02.",
  "Step 5, Conformal certification. A one-sided upper bound calibrated on held-out pseudo-outcomes. A dose is certified only if the entire bound, not the point estimate, falls within the 5% tolerance.",
  "Step 6, Simultaneity. A union bound across all 30 dose-by-class tests makes the whole table valid at once; a running maximum along the dose ladder keeps the certified set a prefix.",
  "Step 7, Abstention. A cross-fitted domain classifier measures overlap with the calibration data; above 0.95 AUC the system declines to answer.",
  "Output: the largest certified safe nitrogen reduction, or an explicit refusal.",
], 13.5), { placeholder: "body" });

// ========================================================== 11 Hyperparams
s = addS("PLAIN");
s.addText("Hyperparameters", { placeholder: "title" });
s.addTable([
  head(["Parameter", "Value", "Purpose / Justification"]),
  ["Agronomic tolerance", "5% of yield", "Largest loss a certificate may permit"],
  ["Confidence level", "0.10", "Error budget for the entire recommendation table"],
  ["Dose grid", "10 – 50%", "Reductions considered"],
  ["Reference quantile", "0.60", "Defines the full-nitrogen arm within each stratum"],
  ["Band half-width", "min(0.10, 0.4d)", "Keeps the two bands disjoint by a margin of 0.2d"],
  ["Minimum stratum size", "40 fields", "Below this the within-stratum quantile is unstable"],
  ["Minimum arm size", "25 fields", "Guards against a contrast driven by a few fields"],
  ["Propensity trimming", "0.02", "Prevents a near-zero denominator dominating"],
  ["Cross-fitting folds", "5", "No field scored by a model trained on it"],
  ["Union bound tests", "30", "Doses by field classes, all valid simultaneously"],
  ["Overlap AUC limit", "0.95", "Above this the system abstains"],
], TBL({ x: 1.35, y: 1.05, w: 10.6, colW: [2.7, 2.0, 5.9], rowH: 0.4 }));

// ========================================================== 12 Dataset
s = addS("CONTENT");
s.addText("Dataset and Experimental Setup", { placeholder: "title" });
s.addText(B([
  "Semi-synthetic benchmark of 31,483 fields, calibrated to the South Asian rice survey of Coggins et al. (2025), with a Mitscherlich nitrogen response and a controllable confounding parameter.",
  "Why a benchmark, and not real farm records:",
  { text: "verifying coverage requires the yield a field would have produced both with and without the reduction,", level: 1 },
  { text: "a real field is observed under one treatment only, so the counterfactual exists in no dataset,", level: 1 },
  { text: "the benchmark is therefore the only setting in which coverage can be measured at all.", level: 1 },
  "The same pipeline runs on the real survey with a single flag; there it still issues certificates, but coverage becomes unmeasurable.",
  "Python with NumPy, pandas, scikit-learn, PyTorch and EconML. Single machine, CPU only, no GPU.",
], 13.5), { placeholder: "body" });

// ========================================================== 13 Protocol
s = addS("CONTENT");
s.addText("Evaluation Protocol", { placeholder: "title" });
s.addText(B([
  "Coverage. Of the certificates issued, the share whose promise held against the known true effect. Target 0.90.",
  "False certification. The share of certified field classes whose true loss exceeded the 5% tolerance. Budget 10%.",
  "Decision accuracy. The certified reduction compared against the true safe reduction, with over-issued and under-issued shares reported separately, because only one of the two directions is dangerous.",
  "Transfer. The certifier applied to a region held out entirely, with the abstention gate switched off and then on.",
  "Policy value. The certified policy compared against the status quo and against a blanket reduction, on the same fields and the same tolerance.",
], 13.5), { placeholder: "body" });

// ========================================================== 14 Accuracy fig
s = addS("PLAIN");
s.addText("Measured Accuracy", { placeholder: "title" });
s.addImage({ path: path.join(FIG, "colab_accuracy.png"), x: 1.15, y: 1.1, w: 11.0, h: 4.08 });
s.addText("Figure: accuracy from two runs of the same code. Left bar in each panel is a 12,000-field run, right bar a 31,483-field run.",
  { x: 1.15, y: 5.3, w: 11.0, h: 0.35, fontSize: 11, color: INK, fontFace: "Arial",
    align: "center", isTextBox: true, margin: 0 });
s.addText(B([
  "Both runs keep every promise. With a third of the data the method certifies 37.5% of fields rather than 81.7%: it promises less rather than becoming less reliable.",
], 13), { x: 1.15, y: 5.85, w: 11.0, h: 0.8, fontFace: "Arial", isTextBox: true });

// ========================================================== 15 Results
s = addS("PLAIN");
s.addText("Results on the 31,483-Field Benchmark", { placeholder: "title" });
s.addTable([
  head(["Measure", "Value", "Target", "Interpretation"]),
  ["Fields evaluated", "31,483", "—", "Benchmark size"],
  ["Fields certified", "81.7%", "—", "The remaining 18.3% received no recommendation"],
  ["Mean certified reduction", "16.1%", "—", "Of nitrogen applied"],
  ["Nitrogen released", "23.5 kg/ha", "—", "Compare 18 kg/ha reported by Coggins et al."],
  ["Class coverage", "1.000", "0.90", "Share of certificates whose promise held"],
  ["Class false certification", "8.3%", "≤ 10%", "Classes where true loss exceeded the tolerance"],
  ["Simultaneous tests", "30", "—", "Every row of the table valid at once"],
  ["Over-issued", "9.1%", "—", "Certified beyond the true safe cut"],
  ["Under-issued", "76.7%", "—", "Certified below it, the safe direction"],
], TBL({ x: 0.9, y: 1.05, w: 11.5, colW: [3.0, 1.6, 1.3, 5.6], rowH: 0.42 }));
s.addText("The asymmetry between over- and under-issuing is intended: a cautious error forgoes yield that was never at risk, the opposite error costs a real harvest.",
  { x: 0.9, y: 5.5, w: 11.5, h: 0.5, fontSize: 12.5, color: INK, fontFace: "Arial",
    isTextBox: true, margin: 0 });

// ========================================================== 16 Runtime
s = addS("PLAIN");
s.addText("Runtime and Complexity Analysis", { placeholder: "title" });
s.addText("Training: 808 s for 31,483 fields, 33 s for 12,000 fields.    Inference: 24 ms for a single field, 0.11 ms per field at scale.",
  { x: 0.9, y: 1.0, w: 11.5, h: 0.35, fontSize: 12.5, color: INK, fontFace: "Arial",
    isTextBox: true, margin: 0 });
s.addTable([
  head(["Method", "Technique", "Complexity", "Bounds the effect?", "Remarks"]),
  ["Coggins et al.", "Random forest NUE classes", "O(N log N)", "No", "No reliability statement"],
  ["Nayak et al.", "Random forest with SHAP", "O(N log N)", "No", "Attribution, not a guarantee"],
  ["Iatrou et al.", "Double machine learning", "O(N log N)", "No", "Correct estimand, no bound"],
  ["Khan et al.", "Conformal yield intervals", "O(N log N)", "No", "Bounds the prediction only"],
  ["Proposed", "DR + conformal + union bound", "O(D N log N)", "Yes", "30 tests at once; abstains"],
], TBL({ x: 0.9, y: 1.55, w: 11.5, colW: [1.9, 3.0, 1.8, 1.9, 2.9], rowH: 0.52 }));
s.addText("Inference is a decision-tree lookup followed by a table read, which is what makes deployment on a field advisory system practical.",
  { x: 0.9, y: 5.1, w: 11.5, h: 0.4, fontSize: 12.5, color: INK, fontFace: "Arial",
    isTextBox: true, margin: 0 });

// ========================================================== 17 Advantages
s = addS("CONTENT");
s.addText("Advantages of the Proposed Method", { placeholder: "title" });
s.addText(B([
  "It bounds the quantity that matters: the causal effect of a reduction, not a predicted yield. Knowing next season's yield does not say what happens if the fertiliser is cut.",
  "The guarantee covers the whole table. Thirty statements each 90% reliable are not a 90% reliable table; a union bound corrects for this, and no prior work in this area does.",
  "The method can refuse. On an unseen region without the gate it was wrong 42% of the time and gave no warning; with the gate it declined every field there.",
  "It is honest about its own level. Per-field bounds came out 9 to 18 times wider and were unusable, so certification is at class level and the weaker promise is stated.",
  "Inference is cheap enough for a field advisory system, and the whole evaluation reproduces in about four minutes.",
], 13.5), { placeholder: "body" });

// ========================================================== 18 Limitations
s = addS("CONTENT");
s.addText("Limitations and Future Scope", { placeholder: "title" });
s.addText(B([
  "Limitations:",
  { text: "the guarantee holds on field classes, not on individual fields,", level: 1 },
  { text: "headline coverage is measured on a benchmark, because the counterfactual yield is unobservable on real farms,", level: 1 },
  { text: "no guarantee survives arbitrary unmeasured confounding, though the method degrades in the safe direction,", level: 1 },
  { text: "it is a research prototype; no recommendation has been tested on a working farm.", level: 1 },
  "Future scope:",
  { text: "validation on real survey data at the scale of the benchmark,", level: 1 },
  { text: "a field trial to test whether certified reductions hold in practice,", level: 1 },
  { text: "narrowing the class-level bound towards the field level without losing validity,", level: 1 },
  { text: "extension to phosphorus and potassium, and to other cereal systems.", level: 1 },
], 13.5), { placeholder: "body" });

// ========================================================== 19 Conclusion
s = addS("CONTENT");
s.addText("Conclusion", { placeholder: "title" });
s.addText(B([
  "Presented a method that certifies how far nitrogen can be reduced on a class of rice fields before yield loss exceeds a 5% tolerance, with a stated and verified error rate.",
  "The contribution is not a more accurate yield model but a different output: a calibrated bound on the causal effect of a reduction, valid simultaneously across the whole recommendation table, with explicit abstention.",
  "On 31,483 fields: 81.7% certified, mean reduction 16.1%, 23.5 kg N/ha released, class coverage 1.000 against a 0.90 target, false certification 8.3% against a 10% budget.",
  "The 23.5 kg/ha figure agrees with the 18 kg/ha reported independently by Coggins et al. (2025), reached by a different route.",
  "Against the nearest published method, which reports 0.912 coverage on a yield prediction, this attains 1.000 on a causal effect across 30 simultaneous tests.",
], 13.5), { placeholder: "body" });

// ========================================================== 20 Publication
s = addS("CONTENT");
s.addText("Publication", { placeholder: "title" });
s.addText(B([
  "Status: manuscript in preparation. No paper has been submitted or accepted at this stage.",
  "Working title: “Certified Maximum Safe Reduction: simultaneously valid conformal bounds on the yield cost of nitrogen reduction in rice”.",
  "Authors: Bhavneet Rana, Abhinav Kumar.",
  "Candidate venues:",
  { text: "Computers and Electronics in Agriculture,", level: 1 },
  { text: "Field Crops Research,", level: 1 },
  { text: "Precision Agriculture,", level: 1 },
  { text: "or a causal-inference workshop at a machine learning venue.", level: 1 },
  "Outstanding before submission: validation on the real survey at benchmark scale, and a field trial of certified reductions.",
], 13.5), { placeholder: "body" });

// ========================================================== 21 References
s = addS("CONTENT");
s.addText("References", { placeholder: "title" });
s.addText(B([
  "S. Coggins et al., “Data-driven strategies to improve nitrogen use efficiency of rice farming in South Asia,” Nature Sustainability, vol. 8, no. 1, pp. 22–33, 2025.",
  "H. S. Nayak et al., “Context-dependent agricultural intensification pathways to increase rice production in India,” Nature Communications, vol. 15, art. 8403, 2024.",
  "M. Iatrou, S. Mourelatos and C. Karydas, “Comparing XGBoost and Double Machine Learning for Predicting the Nitrogen Requirement of Rice,” Remote Sensing, vol. 18, no. 3, art. 420, 2026.",
  "A. Khan et al., “Smart sensing-enabled risk-aware nitrogen prescriptions via conformal profit bounds for precision agriculture,” Frontiers in Plant Science, vol. 17, art. 1821003, 2026.",
  "R. J. Tibshirani, R. F. Barber, E. J. Candès and A. Ramdas, “Conformal Prediction Under Covariate Shift,” NeurIPS, 2019.",
  "E. H. Kennedy, “Towards optimal doubly robust estimation of heterogeneous causal effects,” Electronic Journal of Statistics, vol. 17, no. 2, 2023.",
  "M. Islam et al., “Can Nano-Urea Partially Replace Conventional Urea in Rice Cultivation? A Systematic Review and Meta-Analysis,” Advances in Agriculture, 2026.",
], 11.5), { placeholder: "body" });

// ========================================================== 22 Thank you
s = addS("PLAIN");
s.addText("Thank You", { placeholder: "title" });
s.addText("Thank You", { x: 0.8, y: 2.6, w: 11.7, h: 1.0, fontSize: 40, bold: true,
  color: BLUE, align: "center", fontFace: "Arial", isTextBox: true, margin: 0 });
s.addText("Questions and discussion welcome", { x: 0.8, y: 3.8, w: 11.7, h: 0.4,
  fontSize: 15, color: INK, align: "center", fontFace: "Arial", isTextBox: true, margin: 0 });
s.addText("github.com/bhavneetrana/CRISP-N", { x: 0.8, y: 4.35, w: 11.7, h: 0.4,
  fontSize: 12, color: INK, align: "center", fontFace: "Arial", isTextBox: true, margin: 0 });

(async () => {
  const out = path.join(__dirname, "CRISP-N_Presentation.pptx");
  await pres.writeFile({ fileName: out });
  const { applyTheme } = require("/root/.claude/skills/synced/a9afbf30-2dc5-47fb-837a-9cf394b0be21_8e8b3640-e2fe-4841-9423-62cbd4b0c114/pptx/scripts/apply_theme.js");
  await applyTheme(out, THEME);
  console.log("built", out);
})();
