# -*- coding: utf-8 -*-
"""Build the SLAAI-ICAI 2026 camera-ready manuscript.

Starts from a fresh copy of 'Manuscript SLAAI-ICAI 2026 (submission).docx'
(never modified) and writes 'Manuscript SLAAI-ICAI 2026 (camera-ready).docx'.
Re-running overwrites the camera-ready file, so make manual Word edits only
after the last run.

Inputs: tables/forecast_results_common.csv (common_subset_eval.py) and
figures/cr/*.png (make_camera_ready_figs.py).

Citations are written as {key}; after all edits they are numbered in order
of first appearance (IEEE) and the reference list is rebuilt from REFS.
"""
import copy
import re
import shutil
import sys
from io import BytesIO
from pathlib import Path

import docx
import pandas as pd
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Pt
from docx.text.paragraph import Paragraph
from PIL import Image

HERE = Path(__file__).resolve().parent
SRC = Path(r"d:\lectures\Research\Manuscript SLAAI-ICAI 2026 (submission).docx")
DST = Path(sys.argv[1] if len(sys.argv) > 1 else
           r"d:\lectures\Research\Manuscript SLAAI-ICAI 2026 (camera-ready).docx")
FIG = HERE / "figures" / "cr"
TAB = HERE / "tables"
MINUS = "\u2212"

shutil.copyfile(SRC, DST)
d = docx.Document(str(DST))
body = d.element.body


# ---- helpers ---------------------------------------------------------------
def find(sub):
    for p in d.paragraphs:
        if sub in p.text:
            return p
    raise LookupError(sub)


def text_runs(p):
    return [r for r in p.runs if not r._element.xpath(".//w:drawing")]


def remove_el(el):
    el.getparent().remove(el)


def set_text(p, text, start=0):
    """Replace the text of p from text-run `start` on, keeping earlier runs
    (e.g. an 'Abstract' lead) and any runs that hold drawings."""
    runs = text_runs(p)
    if len(runs) <= start:
        p.add_run(text)
        return p
    runs[start].text = text
    for r in runs[start + 1:]:
        remove_el(r._element)
    return p


SCI_NAMES = re.compile(r"(Ipomoea aquatica|Amaranthus)")


def italicize_sci_names(p):
    """Split runs so every scientific name is italic, keeping all other
    run formatting (reviewer: scientific names must be italic)."""
    for run in text_runs(p):
        text = run.text
        if not SCI_NAMES.search(text):
            continue
        tpl = copy.deepcopy(run._element)
        parts = [s for s in SCI_NAMES.split(text) if s]
        prev = None
        for part in parts:
            if prev is None:
                r = run
            else:
                el = copy.deepcopy(tpl)
                prev.addnext(el)
                r = docx.text.run.Run(el, p)
            r.text = part
            if SCI_NAMES.fullmatch(part):
                r.italic = True
            prev = r._element


def set_lead(p, lead, rest):
    """Paragraph with a bold lead-in run followed by normal text."""
    runs = text_runs(p)
    b = runs[0]
    n = next((r for r in runs[1:] if not r.bold), None)
    b.text = lead
    if n is None:
        n = p.add_run()
    n.text = rest
    for r in runs:
        if r._element is not b._element and r._element is not n._element:
            remove_el(r._element)


def delete(p):
    remove_el(p._element)


def add_after(anchor, template_el, text, lead=None):
    el = copy.deepcopy(template_el)
    anchor_el = anchor._element if hasattr(anchor, "_element") else anchor
    anchor_el.addnext(el)
    p = Paragraph(el, d._body)
    if lead:
        set_lead(p, lead, text)
    else:
        set_text(p, text)
    return p


def set_extent(dr, cx, cy):
    dr.xpath(".//wp:extent")[0].set("cx", str(cx))
    dr.xpath(".//wp:extent")[0].set("cy", str(cy))
    for ext in dr.xpath(".//a:ext"):
        if ext.get("cx") is not None:
            ext.set("cx", str(cx))
            ext.set("cy", str(cy))


def replace_image(p, png, width_in=3.0, crop_box=None):
    dr = p._element.xpath(".//w:drawing")[0]
    rid = dr.xpath(".//a:blip")[0].get(qn("r:embed"))
    im = Image.open(png)
    if crop_box:
        im = im.crop(crop_box)
    buf = BytesIO()
    im.save(buf, format="PNG")
    d.part.related_parts[rid]._blob = buf.getvalue()
    w, h = im.size
    cx = int(width_in * 914400)
    set_extent(dr, cx, int(cx * h / w))


def resize_image(p, width_in):
    dr = p._element.xpath(".//w:drawing")[0]
    ext = dr.xpath(".//wp:extent")[0]
    cx0, cy0 = int(ext.get("cx")), int(ext.get("cy"))
    cx = int(width_in * 914400)
    set_extent(dr, cx, int(cy0 * cx / cx0))


def anchor_to_inline(p):
    """Turn the floating (anchored) picture in p into an inline picture and
    return the w:r that holds it, so it can sit directly above its caption."""
    dr = p._element.xpath(".//w:drawing")[0]
    anc = dr.find(qn("wp:anchor"))
    inline = anc.makeelement(qn("wp:inline"),
                             {"distT": "0", "distB": "0", "distL": "0", "distR": "0"})
    for tag in ("wp:extent", "wp:effectExtent", "wp:docPr",
                "wp:cNvGraphicFramePr", "a:graphic"):
        e = anc.find(qn(tag))
        if e is not None:
            inline.append(copy.deepcopy(e))
    dr.replace(anc, inline)
    return dr.getparent()


def set_cell(cell, text, bold=None, size=None):
    p = cell.paragraphs[0]
    runs = p.runs
    if runs:
        runs[0].text = text
        for r in runs[1:]:
            remove_el(r._element)
        run = runs[0]
    else:
        run = p.add_run(text)
    if bold is not None:
        run.bold = bold
    if size:
        run.font.size = Pt(size)


