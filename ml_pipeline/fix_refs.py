# -*- coding: utf-8 -*-
"""Drop the duplicated reference [19] (same work as [3]), renumber the tail,
and cite the DOA/HORDI cultivation guidance used by the advisory layer."""
import re
import docx
from pathlib import Path

DOCS = [
    Path(r"d:\lectures\Research\Manuscript.docx"),
    Path(r"d:\lectures\Research\Manuscript SLAAI-ICAI 2026 (submission).docx"),
]

for path in DOCS:
    d = docx.Document(str(path))
    refs = [p for p in d.paragraphs if p.style.name == "references"
            and p.text.strip().startswith("[")]

    # remove the duplicate [19]
    dup = next(p for p in refs if p.text.strip().startswith("[19]"))
    dup._element.getparent().remove(dup._element)

    # renumber what followed: [20] -> [19], [21] -> [20]
    for p in d.paragraphs:
        if p.style.name != "references":
            continue
        t = p.text.strip()
        for old, new in (("[20]", "[19]"), ("[21]", "[20]")):
            if t.startswith(old) and p.runs:
                p.runs[0].text = p.runs[0].text.replace(old, new, 1)
                break

    # append the agronomic guidance citation as [21]
    last = [p for p in d.paragraphs if p.style.name == "references"][-1]
    new_ref = last.insert_paragraph_before()
    new_ref.style = d.styles["references"]
    new_ref.add_run(
        "[21] Department of Agriculture, Sri Lanka, \"Crop cultivation "
        "guidelines: Amaranthus (Thampala) and Kangkong (Ipomoea aquatica) "
        "\u2014 HORDI technical guidance,\" Horticultural Crops Research and "
        "Development Institute, Gannoruwa, Sri Lanka.")
    # move it after the current last reference
    last._element.addnext(new_ref._element)

    # cite it where the advisory layer is described
    for p in d.paragraphs:
        if "Department of Agriculture and HORDI" in p.text or \
           "Department of Agriculture and " in p.text:
            for r in p.runs:
                if "HORDI" in r.text and "[21]" not in r.text:
                    r.text = r.text.replace(
                        "HORDI guidance)", "HORDI guidance [21])", 1)
                    r.text = r.text.replace(
                        "HORDI cultivation guidance \u2014",
                        "HORDI cultivation guidance [21] \u2014", 1)
                    break

    d.save(str(path))
    print("fixed refs in", path.name)
