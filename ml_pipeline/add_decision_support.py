# -*- coding: utf-8 -*-
"""Add the knowledge-based decision-support layer and the harvest-cycle
limitation to both manuscript versions."""
import docx
from pathlib import Path

DOCS = [
    Path(r"d:\lectures\Research\Manuscript.docx"),
    Path(r"d:\lectures\Research\Manuscript SLAAI-ICAI 2026 (submission).docx"),
]


def find(paras, substr):
    for i, p in enumerate(paras):
        if substr in p.text:
            return i
    raise LookupError(substr)


def insert_before(anchor, text, style=None, bold_prefix=None):
    p = anchor.insert_paragraph_before()
    if style:
        p.style = p.part.document.styles[style]
    if bold_prefix:
        p.add_run(bold_prefix).bold = True
    if text:
        p.add_run(text)
    return p


for path in DOCS:
    d = docx.Document(str(path))
    paras = d.paragraphs
    short = "submission" in path.name

    # ---- Methodology: describe the advisory layer ----------------------
    anchor = paras[find(paras, "Evaluation Protocol")]
    insert_before(
        anchor,
        "Alongside the learned models, the platform provides three "
        "deterministic advisories: crop suitability scoring, planting-window "
        "guidance, and harvest-time estimation. These combine published "
        "agronomic parameters for the target crops \u2014 optimal temperature "
        "and pH bands, days to harvest, seasonal sowing windows and "
        "fertilizer schedules from Sri Lankan Department of Agriculture and "
        "HORDI cultivation guidance \u2014 with the site's measured sensor "
        "history. Suitability is scored by the deviation of measured mean "
        "conditions from each crop's published optimal band, and harvest "
        "estimates adjust the published duration when mean temperature falls "
        "below the optimal range. Each output reports the rules and "
        "observations that produced it. These are traceable rule-based tools, "
        "not trained statistical models; that distinction is surfaced in the "
        "interface so that model-derived and knowledge-derived outputs are "
        "never conflated.",
        style="Body Text",
        bold_prefix="Knowledge-based decision support: ")

    # ---- Results: brief subsection -------------------------------------
    anchor = paras[find(paras, "G. From Interim AI Recommendations")]
    insert_before(anchor, "G. Knowledge-Based Agronomic Advisories",
                  style="Heading 2")
    insert_before(
        anchor,
        "The advisory layer covers Amaranthus and Kangkong, the two crops "
        "cultivated at the test site. For the measured site conditions "
        "(mean 29.5 \u00b0C, 77% relative humidity) the suitability score "
        "ranks Amaranthus above Kangkong, consistent with the published "
        "optimal bands of 21\u201330 \u00b0C and 25\u201330 \u00b0C "
        "respectively, and with the crop actually grown. Two complete harvest "
        "cycles recorded through the platform provide an initial check on the "
        "harvest-time estimates: cycles of 33 and 31 days against a published "
        "35\u201340 day range, yielding 90.2 g and 150 g per plant against a "
        "published 80\u2013160 g range. Both fall within the expected "
        "envelope, but two cycles cannot validate the estimator; they "
        "establish the ground-truth collection pathway for future work.",
        style="Body Text")

    # ---- Conclusion: replace the vague labelled-data sentence -----------
    i = find(paras, "Key limitations define the future work")
    p = paras[i]
    run = p.runs[1] if len(p.runs) > 1 else p.runs[0]
    run.text = run.text.replace(
        "The secondary crop (Kangkong) and the originally envisioned yield "
        "and disease models await sufficient labeled data.",
        "Two complete harvest cycles were recorded (90.2 g and 150 g per "
        "plant, with pest losses of 17% and 0.7%), far short of what a "
        "validated yield model requires; the advisory layer therefore remains "
        "knowledge-based until longitudinal harvest data accumulates.")

    # ---- Abstract: mention the advisory layer (full version only) -------
    if not short:
        ab = paras[find(paras, "Abstract")]
        r = ab.runs[1] if len(ab.runs) > 1 else ab.runs[0]
        r.text = r.text.replace(
            "Interim AI-driven recommendations are provided via the Google "
            "Gemini API.",
            "A knowledge-based advisory layer derived from published "
            "Department of Agriculture parameters complements the learned "
            "models with traceable crop-suitability, planting-window and "
            "harvest-timing guidance.")

    d.save(str(path))
    print("updated", path.name)