TBLPR_ORDER = ["tblStyle", "tblpPr", "tblOverlap", "bidiVisual",
               "tblStyleRowBandSize", "tblStyleColBandSize", "tblW", "jc",
               "tblCellSpacing", "tblInd", "tblBorders", "shd", "tblLayout",
               "tblCellMar", "tblLook", "tblCaption", "tblDescription"]


def insert_ordered(parent, el, order):
    """Insert el into parent before the first child that the OOXML schema
    places after it."""
    rank = {qn(f"w:{t}"): i for i, t in enumerate(order)}
    mine = rank[el.tag]
    for child in parent:
        if rank.get(child.tag, -1) > mine:
            child.addprevious(el)
            return
    parent.append(el)


def set_col_widths(table, dxa):
    tbl = table._tbl
    for gc, w in zip(tbl.tblGrid.gridCol_lst, dxa):
        gc.set(qn("w:w"), str(w))
    for tr in tbl.tr_lst:
        for tc, w in zip(tr.tc_lst, dxa):
            tcPr = tc.get_or_add_tcPr()
            tcW = tcPr.find(qn("w:tcW"))
            if tcW is None:
                tcW = tcPr.makeelement(qn("w:tcW"), {})
                tcPr.insert(0, tcW)
            tcW.set(qn("w:w"), str(w))
            tcW.set(qn("w:type"), "dxa")
    tblPr = tbl.tblPr
    for tag in ("w:tblW", "w:tblLayout", "w:tblCellMar"):
        old = tblPr.find(qn(tag))
        if old is not None:
            tblPr.remove(old)
    tblW = tblPr.makeelement(qn("w:tblW"), {qn("w:w"): str(sum(dxa)),
                                            qn("w:type"): "dxa"})
    layout = tblPr.makeelement(qn("w:tblLayout"), {qn("w:type"): "fixed"})
    mar = tblPr.makeelement(qn("w:tblCellMar"), {})
    for side in ("left", "right"):
        mar.append(mar.makeelement(qn(f"w:{side}"), {qn("w:w"): "40",
                                                     qn("w:type"): "dxa"}))
    for el in (tblW, layout, mar):
        insert_ordered(tblPr, el, TBLPR_ORDER)
    for tc in tbl.iter(qn("w:tc")):           # cell-level margins override
        tcPr = tc.tcPr
        if tcPr is not None and tcPr.find(qn("w:tcMar")) is not None:
            tcPr.remove(tcPr.find(qn("w:tcMar")))


BODY_TPL = copy.deepcopy(find("Table II summarizes the five deployments")._element)
H1_TPL = copy.deepcopy(find("CONCLUSION AND FUTURE WORK")._element)

# ---- authors (double-blind block removed at submission) -------------------
title = d.paragraphs[0]
abstract = d.paragraphs[1]
SUP1, SUP2 = "1", "2"
names = [("G. M. R. Dulshan", SUP1), ("H. O. N. P. Gunarathna", SUP1),
         ("S. G. S. Hewawalpita", SUP1), ("S. H. N. P. De Silva", SUP2)]
pa = abstract.insert_paragraph_before(style="Author")
for i, (n, s) in enumerate(names):
    pa.add_run(n)
    pa.add_run(s).font.superscript = True
    if i < len(names) - 1:
        pa.add_run(", ")
pb = abstract.insert_paragraph_before(style="Author")
pb.add_run(SUP1).font.superscript = True
pb.add_run("Department of Decision Sciences, University of Moratuwa, Moratuwa, "
           "Sri Lanka;  ")
pb.add_run(SUP2).font.superscript = True
pb.add_run("Faculty of Agriculture, University of Peradeniya, Peradeniya, Sri Lanka")
pc = abstract.insert_paragraph_before(style="Author")
pc.add_run("dulshangmr.21@uom.lk, gunarathnahonp.21@uom.lk, "
           "supungs@uom.lk, sssnuwanp@agri.pdn.ac.lk")
for p in (pa, pb, pc):
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(1)
pc.paragraph_format.space_after = Pt(8)

# ---- abstract ----------------------------------------------------------------
set_text(abstract, (
    "This paper presents the design, deployment, and evaluation of an "
    "integrated, serverless smart agriculture system for Sri Lankan "
    "smallholder leafy vegetable cultivation (Amaranthus and Kangkong). A low-cost "
    "Raspberry Pi sensor node feeds a Google Firebase backend and a React "
    "dashboard; five field deployments in Payagala, Kalutara (June\u2013"
    "October 2025) produced 23,166 multi-sensor readings at 5-minute "
    "resolution. For short-horizon forecasting of the "
    "node's enclosure temperature and humidity, a ridge model over lag "
    "features reduces 1-h error by 16% (temperature, MAE 1.53 \u00b0C) and "
    "28% (humidity) relative to the best naive baseline and significantly "
    "outperforms an LSTM, whereas at 6 h and 24 h no model, including the "
    "LSTM, reliably beats a same-time-yesterday forecast. For sensor-fault "
    "detection, detectors trained only on two weeks of clean commissioning "
    "data recover 100% of readings affected by a real ~150\u00d7 gas-sensor "
    "scaling fault (calibrated z-score F1 = 0.977; autoencoder ROC AUC = "
    "0.971) with under 2% false alarms on a later clean deployment. This "
    "fault and a stuck light channel are traced to a single on-site "
    "re-wiring event, and we show that a faulty channel in the commissioning "
    "data is learned as normal. All models are exported to ONNX (~20 kB in "
    "total) and run in the browser via ONNX Runtime Web, with the Google "
    "Gemini API used only to explain model outputs."), start=1)
# supervisor: keep 3-4 keywords only (drop Google Firebase, Sri Lanka, ...)
set_text(find("Smart Agriculture, Internet of Things (IoT), Machine Learning"),
         "Smart Agriculture, Internet of Things (IoT), Time-Series Forecasting, "
         "Sensor Fault Detection", start=2)

# ---- I. introduction ---------------------------------------------------------
p = find("This paper addresses this gap through the design")
set_text(p, p.text.replace("combining a calibrated IoT sensor network",
                           "combining a low-cost IoT sensor node"))
