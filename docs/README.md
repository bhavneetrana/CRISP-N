# Documentation

Four documents, in the order they are usually wanted.

| Document | Answers |
|---|---|
| **[CRISP_N_Colab.ipynb](../notebooks/CRISP_N_Colab.ipynb)** ([open in Colab](https://colab.research.google.com/github/bhavneetrana/CRISP-N/blob/main/notebooks/CRISP_N_Colab.ipynb)) | Reproduces every accuracy figure from scratch in a browser — yield metrics, coverage, false certification and the policy comparison. Section 8 of the comparison PDF tabulates its output. |
| **[CRISP-N_IEEE_Paper.pdf](CRISP-N_IEEE_Paper.pdf)** | The paper, in IEEE conference format: abstract, index terms, problem formulation, Algorithm 1, seven tables of results and ablations, IEEE references. Built by `scripts/build_ieee_paper.py`. |
| **[CRISP-N_Presentation.pptx](CRISP-N_Presentation.pptx)** | The 22-slide project presentation, in the structure a university viva expects. Built by `scripts/build_presentation.js`. |
| **[CRISP-N_Project_Report_Academic.pdf](CRISP-N_Project_Report_Academic.pdf)** | The formal project report: abstract, literature survey, methodology with equations, hyperparameters, results, conclusion, references. Built by `scripts/build_academic_report.py`. |
| **[CRISP-N_Project_Explanation.pdf](CRISP-N_Project_Explanation.pdf)** | The short one. What the project does, how it works, what it measured, and what is new — for a reader seeing it for the first time. Built by `scripts/build_explanation.py`. |
| **[CRISP-N_Accuracy_Comparison.pdf](CRISP-N_Accuracy_Comparison.pdf)** | How CRISP-N's measured accuracy relates to the published papers behind its dataset — and why most of those numbers cannot honestly be put in one column. Built by `scripts/build_comparison.py`. |
| **[CRISP-N_Project_Report.pdf](CRISP-N_Project_Report.pdf)** | The whole project in one 15-page PDF: what it does, what research came before, what is new, which concepts and technologies it uses, results and limitations. Built by `scripts/build_report.py` from the committed results, so it cannot drift. |
| **[INNOVATION.md](INNOVATION.md)** | What is new here, what existed before, and the five contributions — with citations. Start here for a viva or a reviewer. |
| **[METHODOLOGY.md](METHODOLOGY.md)** | How the certificate is built, step by step, and every assumption it rests on. |
| **[RESULTS.md](RESULTS.md)** | Every measured number, including the inconvenient ones, and where each table comes from. |
| **[PAPER_OUTLINE.md](PAPER_OUTLINE.md)** | A section-by-section plan for the write-up, with figure and table lists, and what to do if the main result comes out negative. |
| **[DEPLOYMENT.md](DEPLOYMENT.md)** | Running the API and web UI locally, in Docker, or on a host. |

The raw outputs those documents quote are committed in
[`../results/`](../results/), so any number can be checked without a rerun.
