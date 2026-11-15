# -*- coding: utf-8 -*-
"""Update Manuscript.docx with the completed ML methodology and results.

Edits (in place, backup already made as 'Manuscript (pre-ML backup).docx'):
  - Abstract, keywords, RQ3, novelty, objectives, data-collection phases
  - 'Planned ML Integration' -> actual ML task formulation & models
  - 'Planned Evaluation Methodology' -> actual evaluation protocol
  - New results subsections D/E/F (dataset & faults, forecasting, fault
    detection) with Tables II-IV and Figs. 5-7 (column-width PNGs)
  - Re-letters the old D/E subsections to G/H, updates their text
  - Rewrites conclusion & future work
"""
import docx
from docx.shared import Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from pathlib import Path

DOC = Path(r"d:\lectures\Research\Manuscript.docx")
FIGS = Path(__file__).resolve().parent / "figures" / "col"
EM = "\u2014"

d = docx.Document(str(DOC))
paras = d.paragraphs


def find(prefix, start=0):
    for i in range(start, len(paras)):
        if paras[i].text.strip().startswith(prefix):
            return i
    raise LookupError(prefix)


def set_body(p, text, keep=1):
    """Keep the first `keep` runs (formatting prefix), put text in the next
    run, delete the rest."""
    runs = p.runs
    if len(runs) <= keep:
        runs[-1].text = text
        return
    runs[keep].text = text
    for r in runs[keep + 1:]:
        r._element.getparent().remove(r._element)


def delete_para(p):
    p._element.getparent().remove(p._element)


def insert_para_before(anchor, text="", style=None, bold_prefix=None):
    p = anchor.insert_paragraph_before()
    if style:
        p.style = d.styles[style]
    if bold_prefix:
        r = p.add_run(bold_prefix)
        r.bold = True
    if text:
        p.add_run(text)
    return p


def insert_picture_before(anchor, path, caption):
    p = anchor.insert_paragraph_before()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(str(path), width=Inches(3.45))
    c = anchor.insert_paragraph_before()
    c.style = d.styles["figure caption"]
    c.add_run(caption)


def insert_table_before(anchor, caption, header, rows):
    cp = anchor.insert_paragraph_before()
    cp.style = d.styles["table head"]
    cp.add_run(caption)
    tbl = d.add_table(rows=1 + len(rows), cols=len(header))
    tbl.style = d.styles["Grid Table 5 Dark Accent 6"]
    for j, h in enumerate(header):
        tbl.rows[0].cells[j].text = h
    for i, row in enumerate(rows, start=1):
        for j, v in enumerate(row):
            tbl.rows[i].cells[j].text = str(v)
    cp._p.addnext(tbl._tbl)
    return tbl


# ---------------------------------------------------------------- abstract
ABSTRACT = (
    "This paper presents the design, implementation, and evaluation of an "
    "integrated Smart Agriculture System tailored for the Sri Lankan "
    "agricultural context, with multi-crop support for Amaranthus and "
    "Kangkong. The system combines a context-specifically calibrated IoT "
    "sensor node with a fully serverless, cloud-native web platform built on "
    "Google Firebase. Across five field deployments in Payagala, Kalutara "
    "(June\u2013October 2025), the platform collected 23,166 multi-sensor "
    "readings at 5-minute resolution. This dataset is used to develop and "
    "evaluate two machine learning capabilities. First, short-horizon "
    "microclimate forecasting: ridge regression over engineered lag features "
    "attains a mean absolute error of 1.50 \u00b0C (1 h ahead) and 1.88 "
    "\u00b0C (6 h ahead) for air temperature, a 33\u201374% improvement over "
    "persistence, matching an LSTM while requiring under 1 kB per model. "
    "Second, unsupervised sensor-fault detection: trained only on two weeks "
    "of clean commissioning data, a calibrated per-channel z-score detector "
    "and an autoencoder recover 100% of the readings affected by a real, "
    "systematic ~150\u00d7 gas-sensor calibration fault (F1 = 0.977 and ROC "
    "AUC = 0.971 respectively) with under 2% false alarms on a later clean "
    "deployment. All models are exported to ONNX (~20 kB in total) and "
    "verified for client-side inference via ONNX Runtime Web, enabling "
    "in-browser ML without backend inference cost. Interim AI-driven "
    "recommendations are provided via the Google Gemini API. The findings "
    "demonstrate a validated, end-to-end, data-driven pipeline for "
    "intelligent agricultural decision support in Sri Lanka."
)
set_body(paras[find("Abstract")], ABSTRACT, keep=1)