set_text(find("How can a multi-sensor IoT platform be effectively calibrated"), (
    "How can a low-cost multi-sensor IoT node be deployed, and its data "
    "quality assured, to capture agro-environmental data for leafy "
    "vegetable cultivation (Amaranthus spp. and Ipomoea aquatica) in a Sri "
    "Lankan coastal environment?"))
set_text(find("To what extent can a user-centric web application"), (
    "How can a user-centric web application present real-time data and "
    "AI-driven insights to stakeholders with varying technical literacy?"))
set_text(find("To what extent can the multi-deployment dataset collected"), (
    "Where does machine learning trained on the collected multi-deployment "
    "dataset add value over naive baselines for (a) short-horizon "
    "forecasting and (b) unsupervised sensor-fault detection, using models "
    "compact enough for in-browser inference?"))
set_text(find("The novelty of this work lies in the holistic integration"), (
    "This paper makes four contributions: (i) an end-to-end serverless "
    "platform (IoT node, Firebase backend, multilingual React dashboard) "
    "operated over five field deployments, yielding a 23,166-reading "
    "dataset whose faults are documented and traced to their root cause; "
    "(ii) a baseline-honest forecasting evaluation showing where learned "
    "models help (1 h) and where a naive forecast is as good as an LSTM "
    "(6\u201324 h); (iii) unsupervised sensor-fault detection trained only on "
    "commissioning data and evaluated on a real calibration fault, with the "
    "lesson that commissioning data must itself be verified; and (iv) "
    "in-browser inference of all models via ONNX Runtime Web, with an LLM "
    "used only to explain validated model outputs."))
delete(find("To address these questions, this paper: (i) designs"))
set_text(find("This paper is structured as follows"), (
    "Section II reviews related work, Section III describes the "
    "methodology, Section IV presents the results, Section V discusses them "
    "and their limitations, and Section VI concludes."))

# ---- II. related work --------------------------------------------------------
set_text(find("The field of smart agriculture has evolved significantly"), (
    "Smart agriculture applies IoT and ML to the inefficiencies of "
    "traditional farming {taha}, {joice}. Early work established IoT and "
    "wireless sensor networks for real-time monitoring of agro-environmental "
    "parameters {mondal}, typically streaming low-cost sensor data to cloud "
    "dashboards {penchalaiah}, while later systems added analytics "
    "and ML on the collected data {akhter}. In Sri Lanka, efforts include "
    "IoT crop monitoring {nowfeek}, ML-based vegetable price prediction "
    "{gamage}, crop disease identification {wijekoon}, and the AgriMIS "
    "Web-GIS platform {desilva}."))
set_text(find("Research then specializes: one track deploys"), (
    "Microclimate forecasting has mostly been studied in greenhouses. Jung "
    "et al. {jung} found an LSTM best among deep models for 5\u201330-min-ahead "
    "temperature and humidity; Morales-Garc\u00eda et al. {morales} found random "
    "forests best for 12\u201324-h indoor temperature on noisy IoT data; and "
    "Codeluppi et al. {codeluppi} ran temperature forecasters on edge "
    "hardware. Such studies seldom report naive baselines, although in "
    "general time-series forecasting simple linear models can outperform "
    "deep architectures {zeng}."))
set_text(find("In the Sri Lankan context, significant efforts include"), (
    "Sensor data quality is a recognised problem: a systematic review {teh} "
    "identified outliers, bias and drift as the most common faults and noted "
    "that evaluations rarely use real, documented faults. In agriculture, "
    "autoencoders {adkisson} and stream-based ensembles {moso} have been "
    "applied to anomaly detection. In-browser inference is feasible, but "
    "profiling of deep networks shows substantial overhead {wang}, which "
    "favours compact models."))
set_text(find("However, a critical review reveals a persistent gap"), (
    "As summarized in Table I, existing work tends to address these aspects "
    "in isolation: monitoring platforms with limited analytics, or models "
    "evaluated on curated datasets without a deployed data pipeline, while "
    "Sri Lankan platforms focus on a single function. To our knowledge, no "
    "prior work for Sri Lankan smallholder vegetables combines a "
    "field-deployed node with documented, root-caused faults, "
    "baseline-honest forecasting, and unsupervised fault detection deployed "
    "in the browser."))

# Table I: comparison with related work
set_text(find("TABLE I. COMPARATIVE ANALYSIS"),
         "TABLE I. COMPARISON WITH RELATED WORK (\u2013 = NOT ADDRESSED)")
t1 = d.tables[0]
tbl = t1._tbl
for tr in tbl.tr_lst:                                   # 6 -> 7 columns
    tr.append(copy.deepcopy(tr.tc_lst[-1]))
tbl.tblGrid.append(copy.deepcopy(tbl.tblGrid.gridCol_lst[-1]))
tbl.tr_lst[-1].addprevious(copy.deepcopy(tbl.tr_lst[1]))  # 7 -> 8 rows
T1 = [
    ["System", "Focus", "Multi-crop", "SL ctx.", "Fcst.", "Fault det.", "On-device"],
    ["Mondal & Rehena {mondal}", "IoT monitoring", "\u2013", "\u2013", "\u2013", "\u2013", "\u2013"],
    ["Gamage et al. {gamage}", "Price prediction", "\u2013", "Yes", "\u2013", "\u2013", "\u2013"],
    ["AgriMIS {desilva}", "Web-GIS", "Yes", "Yes", "\u2013", "\u2013", "\u2013"],
    ["Jung et al. {jung}", "Greenhouse fcst.", "\u2013", "\u2013", "Yes", "\u2013", "\u2013"],
    ["Codeluppi et al. {codeluppi}", "Edge fcst.", "\u2013", "\u2013", "Yes", "\u2013", "Yes"],
    ["Adkisson et al. {adkisson}", "Anomaly det.", "\u2013", "\u2013", "\u2013", "Yes", "\u2013"],
    ["Proposed", "Integrated", "Yes", "Yes", "Yes", "Yes", "Yes"],
]
for row, vals in zip(t1.rows, T1):
    for cell, v in zip(row.cells, vals):
        set_cell(cell, v, size=6.5)
set_col_widths(t1, [1400, 1000] + [490] * 5)

