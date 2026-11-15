# -*- coding: utf-8 -*-
"""Insert Figs. 1-5 (architecture, node photos, web UI, light, potassium)
into Manuscript.docx and renumber the ML figures to Figs. 6-8."""
import docx
from docx.shared import Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from pathlib import Path

DOC = Path(r"d:\lectures\Research\Manuscript.docx")
COL = Path(__file__).resolve().parent / "figures" / "col"
WEBUI = Path(r"d:\lectures\Research\web ui.png")

d = docx.Document(str(DOC))
paras = d.paragraphs


def find(substr, start=0):
    for i in range(start, len(paras)):
        if substr in paras[i].text:
            return i
    raise LookupError(substr)


def replace_in_para(p, old, new):
    done = False
    for r in p.runs:
        if old in r.text:
            r.text = r.text.replace(old, new)
            done = True
    if not done:
        raise LookupError(f"{old!r} not found as a single run in: {p.text[:60]}")


def insert_pictures_before(anchor, items, caption, width):
    p = anchor.insert_paragraph_before()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for k, path in enumerate(items):
        if k:
            p.add_run(" ")
        p.add_run().add_picture(str(path), width=Inches(width))
    c = anchor.insert_paragraph_before()
    c.style = d.styles["figure caption"]
    c.add_run(caption)


# ---- 1. renumber ML figures (8 <- 7 <- 6 <- 5, highest first) ----------
replace_in_para(paras[find("Fig. 7. Autoencoder reconstruction error")],
                "Fig. 7.", "Fig. 8.")
replace_in_para(paras[find("clean deployment D4 remain at 0.3% and 1.7%")],
                "(Fig. 7)", "(Fig. 8)")
replace_in_para(paras[find("Fig. 6. Observed vs. predicted air temperature")],
                "Fig. 6.", "Fig. 7.")
replace_in_para(paras[find("illustrates the 6-h-ahead prediction")],
                "Fig. 6 illustrates", "Fig. 7 illustrates")
replace_in_para(paras[find("Fig. 5. CO")], "Fig. 5.", "Fig. 6.")
replace_in_para(paras[find("dominant data-quality event")],
                "(Fig. 5)", "(Fig. 6)")

# ---- 2. insert Figs. 1-5 ------------------------------------------------
# Fig. 1: architecture, after the paragraph that cites it
i = find("A high-level overview is shown in Fig. 1")
insert_pictures_before(paras[i + 1], [COL / "fig_arch_col.png"],
    "Fig. 1. Three-tier serverless system architecture.", 3.1)

# Fig. 2: node + plot photos, before the 'Cloud Backend' block
i = find("Cloud Backend (Google Firebase)")
insert_pictures_before(paras[i],
    [COL / "photo_node.jpg", COL / "photo_plot.jpg"],
    "Fig. 2. Field deployment at the Payagala test site: (left) Raspberry "
    "Pi sensor node with ADS1115 interface board; (right) Amaranthus "
    "experimental plot with the node at its edge.", 1.68)

# Fig. 3: web UI, after the paragraph that cites it
i = find("Fig. 3")
insert_pictures_before(paras[i + 1], [WEBUI],
    "Fig. 3. Web application dashboard: live sensor cards, AI Farming "
    "Advisor, and yield prediction / disease detection panels.", 3.45)

# Figs. 4-5: light + potassium, after the results paragraph citing them
i = find("Light level data (Fig. 4)")
anchor = paras[i + 1]
insert_pictures_before(anchor, [COL / "fig_light_col.png"],
    "Fig. 4. Light level over four days of deployment D1: diurnal cycle "
    "with high-frequency variation from coastal cloud cover.", 3.45)
insert_pictures_before(anchor, [COL / "fig_potassium_col.png"],
    "Fig. 5. Soil potassium across deployment D1, showing stepwise "
    "declines consistent with nutrient uptake and leaching events.", 3.45)

d.save(str(DOC))
chk = docx.Document(str(DOC))
print("saved. images:", len(chk.inline_shapes), "| tables:", len(chk.tables))
for p in chk.paragraphs:
    if p.style.name == "figure caption":
        print("  ", p.text[:80])
