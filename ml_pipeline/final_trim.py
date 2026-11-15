# -*- coding: utf-8 -*-
"""Fix the auto-numbered reference and trim the submission to six pages."""
import docx
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from pathlib import Path

DOCS = [
    Path(r"d:\lectures\Research\Manuscript.docx"),
    Path(r"d:\lectures\Research\Manuscript SLAAI-ICAI 2026 (submission).docx"),
]
SUB = DOCS[1]


def find(paras, substr):
    for i, p in enumerate(paras):
        if substr in p.text:
            return i
    raise LookupError(substr)


def set_text(p, text):
    runs = p.runs
    if not runs:
        p.add_run(text)
        return
    runs[0].text = text
    for r in runs[1:]:
        r._element.getparent().remove(r._element)


def kill_numbering(p):
    pPr = p._p.get_or_add_pPr()
    numPr = OxmlElement("w:numPr")
    numId = OxmlElement("w:numId")
    numId.set(qn("w:val"), "0")
    numPr.append(numId)
    pPr.append(numPr)


# ---- both versions: stop the DOA reference auto-numbering ---------------
for path in DOCS:
    d = docx.Document(str(path))
    for p in d.paragraphs:
        if p.style.name == "references" and "Department of Agriculture" in p.text:
            kill_numbering(p)
    d.save(str(path))
    print("numbering fixed in", path.name)

# ---- submission only: recover ~20 lines --------------------------------
d = docx.Document(str(SUB))
paras = d.paragraphs

# 1. Advisory results paragraph -> two sentences
i = find(paras, "The advisory layer covers the two crops")
set_text(paras[i], (
    "For the measured site conditions (mean 29.5 \u00b0C, 77% relative "
    "humidity) suitability scoring ranks Amaranthus above Kangkong, "
    "consistent with their published optimal bands (21\u201330 \u00b0C and "
    "25\u201330 \u00b0C) and with the crop actually grown. Two harvest cycles "
    "recorded through the platform (33 and 31 days; 90.2 g and 150 g per "
    "plant) fall within the published 35\u201340 day and 80\u2013160 g "
    "envelopes \u2014 too few to validate the estimator, but they establish "
    "the ground-truth collection pathway."))

# 2. Methodology advisory paragraph -> tighter
i = find(paras, "Three deterministic advisories")
prefix = paras[i].runs[0].text
set_text(paras[i], "")
paras[i].runs[0].text = prefix
paras[i].runs[0].bold = True
paras[i].add_run(
    "Three deterministic advisories \u2014 crop suitability, planting window "
    "and harvest timing \u2014 combine published agronomic parameters "
    "(optimal temperature and pH bands, days to harvest, sowing windows, "
    "fertilizer schedules from Sri Lankan DOA/HORDI guidance [21]) with the "
    "site's measured sensor history. Suitability scores the deviation of "
    "measured means from each crop's optimal band; harvest estimates extend "
    "the published duration when mean temperature falls below it. Each output "
    "reports the rules behind it. These are traceable rule-based tools, not "
    "trained models, and the interface marks that distinction.")

# 3. Section IV-A: drop a sentence already covered by Figs. 5-6
i = find(paras, "Analysis of the Firebase data stream reveals")
set_text(paras[i], (
    "Light level (Fig. 5) captures the diurnal cycle and high-frequency "
    "variation from coastal cloud cover, and the parallel stepwise depletion "
    "of soil nitrogen and potassium (Fig. 6) \u2014 nitrogen being the "
    "primary driver of canopy greenness \u2014 marks nutrient-uptake periods "
    "that provide a quantitative trigger for targeted fertilization."))

# 4. Related-work paragraph: condense
i = find(paras, "Subsequent research specializes into distinct tracks")
set_text(paras[i], (
    "Research then specializes: one track deploys low-cost IoT sensing for "
    "temperature, humidity and soil moisture [2], [12], typically "
    "transmitting to cloud services for visualization [17]; a second applies "
    "ML to agricultural data, including regression for yield prediction "
    "[13], [14] and CNNs for image-based disease detection [15], [16]."))

d.save(str(SUB))
print("trimmed submission")