# ---- III. methodology --------------------------------------------------------
delete(find("This research employs a mixed-methods approach"))
set_text(find("The IoT sensor node is built around a Raspberry Pi 4"), (
    "The node is built around a Raspberry Pi 4 Model B. A DHT22 measures air "
    "temperature and humidity, a waterproof DS18B20 soil temperature, a "
    "BMP180 air pressure, and an RS-485 probe soil N, P and K; an ADS1115 "
    "16-bit ADC digitises the analog HW-080 resistive soil-moisture probe, "
    "light-dependent resistor (LDR), rain sensor and MQ135 gas sensor. "
    "Readings are logged locally to CSV and sent over Wi-Fi to an HTTPS "
    "Cloud Function that writes them to Cloud Firestore {firestore}, "
    "replacing the earlier ThingSpeak platform. The electronics and air "
    "sensors sit inside an inverted plastic basin with side ventilation "
    "holes and a glass rain cover. This housing protects the electronics "
    "but is not a radiation shield: under direct sun the glass cover and the "
    "Pi's own dissipation heat the enclosure (median daily maximum "
    "49.5 \u00b0C, against night-time readings of 27\u201328 \u00b0C), so "
    "temperature and humidity describe the enclosure microclimate. The node "
    "architecture is shown in Fig. 2 and the deployment in Fig. 3."))
# Fig. 2 floated away from its caption: make it an inline picture above it
fig2_run = anchor_to_inline(find("The node is built around a Raspberry Pi 4"))
fig2_p = find("Fig. 2. The sensor node architecture").insert_paragraph_before()
fig2_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
fig2_p._p.append(fig2_run)
resize_image(fig2_p, 3.0)
resize_image(Paragraph(find("Fig. 1. Three-tier serverless")._element.getprevious(),
                       d._body), 2.7)
set_text(find("The backend uses Google Firebase: the Realtime Database"), (
    "Cloud Firestore stores sensor readings, device configurations and model "
    "predictions; an HTTPS Cloud Function ingests readings from the node; "
    "and Firebase Authentication manages user access, so no persistent "
    "application server is needed."))
p = find("The frontend is a React + TypeScript single-page application")
set_text(p, p.text.replace("fetches real-time data via the Firebase REST API",
                           "reads data from Firestore"))
p = find("Fig. 4. Web application dashboard")
set_text(p, ("Fig. 4. ML Models page of the web application: in-browser ONNX "
             "inference of the ridge forecasters (1, 6 and 24 h ahead) and the "
             "autoencoder sensor-health check on the latest 24 h of readings."))
# new screenshot (live data, Sep 2026); the crop drops the bottom fade
fig4_src = Image.open(FIG / "fig4_ml_hub.jpg")
replace_image(Paragraph(p._element.getprevious(), d._body), FIG / "fig4_ml_hub.jpg",
              width_in=3.45, crop_box=(0, 0, fig4_src.width, 488))

set_text(find("All sensors are sampled at a fixed 5-minute interval"), (
    "All sensors are sampled every 5 minutes. Calibration was performed "
    "in-house, without laboratory reference measurements: the HW-080 "
    "soil-moisture probe uses a two-point calibration (dry soil: 25,570 raw "
    "counts; immersed in water: 11,922), so readings are reported as raw "
    "counts rather than volumetric water content; the DHT22 temperature is "
    "offset by \u22120.45 \u00b0C against the DS18B20; and the RS-485 NPK "
    "probe uses its factory calibration, checked only for a qualitative "
    "response to fertilizer, so its values are indicative trends rather than "
    "absolute concentrations {kabbur}. Automated range checks flag "
    "physically implausible values, and all data are logged locally to CSV "
    "before cloud upload."))

p = find("Readings are aggregated to a 15-minute grid")
set_lead(p, "Forecasting formulation: ", p.text.split(": ", 1)[1].replace(
    "Targets are air temperature, relative humidity, and raw soil moisture",
    "Targets are enclosure air temperature, relative humidity, and raw soil "
    "moisture"))
p = find("Two chronological splits are evaluated")
set_lead(p, "Data splits: ", p.text.split(": ", 1)[1] + (
    " All models and baselines are scored on identical test timestamps, "
    "those with a complete 24-h LSTM input window (485\u2013597 points over "
    "11\u201312 days within deployments; 175\u2013330 over 4\u20135 days in D4)."))
p = find("The winning models are exported to ONNX")
set_lead(p, "ONNX export and inference workflow: ", p.text.split(": ", 1)[1]
         .replace("(3) ONNX Runtime Web executes", "(3) ONNX Runtime Web {onnx} executes")
         .replace("readings are fetched from Firebase", "24 h of readings are fetched from Firestore")
         .replace("in the browser via WebAssembly;", "in the browser via WebAssembly and "
                  "results are stored in an mlPredictions collection;"))
set_lead(find("Three deterministic advisories"), "Knowledge-based decision support: ", (
    "three deterministic advisories (crop suitability, planting window, "
    "harvest timing) combine published agronomic parameters from Sri Lankan "
    "DOA/HORDI guidance {hordi} (optimal temperature and pH bands, days to "
    "harvest, sowing windows) with the site's measured sensor history. They "
    "are traceable rule-based tools, not trained models, and the interface "
    "marks that distinction."))
set_text(find("Forecasting is evaluated with MAE, RMSE"), (
    "Forecasting is evaluated with MAE, RMSE and R\u00b2, and with skill "
    "relative to the stronger of the two naive baselines (1 \u2212 "
    "MAE_model / MAE_best-naive); 95% confidence intervals for the "
    "ridge\u2013LSTM MAE difference come from a day-block bootstrap (2,000 "
    "resamples). Fault detection is evaluated against the plausibility "
    "reference labels using precision, recall, F1, ROC AUC, and the "
    "false-positive rate on a fully clean later deployment (D4)."))

# ---- IV. results ----------------------------------------------------------------
set_text(find("RESULTS AND DISCUSSION"), "RESULTS")
set_text(find("This section presents system performance, field-data analysis"),
         "This section reports system performance, data quality, the ML "
         "evaluation, and user feedback.")
