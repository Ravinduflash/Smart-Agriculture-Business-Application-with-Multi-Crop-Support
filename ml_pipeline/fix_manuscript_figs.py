# -*- coding: utf-8 -*-
"""Fix figure issues found in the exported PDF:
  1. delete old floating figures/caption boxes that duplicate the new ones
     (cloud overview, ThingSpeak light & potassium, old node photo) while
     keeping the Fritzing sensor-node schematic as Fig. 2
  2. disable style auto-numbering on the added captions (was rendering
     'Fig. 2. Fig. 2. ...' / 'TABLE I. TABLE II. ...')
  3. renumber figures to 1..9 with the Fritzing schematic as Fig. 2
  4. swap the potassium chart for a two-panel nitrogen + potassium figure
     (supervisor request) and update the related text
  5. shrink the two field photos so they sit side by side in one column
  6. restyle the new results headings (D/E/F) to match the template's look
"""
import copy
import docx
from docx.shared import Inches
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from pathlib import Path

DOC = Path(r"d:\lectures\Research\Manuscript.docx")
COL = Path(__file__).resolve().parent / "figures" / "col"

d = docx.Document(str(DOC))
paras = d.paragraphs


def find(substr, start=0):
    for i in range(start, len(paras)):
        if substr in paras[i].text:
            return i
    raise LookupError(substr)


def replace_in_para(p, old, new):
    for r in p.runs:
        if old in r.text:
            r.text = r.text.replace(old, new)
            return
    raise LookupError(f"{old!r} not in {p.text[:60]!r}")


# ---- 1. delete duplicated floating figures & caption boxes -------------
DEL_IMAGES = {"image1.png", "image4.png", "image5.png", "image6.jpeg"}
DEL_CAPTIONS = ["High level overview", "Potassium Levels",
                "Light Level Real Time", "Sensor Node Real World"]
removed = 0
for p in paras:
    for a in list(p._p.findall(".//" + qn("wp:anchor"))):
        img, cap = None, ""
        blip = a.find(".//" + qn("a:blip"))
        if blip is not None:
            part = d.part.related_parts[blip.get(qn("r:embed"))]
            img = part.partname.split("/")[-1]
        cap = " ".join(t.text or "" for t in a.findall(".//" + qn("w:t")))
        if (img in DEL_IMAGES) or any(k in cap for k in DEL_CAPTIONS):
            # climb to the enclosing w:r — floating shapes are usually
            # wrapped in mc:AlternateContent inside the run; removing only
            # the drawing's parent (mc:Choice) corrupts the document
            node = a
            while node is not None and node.tag != qn("w:r"):
                node = node.getparent()
            if node is None:
                continue
            node.getparent().remove(node)
            removed += 1
print("floating elements removed:", removed)

# ---- 2. disable auto-numbering on the added caption paragraphs ----------
def kill_numbering(p):
    pPr = p._p.get_or_add_pPr()
    numPr = OxmlElement("w:numPr")
    numId = OxmlElement("w:numId")
    numId.set(qn("w:val"), "0")
    numPr.append(numId)
    pPr.append(numPr)

for p in paras:
    if p.style.name == "figure caption" or (
            p.style.name == "table head" and p.text.strip().startswith("TABLE")):
        kill_numbering(p)

# ---- 3. renumber figures (highest first to avoid collisions) ------------
replace_in_para(paras[find("Fig. 8. Autoencoder reconstruction error")],
                "Fig. 8.", "Fig. 9.")
replace_in_para(paras[find("clean deployment D4 remain at 0.3% and 1.7%")],
                "(Fig. 8)", "(Fig. 9)")
replace_in_para(paras[find("Fig. 7. Observed vs. predicted air temperature")],
                "Fig. 7.", "Fig. 8.")
replace_in_para(paras[find("illustrates the 6-h-ahead prediction")],
                "Fig. 7 illustrates", "Fig. 8 illustrates")
replace_in_para(paras[find("Fig. 6. CO")], "Fig. 6.", "Fig. 7.")
replace_in_para(paras[find("dominant data-quality event")],
                "(Fig. 6)", "(Fig. 7)")