KEYWORDS = (
    "Smart Agriculture, Internet of Things (IoT), Machine Learning (ML), "
    "Time-Series Forecasting, Sensor Fault Detection, Anomaly Detection, "
    "Google Firebase, ONNX Runtime Web, Data Visualization, Sri Lanka"
)
set_body(paras[find("Keywords")], KEYWORDS, keep=2)

# ------------------------------------------------------------ introduction
i = find("What are the key data-driven parameters")
set_body(paras[i], (
    "To what extent can the multi-deployment dataset collected by the "
    "platform support (a) short-horizon microclimate forecasting and (b) "
    "unsupervised detection of sensor faults, using models compact enough "
    "for in-browser inference?"), keep=0)

i = find("The novelty of this work")
paras[i].add_run(
    " Beyond the integrated platform, this work contributes an evaluated "
    "forecasting and sensor-fault detection pipeline trained on a real "
    "multi-deployment field dataset and deployed client-side via ONNX "
    "Runtime Web.")

i = find("To evaluate the initial usability")
p = insert_para_before(paras[i], style="Body Text",
                       bold_prefix="To develop and evaluate",
                       text=(" time-series forecasting and unsupervised "
                             "sensor-fault detection models on the collected "
                             "multi-deployment dataset, and to package them "
                             "for browser-based inference via ONNX."))

i = find("Data Collection Phases")
set_body(paras[i], (
    "Phase 1: IoT deployment and web application prototype for user "
    "feedback. Phase 2 (this paper): five field deployments "
    "(June 19 \u2013 October 11, 2025) yielding a consolidated dataset of "
    "23,166 readings used for ML model development and evaluation."), keep=2)

# ---------------------------------------------- methodology: ML sections
h_ml = find("Planned ML Integration")
set_body(paras[h_ml], "ML Task Formulation and Model Development", keep=0)
h_ev = find("Planned Evaluation Methodology")
# delete everything between the two headings
for p in list(paras[h_ml + 1:h_ev]):
    delete_para(p)

anchor = paras[find("Planned Evaluation Methodology")]
ML_PARAS = [
    ("Dataset consolidation and fault labeling: ",
     "The five deployment logs are consolidated into a master dataset of "
     "23,166 unique 5-minute readings (June 19 \u2013 October 11, 2025). "
     "Every reading carries per-channel physical-plausibility flags "
     "(range checks; int16 saturation at 32,767; operating bands for the "
     "uncalibrated MQ135-derived gas channels estimated from the "
     "well-calibrated deployments). These rule-based flags serve as "
     "reference labels for the fault-detection evaluation and as masks for "
     "forecasting; they are never used to train the detectors."),
    ("Forecasting formulation: ",
     "Readings are aggregated to a 15-minute grid. Targets are air "
     "temperature, relative humidity, and raw soil moisture at horizons of "
     "1, 6, and 24 h. All learned models predict the residual from a "
     "seasonal anchor, i.e., the target's value at the same time of day on "
     "the previous day, which removes the per-deployment level shifts "
     "introduced by sensor re-siting. Features comprise eleven target lags "
     "spanning 24 h, rolling means (1/6/24 h), current values and 1-h means "
     "of five exogenous channels, and sinusoidal hour-of-day encodings. "
     "Models compared: ridge regression, random forest, XGBoost, and an "
     "LSTM (64 hidden units) consuming the raw 24-h sequence; baselines are "
     "persistence and the 24-h seasonal-naive forecast."),
    ("Data splits: ",
     "Two chronological splits are evaluated: within-deployment (the final "
     "20% of every deployment held out, with a 48-h purge gap between train "
     "and test) and cross-deployment (training on deployments D1\u2013D3b "
     "and testing on the unseen final deployment D4), the latter acting as "
     "a stress test of transfer across sensor re-siting."),
    ("Sensor-fault detection: ",
     "Detectors are strictly unsupervised and trained only on fault-free "
     "commissioning data (deployments D3a+D3b, 7,428 rows). Inputs are ten "
     "continuous channels, log-transformed for gas, robust-scaled by "
     "clean-data median and interquartile range. Three detectors are "
     "compared: a per-channel-calibrated robust z-score, an Isolation "
     "Forest, and a 10\u201316\u20134\u201316\u201310 autoencoder. Detection "
     "thresholds are fixed at the 99.5th percentile of clean-data scores."),
    ("ONNX export and inference workflow: ",
     "The winning models are exported to ONNX and verified numerically "
     "against their native implementations: six ridge forecasters (under "
     "1 kB each) and the autoencoder fault detector (11 kB), accompanied by "
     "a JSON specification of feature engineering and scaling constants. "
     "The client-side workflow is: (1) latest readings are fetched from "
     "Firebase; (2) feature vectors are constructed and normalized in "
     "TypeScript; (3) ONNX Runtime Web executes inference in the browser "
     "via WebAssembly; (4) predictions and sensor context are passed as a "
     "structured prompt to the Gemini API, which generates the "
     "human-readable agronomic explanation. ML models predict; the LLM "
     "explains."),
]
for prefix, text in ML_PARAS:
    insert_para_before(anchor, style="Body Text", bold_prefix=prefix,
                       text=text)