# remove old IV-A and the light figure text; keep the two figure slots
old_a = find("A. Preliminary Data Analysis and Environmental Dynamics")
for el in [old_a._element.getprevious(), old_a._element,
           find("The continuous data stream from the sensor node")._element,
           find("Light level (Fig. 5) captures the diurnal cycle")._element]:
    if el.tag == qn("w:p") and (el is not old_a._element.getprevious()
                                or not Paragraph(el, d._body).text.strip()):
        remove_el(el)
cap5 = find("Fig. 5. Light level over four days")
img5 = cap5._element.getprevious()
cap6 = find("Fig. 6. Soil nitrogen (top) and potassium")
img6 = cap6._element.getprevious()

set_text(find("B. System Performance, Reliability, and Architecture"),
         "A. System Performance and User Feedback")
set_text(find("the sensor node maintained a system uptime of"), (
    "During the initial deployment phase the node maintained 87.25% uptime "
    "and 82.58% of Firebase writes succeeded, with failed transmissions "
    "logged locally to CSV for later synchronization. Power consumption was "
    "~2.7 W idle, ~4.0 W during 5-minute polling, and ~5.5 W at peak."))
delete(find("Power consumption measured ~2.7 W idle"))
delete(find("The migration from ThingSpeak to Firebase eliminated"))
delete(find("C. Analysis of Preliminary User Feedback"))
set_text(find("A thematic analysis of preliminary user feedback"), (
    "Informal feedback from early users highlighted three requirements: "
    "clearer data presentation with explanatory tooltips and multilingual "
    "support; predictive features (yield, disease, pest incidence, and "
    "soil-moisture trends); and mobile use, which the responsive design "
    "addresses."))

set_text(find("D. Dataset Consolidation and Sensor-Fault Characterization"),
         "B. Data Quality and Root Cause of Sensor Faults")
set_text(find("Table II summarizes the five deployments"), (
    "Table II summarizes the five deployments. The dominant data-quality "
    "event is a systematic scaling fault in the MQ135-derived gas channels "
    "during D1\u2013D2: median CO\u2082-equivalent readings of "
    "75,500\u2013131,900 ppm versus 490\u20131,250 ppm in the later deployments, "
    "an offset of roughly 150\u00d7 (Fig. 5). Minor fault classes are isolated "
    "spikes and int16 saturation (32,767) in the analog channels (<0.05% of "
    "readings). Overall, 46.9% of rows carry at least one channel fault."))
cap7 = find("Fig. 7. CO")
set_text(cap7, ("Fig. 5. CO\u2082-equivalent gas channel across the five "
                "deployments (log scale). D1\u2013D2 sit ~150\u00d7 above the "
                "plausible operating band (shaded) after the 22 June "
                "re-wiring event (Fig. 6)."))
p_root = add_after(cap7, BODY_TPL, (
    "Both this fault and a second one trace to a single field event "
    "(Fig. 6). On 22 June 2025 a loose sensor wire crashed the logging "
    "script; the node was re-wired on site by a team member unfamiliar "
    "with its wiring, after which logging resumed at 11:44. From that "
    "restart the gas channels read ~150\u00d7 high, and the LDR's day\u2013night "
    "signal moved to the rain channel, leaving the light channel stuck near "
    "930 counts (labelled 'Bright Light' even at night); it stayed stuck "
    "for the rest of the study. Neither fault stopped the node and range "
    "checks did not catch the stuck channel, so a restart after field "
    "maintenance should trigger an automatic channel check."))
p_root._element.addnext(img5)
img5.addnext(cap5._element)
replace_image(Paragraph(img5, d._body), FIG / "fig_rewire_event.png")
set_text(cap5, ("Fig. 6. The 22 June 2025 re-wiring event: the light channel "
                "loses its day\u2013night cycle and sticks near 930 counts, "
                "the cycle reappears on the rain channel, and the gas channel "
                "jumps ~150\u00d7."))
p_npk = add_after(cap5, BODY_TPL, (
    "The NPK probe readings show sharp spikes, consistent with irrigation or "
    "fertilizer application, each followed by decay to zero (Fig. 7): "
    "nitrogen is at or near zero from 26 June and potassium from 7 July, and "
    "nitrogen stays at 0 throughout D3b and D4. A fall from ~300 mg/kg to zero "
    "within days is not physically plausible, so these readings most likely "
    "reflect loss of probe\u2013soil contact or dry soil rather than nutrient "
    "depletion, and NPK values are treated as indicative only."))
p_npk._element.addnext(img6)
img6.addnext(cap6._element)
replace_image(Paragraph(img6, d._body), FIG / "fig_npk.png")
set_text(cap6, ("Fig. 7. Soil nitrogen (top) and potassium (bottom) across D1 "
                "(factory-calibrated probe): spikes followed by persistent "
                "zero readings, attributed to probe contact loss rather than "
                "nutrient depletion."))

# IV-D forecasting
set_text(find("E. Microclimate Forecasting Performance"),
         "C. Microclimate Forecasting Performance")
set_text(find("Table III reports MAE on the within-deployment split"), (
    "Table III reports MAE on identical test timestamps. Learned models add "
    "value mainly at 1 h: ridge regression over lag features cuts the error "
    "of the best naive baseline by 16% for temperature (1.53 \u00b0C) and 28% "
    "for humidity (3.76%), and is significantly better than the LSTM (the 95% "
    "CI of the MAE difference excludes zero for both targets). At 6 h and "
    "24 h no learned model beats the seasonal-naive forecast, i.e., the value "
    "at the same time on the previous day, by more than about 4%, and no "
    "ridge\u2013LSTM difference is significant (Fig. 8). Once the diurnal cycle "
    "is captured, the residual dynamics are close to linear, so a "
    "sub-kilobyte ridge model suffices for browser deployment, consistent "
    "with evidence that simple linear forecasters are hard to beat {zeng}."))