# nutrient figure caption replaces the potassium one (Fig. 5 -> Fig. 6)
i = find("Fig. 5. Soil potassium across deployment D1")
cap = paras[i]
for r in list(cap.runs):
    r._element.getparent().remove(r._element)
cap.add_run(
    "Fig. 6. Soil nitrogen (top) and potassium (bottom) across deployment "
    "D1, showing stepwise depletion consistent with nutrient uptake and "
    "leaching events.")

replace_in_para(paras[find("Fig. 4. Light level over four days")],
                "Fig. 4.", "Fig. 5.")
replace_in_para(paras[find("Fig. 3. Web application dashboard")],
                "Fig. 3.", "Fig. 4.")
replace_in_para(paras[find("Fig. 2. Field deployment at the Payagala")],
                "Fig. 2.", "Fig. 3.")
# in-text references
replace_in_para(paras[find("The UI is shown in Fig")], "Fig. 3", "Fig. 4")
i = find("Light level data (Fig. 4)")
p = paras[i]
runs = list(p.runs)
for r in runs[1:]:
    r._element.getparent().remove(r._element)
runs[0].text = (
    "Analysis of the Firebase data stream reveals important patterns. "
    "Light level data (Fig. 5) captures both the diurnal cycle and "
    "high-frequency variations from coastal cloud cover: critical for "
    "accurate daily light integral calculations. The parallel stepwise "
    "depletion of soil nitrogen and potassium (Fig. 6) \u2014 nitrogen "
    "being the primary driver of canopy greenness and vegetative growth "
    "\u2014 marks distinct nutrient-uptake periods and provides a "
    "quantitative trigger for targeted fertilization.")

# reference the field-photo figure from the sensor-node paragraph
i = find("The sensor node architecture is shown in Fig. 2")
paras[i].add_run(" The field deployment is shown in Fig. 3.")

# ---- 4. swap potassium chart image for the nutrient two-panel ----------
for p in paras:
    for inl in list(p._p.findall(".//" + qn("wp:inline"))):
        blip = inl.find(".//" + qn("a:blip"))
        if blip is None:
            continue
        part = d.part.related_parts[blip.get(qn("r:embed"))]
        name = part.partname.split("/")[-1]
        if name == "image15.png":                    # old potassium-only fig
            drawing = inl.getparent()
            run = drawing.getparent()
            run.getparent().remove(run)
            p.add_run().add_picture(str(COL / "fig_nutrients_col.png"),
                                    width=Inches(3.45))
            print("nutrient figure swapped in")

# ---- 5. photos side by side: shrink to 1.58 in --------------------------
EMU = 914400
for p in paras:
    for inl in p._p.findall(".//" + qn("wp:inline")):
        blip = inl.find(".//" + qn("a:blip"))
        if blip is None:
            continue
        name = d.part.related_parts[blip.get(qn("r:embed"))].partname.split("/")[-1]
        if name in ("image11.jpg", "image12.jpg"):
            ext = inl.find(qn("wp:extent"))
            cx, cy = int(ext.get("cx")), int(ext.get("cy"))
            ncx = int(1.58 * EMU)
            ncy = int(cy * ncx / cx)
            ext.set("cx", str(ncx)); ext.set("cy", str(ncy))
            aext = inl.find(".//" + qn("a:ext"))
            if aext is not None:
                aext.set("cx", str(ncx)); aext.set("cy", str(ncy))
            print("resized", name)

# ---- 6. restyle the new D/E/F results headings ---------------------------
model = paras[find("C. Analysis of Preliminary User Feedback")]
model_rPr = model.runs[0]._element.find(qn("w:rPr"))
for head in ["D. Dataset Consolidation and Sensor-Fault",
             "E. Microclimate Forecasting Performance",
             "F. Unsupervised Sensor-Fault Detection"]:
    hp = paras[find(head)]
    hp.alignment = model.alignment
    hp.paragraph_format.left_indent = model.paragraph_format.left_indent
    for r in hp.runs:
        old = r._element.find(qn("w:rPr"))
        if old is not None:
            r._element.remove(old)
        if model_rPr is not None:
            r._element.insert(0, copy.deepcopy(model_rPr))

d.save(str(DOC))
print("saved", DOC)