# evaluation protocol
set_body(paras[find("Planned Evaluation Methodology")],
         "Evaluation Protocol", keep=0)
h_ev = find("Evaluation Protocol")
h_res = find("RESULTS AND DISCUSSION")
for p in list(paras[h_ev + 1:h_res]):
    delete_para(p)
anchor = paras[find("RESULTS AND DISCUSSION")]
insert_para_before(anchor, style="Body Text", text=(
    "Forecasting is evaluated with MAE, RMSE, R\u00b2, and skill relative "
    "to persistence (1 \u2212 MAE_model / MAE_persistence). Fault detection "
    "is evaluated against the plausibility reference labels using "
    "precision, recall, F1, ROC AUC, and the false-positive rate on a fully "
    "clean later deployment (D4). Descriptive statistics summarize the "
    "preliminary user feedback; structured usability testing with the "
    "System Usability Scale remains planned for the next phase."))

# --------------------------------------------------- results: new D/E/F
anchor = paras[find("D. Interim AI Recommendations")]

# D. dataset & fault characterization
insert_para_before(anchor, "D. Dataset Consolidation and Sensor-Fault "
                   "Characterization", style="Heading 2")
insert_para_before(anchor, style="Body Text", text=(
    "Table II summarizes the five deployments. The dominant data-quality "
    "event is a systematic calibration fault in the MQ135-derived gas "
    "channels during deployments D1\u2013D2: median CO\u2082-equivalent "
    "readings of 75,500\u2013131,900 ppm versus 490\u20131,250 ppm in the "
    "later, correctly scaled deployments \u2014 an offset of roughly "
    "150\u00d7 (Fig. 5). Notably, D1 begins in-band and jumps out of band "
    "after approximately two days, consistent with a firmware change "
    "during the deployment. Minor fault classes are isolated spikes and "
    "int16 saturation (32,767) in the analog channels (<0.05% of "
    "readings). Overall, 46.9% of rows carry at least one channel fault, "
    "underscoring that data validation is a first-class concern for "
    "low-cost field nodes."))
insert_table_before(
    anchor, "TABLE II. FIELD DEPLOYMENTS AND REFERENCE FAULT RATES",
    ["Deployment", "Period (2025)", "Readings", "Fault rate (%)"],
    [["D1", "Jun 19 \u2013 Jul 22", "8,440", "88.9"],
     ["D2", "Jul 23 \u2013 Aug 6", "4,011", "83.3"],
     ["D3a", "Aug 7 \u2013 Aug 18", "3,126", "0.3"],
     ["D3b", "Aug 22 \u2013 Sep 7", "4,322", "0.2"],
     ["D4", "Sep 18 \u2013 Oct 11", "3,267", "0.0"]])