set_text(find("Two negative results are noteworthy"), (
    "Two further results bound what the data support. First, raw soil "
    "moisture is not forecastable beyond persistence: the 1-h persistence "
    "MAE is 178 raw counts (1.3% of the 13,648-count dry\u2013wet calibration "
    "span) and every learned model is worse, as the series behaves as a "
    "controlled random walk driven by discrete irrigation events. Second, on "
    "the unseen deployment D4 the 1-h gain transfers (16% for temperature, "
    "11% for humidity), but at 6 h no model beats the seasonal-naive "
    "baseline and at 24 h ridge is 47% (temperature) and 98% (humidity) "
    "worse, so re-siting a low-cost node is a genuine distribution shift "
    "that requires per-deployment recalibration."))
set_text(find("TABLE III. FORECASTING MAE"), (
    "TABLE III. FORECASTING MAE ON IDENTICAL TEST TIMESTAMPS, "
    "WITHIN-DEPLOYMENT SPLIT (BEST PER ROW IN BOLD; SKILL = RIDGE VS. BEST "
    "NAIVE BASELINE)"))
res = pd.read_csv(TAB / "forecast_results_common.csv")
res = res[res.split == "within"]
MODELS = ["persistence", "seasonal_naive_24h", "ridge", "random_forest",
          "xgboost", "lstm"]
TASKS = [("air_temp_c", "1h", "Air T 1 h"), ("air_temp_c", "6h", "Air T 6 h"),
         ("air_temp_c", "24h", "Air T 24 h"), ("humidity_percent", "1h", "RH 1 h"),
         ("humidity_percent", "6h", "RH 6 h"), ("humidity_percent", "24h", "RH 24 h")]
t3 = d.tables[2]
for cell, v in zip(t3.rows[0].cells, ["Task", "Pers.", "S-naive", "Ridge", "RF",
                                      "XGB", "LSTM", "Skill (%)"]):
    set_cell(cell, v, size=7.5)
for row, (tgt, hz, label) in zip(t3.rows[1:], TASKS):
    r = res[(res.target == tgt) & (res.horizon == hz)].set_index("model")
    maes = r.loc[MODELS, "MAE"]
    skill = r.loc["ridge", "skill_vs_best_baseline_%"]
    cells = row.cells
    set_cell(cells[0], label, bold=False, size=7.5)
    for c, m in zip(cells[1:7], MODELS):
        set_cell(c, f"{maes[m]:.2f}", bold=bool(maes[m] == maes.min()), size=7.5)
    s = f"{skill:+.0f}".replace("-", MINUS)
    set_cell(cells[7], s, bold=False, size=7.5)
set_col_widths(t3, [893] + [562] * 6 + [620])
replace_image(Paragraph(find("Fig. 8. Observed vs. predicted")._element.getprevious(),
                        d._body), FIG / "fig_forecast.png")
set_text(find("Fig. 8. Observed vs. predicted"), (
    "Fig. 8. Observed vs. predicted enclosure air temperature 6 h ahead on "
    "held-out test data (within-deployment split): ridge closely tracks the "
    "seasonal-naive forecast."))

# IV-E fault detection
set_text(find("F. Unsupervised Sensor-Fault Detection"),
         "D. Unsupervised Sensor-Fault Detection")
p = find("Table IV reports detection performance")
set_text(p, (
    "Table IV reports detection performance. Trained on two weeks of clean "
    "commissioning data, with thresholds set without label access, both the "
    "calibrated per-channel z-score detector and the autoencoder recover "
    "100% of the calibration-fault readings; the z-score attains the best F1 "
    "(0.977) and the autoencoder the best ranking quality (ROC AUC 0.971), "
    "with false alarms on the clean deployment D4 of 0.3% and 1.7% "
    "(Fig. 9). A naive maximum-|z| detector fails almost completely (recall "
    "0.6%): the stuck light channel varies by only 39 counts (interquartile "
    "range) in the training data, so even its clean z-scores reach ~17 "
    "(99.5th percentile) and set a global threshold above the gas-fault "
    "signal (|z| \u2248 13\u201315). Per-channel threshold calibration resolves "
    "this."))
add_after(p, BODY_TPL, (
    "The detectors also expose a pitfall of commissioning-based training. "
    "Before the 22 June event, when the light sensor still worked, the "
    "autoencoder flags 85% of the readings that the rule labels call clean, "
    "driven almost entirely by the light channel: the commissioning data "
    "(D3) contain the stuck channel, so the detector learned the faulty "
    "behaviour as normal and the working sensor as anomalous. Commissioning "
    "data must therefore be checked channel by channel before training."))
replace_image(Paragraph(find("Fig. 9. Autoencoder reconstruction error")._element
                        .getprevious(), d._body), FIG / "fig_anomaly.png")
set_text(find("Fig. 9. Autoencoder reconstruction error"), (
    "Fig. 9. Autoencoder reconstruction error over the study period (log "
    "scale) vs. reference fault labels. The fault era separates from clean "
    "data by an order of magnitude; early-D1 readings are flagged because "
    "the working light sensor differs from the stuck-sensor training data."))

# IV-F advisories
set_text(find("G. Knowledge-Based Agronomic Advisories"),
         "E. Knowledge-Based Agronomic Advisories")
set_text(find("Both target crops score highly for the site"), (
    "The advisory scores both target crops as suitable for the site. Because "
    "enclosure heating inflates daytime readings (study-period mean "
    "32.2 \u00b0C), its heat-exposure flag is unreliable; the daily median of "
    "28.9 \u00b0C lies inside both published optimal bands (21\u201330 \u00b0C "
    "Amaranthus, 25\u201330 \u00b0C Kangkong), consistent with both crops "
    "growing successfully at the site. Two harvest cycles recorded through "
    "the platform (33 and 31 days; 90.2 g and 150 g per plant) were slightly "
    "shorter than the published 35\u201340 days, with yields inside the "
    "80\u2013160 g envelope; two cycles are too few to validate the estimator, "
    "but they establish the ground-truth collection pathway."))

# old IV-H/IV-I repeat the ONNX workflow in Section III-D: removed
delete(find("H. From Interim AI Recommendations to Validated ML"))
delete(find("The initial deployment integrated the Google Gemini API"))
delete(find("The models of Sections IV-E and IV-F are integrated"))
delete(find("I. Potential Impact on Crop Management"))
delete(find("The validated pipeline shifts management from calendar"))

