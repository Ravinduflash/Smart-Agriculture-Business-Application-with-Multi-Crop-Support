# -*- coding: utf-8 -*-
"""Re-letter results subsections after inserting G, and trim the submission
version back to six pages."""
import docx
from pathlib import Path

SUB = Path(r"d:\lectures\Research\Manuscript SLAAI-ICAI 2026 (submission).docx")
FULL = Path(r"d:\lectures\Research\Manuscript.docx")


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


def relabel(path):
    """H <- old G(interim AI), I <- old H(impact); new G keeps its letter."""
    d = docx.Document(str(path))
    paras = d.paragraphs
    p = paras[find(paras, "H. Potential Impact on Crop Management")]
    set_text(p, "I. Potential Impact on Crop Management")
    p = paras[find(paras, "G. From Interim AI Recommendations")]
    set_text(p, "H. From Interim AI Recommendations to Validated ML")
    # cross-references to sections IV-E / IV-F are unchanged
    d.save(str(path))
    print("relettered", path.name)


def trim_submission():
    d = docx.Document(str(SUB))
    paras = d.paragraphs

    # Tighten the new advisory results paragraph
    i = find(paras, "The advisory layer covers Amaranthus and Kangkong")
    set_text(paras[i], (
        "The advisory layer covers the two crops cultivated at the test site. "
        "For the measured site conditions (mean 29.5 \u00b0C, 77% relative "
        "humidity) suitability scoring ranks Amaranthus above Kangkong, "
        "consistent with published optimal bands of 21\u201330 \u00b0C and "
        "25\u201330 \u00b0C and with the crop actually grown. Two harvest "
        "cycles recorded through the platform (33 and 31 days; 90.2 g and "
        "150 g per plant) fall within the published 35\u201340 day and "
        "80\u2013160 g envelopes, but two cycles cannot validate the "
        "estimator \u2014 they establish the ground-truth collection pathway "
        "for future work."))

    # Tighten the methodology paragraph
    i = find(paras, "Alongside the learned models, the platform provides")
    runs = paras[i].runs
    keep = runs[0].text  # bold prefix
    set_text(paras[i], "")
    paras[i].runs[0].text = keep
    paras[i].runs[0].bold = True
    paras[i].add_run(
        "Three deterministic advisories \u2014 crop suitability, planting "
        "window, and harvest timing \u2014 combine published agronomic "
        "parameters (optimal temperature and pH bands, days to harvest, "
        "seasonal sowing windows, fertilizer schedules from Sri Lankan "
        "Department of Agriculture and HORDI guidance) with the site's "
        "measured sensor history. Suitability is scored by deviation of "
        "measured means from each crop's optimal band; harvest estimates "
        "extend the published duration when mean temperature falls below it. "
        "Each output reports the rules and observations behind it. These are "
        "traceable rule-based tools, not trained models, and the interface "
        "marks that distinction so the two are never conflated.")

    # Recover space: condense the interim-advisor paragraph further
    i = find(paras, "The models of Sections IV-E and IV-F are now integrated")
    set_text(paras[i], (
        "The models of Sections IV-E and IV-F are integrated into the "
        "dashboard via ONNX Runtime Web: the browser fetches the most recent "
        "24 h of readings from Firestore, reconstructs the 15-minute feature "
        "grid, executes the six ridge forecasters and the autoencoder "
        "on-device through WebAssembly, and persists results to an "
        "mlPredictions collection. Forecasts and fault alerts are injected "
        "into the Gemini prompt as structured context, so the LLM explains "
        "validated model outputs rather than speculating from raw readings."))

    d.save(str(SUB))
    print("trimmed submission")


relabel(FULL)
relabel(SUB)
trim_submission()