insert_picture_before(anchor, FIGS / "fig_gas_col.png",
    "Fig. 5. CO\u2082-equivalent gas channel across the five deployments "
    "(log scale). Deployments D1\u2013D2 sit ~150\u00d7 above the "
    "plausible operating band (shaded) due to a firmware scaling fault.")

# E. forecasting
insert_para_before(anchor, "E. Microclimate Forecasting Performance",
                   style="Heading 2")
insert_para_before(anchor, style="Body Text", text=(
    "Table III reports MAE on the within-deployment split. Ridge "
    "regression over engineered lag features is the strongest overall "
    "model: 1.50 \u00b0C at 1 h and 1.88 \u00b0C at 6 h for air "
    "temperature (33% and 74% better than persistence, respectively), and "
    "3.66% / 4.93% relative humidity at the same horizons. The LSTM is "
    "competitive only at longer horizons (best at 24 h for humidity) and "
    "never decisively beats the linear model, indicating that once the "
    "diurnal cycle is captured by the seasonal anchor and lag features, "
    "the residual dynamics are close to linear. This favors the compact "
    "ridge models (<1 kB) for browser deployment. Fig. 6 illustrates the "
    "6-h-ahead prediction on held-out data."))
insert_para_before(anchor, style="Body Text", text=(
    "Two negative results are noteworthy. First, raw soil moisture is not "
    "forecastable beyond persistence (persistence MAE of 181 ADC units at "
    "1 h, roughly 0.7% of the sensor range, with every learned model "
    "worse): the series behaves as a controlled random walk driven by "
    "discrete irrigation events, motivating irrigation-event-aware models "
    "as future work. Second, under the cross-deployment split all learned "
    "models degrade and at 24 h none beats the seasonal-naive baseline, "
    "showing that low-cost sensor re-siting constitutes a genuine "
    "distribution shift and per-deployment recalibration is required."))
insert_table_before(
    anchor,
    "TABLE III. FORECASTING MAE, WITHIN-DEPLOYMENT SPLIT "
    "(BEST MODEL PER ROW IN BOLD IS RIDGE UNLESS NOTED)",
    ["Target", "Horizon", "Persist.", "Seas. naive", "Ridge", "RF", "XGB",
     "LSTM"],
    [["Air temp (\u00b0C)", "1 h", "2.25", "2.09", "1.50", "1.79", "1.66", "2.08"],
     ["Air temp (\u00b0C)", "6 h", "7.19", "2.00", "1.88", "1.95", "1.93", "1.85"],
     ["Air temp (\u00b0C)", "24 h", "1.82", "1.82", "1.61", "2.14", "1.81", "1.64"],
     ["Humidity (%)", "1 h", "5.10", "5.78", "3.66", "4.87", "4.33", "5.24"],
     ["Humidity (%)", "6 h", "18.77", "5.61", "4.93", "5.68", "5.29", "4.98"],
     ["Humidity (%)", "24 h", "5.19", "5.19", "5.04", "5.74", "5.43", "4.69"]])
insert_picture_before(anchor, FIGS / "fig_forecast_col.png",
    "Fig. 6. Observed vs. predicted air temperature, 6 h ahead, on "
    "held-out test days (within-deployment split).")

# F. fault detection
insert_para_before(anchor, "F. Unsupervised Sensor-Fault Detection",
                   style="Heading 2")
insert_para_before(anchor, style="Body Text", text=(
    "Table IV reports detection performance. Trained on two weeks of "
    "clean commissioning data and with thresholds set without any label "
    "access, both the calibrated per-channel z-score detector and the "
    "autoencoder recover 100% of the calibration-fault readings; the "
    "z-score attains the best F1 (0.977) and the autoencoder the best "
    "ranking quality (ROC AUC 0.971), while false alarms on the fully "
    "clean deployment D4 remain at 0.3% and 1.7% respectively (Fig. 7). "
    "A naive maximum-|z| detector fails almost completely (recall 0.6%): "
    "channels with strong diurnal structure such as light level have very "
    "small night-time interquartile ranges, so their legitimate daytime "
    "z-scores (~400) swamp the gas-fault signal (~15). Per-channel "
    "threshold calibration resolves this and is a practical lesson for "
    "low-cost deployments. The autoencoder additionally surfaces "
    "off-distribution behavior in early D1 that the rule-based labels "
    "miss, suggesting sensitivity to incipient faults."))
