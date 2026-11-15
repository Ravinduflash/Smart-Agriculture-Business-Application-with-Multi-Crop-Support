# -*- coding: utf-8 -*-
"""Correct the advisory results claim: the suitability ranking depends on the
averaging window and does not robustly favour one crop, so the paper should
report what the tool actually shows rather than a directional ranking."""
import docx
from pathlib import Path

DOCS = [
    Path(r"d:\lectures\Research\Manuscript.docx"),
    Path(r"d:\lectures\Research\Manuscript SLAAI-ICAI 2026 (submission).docx"),
]

FULL = (
    "Both target crops score highly for the site: over the study period the "
    "mean air temperature of 32.2 \u00b0C sits above the published optimal "
    "bands of 21\u201330 \u00b0C (Amaranthus) and 25\u201330 \u00b0C "
    "(Kangkong), while the daily median of 28.9 \u00b0C falls inside both, so "
    "the advisory flags heat exposure rather than discriminating strongly "
    "between them \u2014 a result consistent with both crops being cultivated "
    "successfully at the site. Two complete harvest cycles recorded through "
    "the platform provide an initial check on the harvest-time estimates: "
    "cycles of 33 and 31 days against a published 35\u201340 day range, "
    "yielding 90.2 g and 150 g per plant against a published 80\u2013160 g "
    "range. Both fall within the expected envelope, but two cycles cannot "
    "validate the estimator; they establish the ground-truth collection "
    "pathway for future work."
)

SHORT = (
    "Both target crops score highly for the site: the study-period mean air "
    "temperature of 32.2 \u00b0C sits above the published optimal bands "
    "(21\u201330 \u00b0C Amaranthus, 25\u201330 \u00b0C Kangkong) while the "
    "daily median of 28.9 \u00b0C falls inside both, so the advisory flags "
    "heat exposure rather than discriminating strongly between them \u2014 "
    "consistent with both crops being grown successfully at the site. Two "
    "harvest cycles recorded through the platform (33 and 31 days; 90.2 g and "
    "150 g per plant) fall within the published 35\u201340 day and "
    "80\u2013160 g envelopes \u2014 too few to validate the estimator, but "
    "they establish the ground-truth collection pathway."
)

for path in DOCS:
    d = docx.Document(str(path))
    short = "submission" in path.name
    target = None
    for p in d.paragraphs:
        if ("suitability score ranks Amaranthus" in p.text
                or "suitability scoring ranks Amaranthus" in p.text
                or "The advisory layer covers" in p.text
                or "For the measured site conditions" in p.text):
            target = p
            break
    if target is None:
        print("no advisory paragraph found in", path.name)
        continue
    runs = target.runs
    runs[0].text = SHORT if short else FULL
    for r in runs[1:]:
        r._element.getparent().remove(r._element)
    d.save(str(path))
    print("corrected advisory claim in", path.name)
