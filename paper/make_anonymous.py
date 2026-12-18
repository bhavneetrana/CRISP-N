"""Make a double-blind copy of the paper: python paper/make_anonymous.py

Removes names, affiliations, the code link and the acknowledgment, and turns the
reference to our earlier design into a third-person citation.
"""
import re
from pathlib import Path

P = Path(__file__).resolve().parent
s = (P / "CRISP-N_Paper.tex").read_text()
s = re.sub(r"\\author\{.*?\}\}\n", "\\\\author{\\\\IEEEauthorblockN{Anonymous submission}}\n", s, flags=re.S)
s = re.sub(r"\\section\*\{Code Availability\}.*?(?=\\section\*\{Acknowledgment\})", "", s, flags=re.S)
s = re.sub(r"\\section\*\{Acknowledgment\}.*?(?=\\begin\{thebibliography\})", "", s, flags=re.S)
s = re.sub(r"\\bibitem\{crispn\}.*\n", "\\\\bibitem{crispn} Anonymous, ``An earlier certification design,'' omitted for review.\n", s)
(P / "CRISP-N_Paper_Anonymous.tex").write_text(s)