# ---- V. discussion and limitations (new) ----------------------------------------
concl = find("CONCLUSION AND FUTURE WORK")
h = copy.deepcopy(H1_TPL)
concl._element.addprevious(h)
set_text(Paragraph(h, d._body), "DISCUSSION AND LIMITATIONS")
p1 = add_after(h, BODY_TPL, (
    "RQ1: a low-cost node can deliver a multi-month field dataset, but data "
    "quality has to be engineered rather than assumed: one maintenance event "
    "introduced two silent faults, and 46.9% of rows carry at least one "
    "fault. RQ2: the platform presents live data, multilingual advice and "
    "model outputs in one mobile-friendly dashboard, but its effect on users "
    "has so far been assessed only informally. RQ3: machine learning adds "
    "clear value for 1-h forecasting and for fault detection, whereas beyond "
    "1 h a seasonal-naive forecast is as accurate as an LSTM, so the "
    "deployed sub-kilobyte models are an appropriate choice rather than a "
    "compromise."))
add_after(p1, BODY_TPL, (
    "These results have limitations. The study covers one site and four "
    "months, and test windows are short (11\u201312 days within deployments, "
    "4\u20135 days for D4). Temperature and humidity were measured inside an "
    "unshielded enclosure, so forecasts concern the enclosure microclimate; "
    "even purpose-built low-cost shields carry daytime biases of up to about "
    "3 \u00b0C {terando}, {lefevre}. The fault evaluation rests on one "
    "dominant real fault and rule-based reference labels. NPK and "
    "soil-moisture readings rely on in-house calibration without laboratory "
    "reference, which is known to be insufficient for absolute values "
    "{kabbur}, {adla}."))

# ---- VI. conclusion -------------------------------------------------------------
p = find("This paper presented the design, deployment, and evaluation")
p.style = d.styles["Body Text"]
set_text(p, (
    "This paper presented an integrated, serverless smart agriculture "
    "platform for the Sri Lankan context and the first machine-learning "
    "results trained on its own field data: a sub-kilobyte ridge model cuts "
    "1-h forecast error by 16\u201328% and matches or beats an LSTM, a "
    "seasonal-naive forecast suffices beyond 1 h, and unsupervised detectors "
    "recover 100% of a real ~150\u00d7 gas-calibration fault with under 2% "
    "false alarms, all running in the browser at zero marginal cloud cost."))
p = find("Key limitations define the future work")
p.style = d.styles["Body Text"]
set_text(p, (
    "Future work follows from the limitations: a ventilated radiation shield "
    "separated from the electronics, laboratory-referenced soil-moisture and "
    "NPK calibration, an automatic channel self-test after every restart, "
    "irrigation-event-aware soil-moisture models, automated per-deployment "
    "recalibration, longitudinal harvest records toward a yield model (two "
    "cycles so far, with pest losses of 17% and 0.7%), and a structured SUS "
    "usability study."))

# ---- references ------------------------------------------------------------------
REFS = {
    "taha": 'M. F. Taha et al., "Emerging technologies for precision crop management towards Agriculture 5.0: A comprehensive overview," Agriculture, vol. 15, no. 6, Art. no. 582, 2025.',
    "joice": 'A. Joice et al., "Applications of Raspberry Pi for precision agriculture\u2014A systematic review," Agriculture, vol. 15, no. 3, Art. no. 227, 2025.',
    "mondal": 'M. A. Mondal and Z. Rehena, "IoT based intelligent agriculture field monitoring system," in Proc. 8th Int. Conf. Cloud Comput., Data Sci. Eng. (Confluence), 2018.',
    "penchalaiah": 'N. Penchalaiah, J. N. Emmanuel, S. S. Kamal, and C. V. L. Narayana, "IoT based smart farming using ThingSpeak and MATLAB," in Lecture Notes in Electrical Engineering. Singapore: Springer, 2020, pp. 1273\u20131295.',
    "akhter": 'R. Akhter and S. A. Sofi, "Precision agriculture using IoT data analytics and machine learning," J. King Saud Univ.\u2014Comput. Inf. Sci., vol. 34, pp. 5602\u20135618, 2022.',
    "nowfeek": 'M. R. M. Nowfeek, "IoT based E-Crop: Smart agriculture monitoring system for Sri Lanka," J. Inf. Syst. Inf. Technol. (JISIT), 2021.',
    "gamage": 'R. Gamage et al., "Smart agriculture prediction system for vegetables grown in Sri Lanka," in Proc. IEEE 12th Annu. Inf. Technol., Electron. Mobile Commun. Conf. (IEMCON), 2021.',
    "wijekoon": 'J. L. Wijekoon et al., "An intelligent system for crop disease identification and dispersion forecasting in Sri Lanka," in Algorithms for Intelligent Systems. Singapore: Springer, 2022, pp. 187\u2013205.',
    "desilva": 'S. T. S. De Silva, R. P. De Silva, and N. D. K. Dayawansa, "An approach for common Web GIS platform for agriculture sector modernization in Sri Lanka," Trop. Agric. Res., vol. 36, no. 1, pp. 29\u201353, 2025.',
    "jung": 'D.-H. Jung, H. S. Kim, C. Jhin, H.-J. Kim, and S. H. Park, "Time-serial analysis of deep neural network models for prediction of climatic conditions inside a greenhouse," Comput. Electron. Agric., vol. 173, Art. no. 105402, 2020.',
    "morales": 'J. Morales-Garc\u00eda, A. Bueno-Crespo, R. Mart\u00ednez-Espa\u00f1a, and J. M. Cecilia, "Data-driven evaluation of machine learning models for climate control in operational smart greenhouses," J. Ambient Intell. Smart Environ., vol. 15, no. 1, pp. 3\u201317, 2023.',
    "codeluppi": 'G. Codeluppi, L. Davoli, and G. Ferrari, "Forecasting air temperature on edge devices with embedded AI," Sensors, vol. 21, no. 12, Art. no. 3973, 2021.',
    "zeng": 'A. Zeng, M. Chen, L. Zhang, and Q. Xu, "Are transformers effective for time series forecasting?," in Proc. AAAI Conf. Artif. Intell., vol. 37, no. 9, pp. 11121\u201311128, 2023.',
    "teh": 'H. Y. Teh, A. W. Kempa-Liehr, and K. I.-K. Wang, "Sensor data quality: A systematic review," J. Big Data, vol. 7, no. 1, Art. no. 11, 2020.',
    "adkisson": 'M. Adkisson, J. C. Kimmell, M. Gupta, and M. Abdelsalam, "Autoencoder-based anomaly detection in smart farming ecosystem," in Proc. IEEE Int. Conf. Big Data, 2021, pp. 3390\u20133399.',
    "moso": 'J. C. Moso, S. Cormier, C. de Runz, H. Fouchal, and J. M. Wandeto, "Anomaly detection on data streams for smart agriculture," Agriculture, vol. 11, no. 11, Art. no. 1083, 2021.',
    "wang": 'Q. Wang et al., "Anatomizing deep learning inference in web browsers," ACM Trans. Softw. Eng. Methodol., vol. 34, no. 2, pp. 1\u201343, 2025.',
    "adla": 'S. Adla, N. K. Rai, S. H. Karumanchi, S. Tripathi, M. Disse, and S. Pande, "Laboratory calibration and performance evaluation of low-cost capacitive and very low-cost resistive soil moisture sensors," Sensors, vol. 20, no. 2, Art. no. 363, 2020.',
    "kabbur": 'A. M. Kabbur and P. Pawar, "Real-time soil nutrient estimation using low-cost NPK sensors and soil-aware machine learning calibration," Smart Agric. Technol., vol. 15, Art. no. 102582, 2026.',
    "terando": 'A. J. Terando, E. Youngsteadt, E. K. Meineke, and S. G. Prado, "Ad hoc instrumentation methods in ecological studies produce highly biased temperature measurements," Ecol. Evol., vol. 7, no. 23, pp. 9890\u20139904, 2017.',
    "lefevre": 'A. Lefevre, B. Malet-Damour, and G. Rivi\u00e8re, "Development of a metrological framework based on irradiance and ventilation for the characterization and correction of low-cost radiation shield errors," Metrology, vol. 6, no. 3, Art. no. 50, 2026.',
    "firestore": 'Google LLC, "Cloud Firestore documentation," Firebase, 2024. [Online]. Available: https://firebase.google.com/docs/firestore',
    "onnx": 'Microsoft, "ONNX Runtime: Cross-platform, high performance ML inferencing," GitHub repository, 2024. [Online]. Available: https://github.com/microsoft/onnxruntime',
    "hordi": 'Department of Agriculture, Sri Lanka, "Crop cultivation guidelines: Amaranthus (Thampala) and Kangkong (Ipomoea aquatica)," Horticultural Crops Research and Development Institute (HORDI), Gannoruwa, Sri Lanka, 2025. [Online]. Available: https://doa.gov.lk',
}

