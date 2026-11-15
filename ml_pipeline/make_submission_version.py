# -*- coding: utf-8 -*-
"""Produce the 6-page SLAAI-ICAI 2026 submission version:
condensed prose, double-blind safe, with the required generative-AI
disclosure. Operates on 'Manuscript SLAAI-ICAI 2026 (submission).docx'."""
import docx
from pathlib import Path

DOC = Path(r"d:\lectures\Research\Manuscript SLAAI-ICAI 2026 (submission).docx")
d = docx.Document(str(DOC))
paras = d.paragraphs


def find(substr):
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


def delete(p):
    p._element.getparent().remove(p._element)


def delete_between(start_sub, end_sub):
    """Delete paragraphs from the one containing start_sub (inclusive) up to
    the one containing end_sub (exclusive)."""
    i, j = find(start_sub), find(end_sub)
    for p in list(paras[i:j]):
        delete(p)


# ---- Introduction: objectives list -> one compact paragraph -------------
i = find("To address the research questions, this paper documents")
set_text(paras[i], (
    "To address these questions, this paper: (i) designs and deploys a "
    "calibrated IoT sensor node for Amaranthus and Kangkong cultivation at "
    "a test site in Payagala, Kalutara; (ii) develops a modular, "
    "multi-crop web application with real-time visualization and AI-driven "
    "insights on a fully serverless Firebase/Netlify stack; (iii) develops "
    "and evaluates time-series forecasting and unsupervised sensor-fault "
    "detection models on the collected multi-deployment dataset, packaged "
    "for browser-based inference via ONNX; and (iv) reports a preliminary "
    "user feedback study."))
delete_between("To design and deploy a calibrated IoT sensor node",
               "This paper is structured as follows")

# ---- III-A: experimental setup bullets -> one paragraph -----------------
i = find("The study is designed as a field-based technology")
set_text(paras[i], (
    "The study is a field-based technology implementation and evaluation. "
    "A dedicated test plot in Payagala, Kalutara district, Sri Lanka "
    "(representative coastal agricultural conditions) hosts two leafy "
    "vegetable crops: Amaranthus (Amaranthus spp., 'Thampala'), chosen for "
    "its rapid growth cycle and economic importance, and Kangkong (Ipomoea "
    "aquatica, 'LIAO 9') to exercise multi-crop support. Phase 1 delivered "
    "the IoT deployment and a web application prototype; Phase 2 (this "
    "paper) comprises five field deployments (June 19 \u2013 October 11, "
    "2025) yielding a consolidated dataset of 23,166 readings used for ML "
    "development and evaluation."))
delete_between("Experimental Site: A dedicated test plot",
               "System Architecture and Technical Implementation")

# ---- III-B: condense cloud backend and web app paragraphs ---------------
i = find("The system employs a fully serverless backend architecture")
set_text(paras[i], (
    "The backend uses Google Firebase: the Realtime Database serves as the "
    "primary time-series store, replacing ThingSpeak and its "
    "8-field-per-channel constraint, with Firebase Authentication managing "
    "user access. This eliminates the need for a persistent application "
    "server and reduces infrastructure maintenance overhead."))
i = find("The frontend is a Single-Page Application (SPA)")
set_text(paras[i], (
    "The frontend is a React + TypeScript single-page application deployed "
    "on Netlify CDN. It fetches real-time data via the Firebase REST API, "
    "visualizes it with Recharts, and integrates the Google Gemini API for "
    "interim AI-driven farming recommendations with English, Sinhala, and "
    "Tamil support through a dynamic internationalization framework. The "
    "UI is shown in Fig. 4."))

# ---- III-C: validation protocol -> one paragraph -------------------------
i = find("To ensure the integrity of the data used for analysis")
set_text(paras[i], (
    "All sensors are sampled at a fixed 5-minute interval. Data integrity "
    "follows a multi-stage protocol: the HW-080 soil-moisture sensor is "
    "calibrated against oven-dried soil samples and NPK readings are "
    "validated against laboratory soil analysis reports; automated range "
    "checks filter physically implausible values; and all data is logged "
    "locally to CSV on the Raspberry Pi and transmitted to Google Firebase "
    "for cloud persistence."))
delete_between("Sampling Strategy: The sensor node samples all sensors",
               "ML Task Formulation and Model Development")

# ---- IV intro + IV-B: power bullets and migration -----------------------
i = find("This section presents preliminary analysis of system performance")
set_text(paras[i], (
    "This section presents system performance, field-data analysis, the ML "
    "evaluation, and user feedback."))
i = find("An initial power consumption analysis revealed")
set_text(paras[i], (
    "Power consumption measured ~2.7 W idle, ~4.0 W during normal "
    "5-minute polling, and ~5.5 W at peak processing."))
delete_between("\u2022 Idle State", "The migration from ThingSpeak")
i = find("The migration from ThingSpeak to Google Firebase")
set_text(paras[i], (
    "The migration from ThingSpeak to Firebase eliminated polling delays "
    "and the 8-field-per-channel constraint while integrating natively "
    "with the React frontend. Planned energy optimizations include "
    "adaptive sensor polling and a 20 W solar panel with a 12 Ah battery "
    "providing over 48 h of autonomous operation."))

# fix pre-existing typo in the IV-B heading
i = find("System Performance, Reliability, and and Architecture")
set_text(paras[i], "B. System Performance, Reliability, and Architecture")

# ---- IV-C: user feedback -> one paragraph --------------------------------
i = find("A thematic analysis of user feedback reveals")
set_text(paras[i], (
    "A thematic analysis of preliminary user feedback highlighted three "
    "requirements: clearer data presentation with explanatory tooltips and "
    "multilingual support; strong demand for predictive features (yield, "
    "disease, pest incidence, and soil-moisture trend reports); and an "
    "overwhelming preference for mobile use, confirming the mobile-first "
    "responsive design."))
delete_between("UI/UX and Accessibility: Users praised",
               "D. Dataset Consolidation and Sensor-Fault")

# ---- IV-G: tighten the interim-advisor paragraph -------------------------
i = find("The initial deployment phase integrated the Google Gemini API")
set_text(paras[i], (
    "The initial deployment integrated the Google Gemini API as an interim "
    "advisor generating contextual, multilingual advice from raw sensor "
    "readings \u2014 explicitly LLM-generated recommendations rather than "
    "validated statistical model predictions."))

# ---- IV-H: impact -> one paragraph ---------------------------------------
i = find("The data-driven approach represents a departure from traditional")
set_text(paras[i], (
    "The validated pipeline shifts management from calendar-based to "
    "data-driven practice: quantitative soil-moisture trends and "
    "microclimate forecasts enable proactive irrigation and stress "
    "interventions, while real-time NPK monitoring supports precision "
    "fertilization, reducing waste, cost, and environmental runoff."))
delete_between("Shift from Reactive to Proactive Interventions",
               "CONCLUSION AND FUTURE WORK")

# ---- stray lone period after conclusion ----------------------------------
for p in list(paras):
    if p.text.strip() == ".":
        delete(p)

# ---- generative AI disclosure before REFERENCES (required by CFP) --------
ref = paras[find("REFERENCES")]
h = ref.insert_paragraph_before()
h.style = d.styles["Heading 5"]
h.add_run("Generative AI Disclosure")
b = ref.insert_paragraph_before()
b.style = d.styles["Normal"]
b.add_run(
    "Generative AI tools (Anthropic Claude) were used to assist with "
    "data-analysis code development and manuscript preparation. All "
    "experimental results were produced by the described pipeline and "
    "verified by the authors, who take full responsibility for the "
    "content.")

d.save(str(DOC))
print("saved", DOC)