insert_table_before(
    anchor,
    "TABLE IV. FAULT DETECTION ON THE CALIBRATION-FAULT ERA (D1+D2) AND "
    "FALSE-POSITIVE RATE ON THE CLEAN DEPLOYMENT (D4)",
    ["Detector", "F1", "Recall", "FPR on D4 (%)", "ROC AUC (all)"],
    [["Calibrated z-score", "0.977", "1.00", "0.3", "0.908"],
     ["Isolation Forest", "0.660", "0.52", "0.6", "0.881"],
     ["Autoencoder", "0.964", "1.00", "1.7", "0.971"]])
insert_picture_before(anchor, FIGS / "fig_anomaly_col.png",
    "Fig. 7. Autoencoder reconstruction error over the full study period "
    "(log scale) vs. reference fault labels. The fault era separates from "
    "clean data by an order of magnitude.")

# ------------------------------------------- re-letter old D/E sections
p = paras[find("D. Interim AI Recommendations")]
p.runs[0].text = "G"
p.runs[2].text = "From Interim AI Recommendations to Validated ML"

i = find("The transition to validated ML predictions")
set_body(paras[i], (
    "With the models of Sections IV-E and IV-F now trained, exported, and "
    "numerically verified in ONNX form, the advisor pipeline is upgraded "
    "from purely generative recommendations to grounded ones: quantitative "
    "forecasts and fault alerts are injected into the Gemini prompt as "
    "structured context, so that the LLM explains validated model outputs "
    "rather than speculating from raw readings."), keep=0)

p = paras[find("E. Potential Impact on Crop Management")]
p.runs[0].text = "H"

# ------------------------------------------------------------- conclusion
i = find("This paper presented the design and initial deployment")
set_body(paras[i], (
    "This paper presented the design, deployment, and evaluation of an "
    "integrated smart agriculture platform for the Sri Lankan context, "
    "together with the first machine-learning results trained on its own "
    "field data. The contributions are fourfold: (i) a consolidated "
    "four-month, five-deployment dataset of 23,166 multi-sensor readings "
    "with physical-plausibility fault labels; (ii) microclimate "
    "forecasting in which a sub-kilobyte ridge model attains an MAE of "
    "1.50 \u00b0C (1 h) and 1.88 \u00b0C (6 h) for air temperature, "
    "matching an LSTM; (iii) unsupervised sensor-fault detection that "
    "recovers 100% of a real, systematic ~150\u00d7 gas-calibration fault "
    "with under 2% false alarms on a clean deployment; and (iv) a "
    "verified ONNX export (~20 kB in total) enabling in-browser inference "
    "on the serverless Firebase/React platform at zero marginal cloud "
    "cost."), keep=1)

i = find("Key limitations include")
set_body(paras[i], (
    "Key limitations define the future work. Raw soil moisture proved "
    "unforecastable beyond persistence, motivating irrigation-event-aware "
    "modeling. Learned models degrade under cross-deployment transfer, "
    "indicating that per-deployment recalibration \u2014 cheap for the "
    "sub-kilobyte models used here \u2014 should be automated. The "
    "secondary crop (Kangkong) and the originally envisioned yield and "
    "disease models await sufficient labeled data. Finally, integration "
    "of the exported models into the production dashboard and a "
    "structured SUS usability study complete the next phase."), keep=1)

d.save(str(DOC))
print("saved", DOC)
print("paragraphs now:", len(docx.Document(str(DOC)).paragraphs),
      "| tables:", len(docx.Document(str(DOC)).tables),
      "| images:", len(docx.Document(str(DOC)).inline_shapes))