# empty spacer paragraphs (keep those holding section breaks or pictures)
for el in list(body.iterchildren(qn("w:p"))):
    p = Paragraph(el, d._body)
    if (not p.text.strip() and not el.xpath(".//w:drawing")
            and not el.xpath("./w:pPr/w:sectPr")):
        remove_el(el)

# keep tables in one piece with their captions, and pictures with captions
for t in d.tables:
    rows = t.rows
    for i, row in enumerate(rows):
        trPr = row._tr.get_or_add_trPr()
        if trPr.find(qn("w:cantSplit")) is None:
            trPr.append(trPr.makeelement(qn("w:cantSplit"), {}))
        if i < len(rows) - 1:
            for c in row.cells:
                for cp in c.paragraphs:
                    cp.paragraph_format.keep_with_next = True
    cap = t._tbl.getprevious()
    if cap is not None and cap.tag == qn("w:p"):
        Paragraph(cap, d._body).paragraph_format.keep_with_next = True
find("METHODOLOGY").paragraph_format.space_before = Pt(10)

# every old numeric citation must have been rewritten as a key
leftover = [p.text for p in d.paragraphs
            if re.search(r"\[\d+\]", p.text) and p.style.name != "references"]
assert not leftover, leftover

order = []
for t in body.iter(qn("w:t")):
    for k in re.findall(r"\{(\w+)\}", t.text or ""):
        if k not in order:
            order.append(k)
missing = [k for k in order if k not in REFS]
assert not missing, missing
num = {k: i + 1 for i, k in enumerate(order)}
for t in body.iter(qn("w:t")):
    if t.text and "{" in t.text:
        t.text = re.sub(r"\{(\w+)\}", lambda m: f"[{num[m.group(1)]}]", t.text)

refs_old = [p for p in d.paragraphs if p.style.name == "references"]
ref_tpl = copy.deepcopy(refs_old[0]._element)
sect_holder = next(p for p in refs_old if p._element.xpath("./w:pPr/w:sectPr"))
two_col = copy.deepcopy(sect_holder._element.xpath("./w:pPr/w:sectPr")[0])
for p in refs_old:
    delete(p)
# references run to the end of the document in two columns
final = body.find(qn("w:sectPr"))
final.getparent().replace(final, two_col)
anchor = find("REFERENCES")._element
for k in order:
    el = copy.deepcopy(ref_tpl)
    anchor.addnext(el)
    rp = Paragraph(el, d._body)
    set_text(rp, f"[{num[k]}] {REFS[k]}")
    if "http" in REFS[k]:                     # avoid stretched justified URLs
        rp.alignment = WD_ALIGN_PARAGRAPH.LEFT
    anchor = el

# disclosure heading in black capitals like REFERENCES (not theme blue)
r = find("Generative AI Disclosure").runs[0]
r.text = "GENERATIVE AI DISCLOSURE"
r._r.get_or_add_rPr().get_or_add_color().set(qn("w:val"), "auto")

for p in d.paragraphs:
    italicize_sci_names(p)
for t in d.tables:
    for row in t.rows:
        for cell in row.cells:
            for p in cell.paragraphs:
                italicize_sci_names(p)

d.save(str(DST))
unused = sorted(set(REFS) - set(order))
print(f"saved {DST}\n{len(order)} references cited; unused: {unused}")
