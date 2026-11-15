# -*- coding: utf-8 -*-
"""Update Section G and the conclusion now that the ONNX models are
actually integrated into the dashboard (no longer future work)."""
import docx
from pathlib import Path

DOC = Path(r"d:\lectures\Research\Manuscript.docx")
d = docx.Document(str(DOC))
paras = d.paragraphs


def find(substr):
    for i, p in enumerate(paras):
        if substr in p.text:
            return i
    raise LookupError(substr)


def set_text(p, text, keep=0):
    runs = p.runs
    if len(runs) <= keep:
        runs[-1].text = text
        return
    runs[keep].text = text
    for r in runs[keep + 1:]:
        r._element.getparent().remove(r._element)


# Section G, paragraph 1: past tense for the interim LLM-only phase
i = find("The current deployment integrates the")
set_text(paras[i], (
    "The initial deployment phase integrated the Google Gemini API as an "
    "interim recommendation engine: the AI Farming Advisor widget received "
    "real-time sensor readings from Firebase and generated contextual "
    "farming advice in the user's selected language. This approach provided "
    "immediate practical value while the longitudinal dataset was being "
    "accumulated, but its outputs were LLM-generated recommendations based "
    "on raw sensor context, not validated statistical model predictions."),
    keep=0)

# Section G, paragraph 2: integration is implemented
i = find("With the models of Sections IV-E and IV-F now trained")
set_text(paras[i], (
    "The models of Sections IV-E and IV-F are now integrated into the "
    "dashboard's ML page via ONNX Runtime Web. On demand, the browser "
    "fetches the most recent 24 h of readings from Firestore, reconstructs "
    "the 15-minute feature grid (lags, rolling means, exogenous context, "
    "hour-of-day encodings and the seasonal anchor), executes the six ridge "
    "forecasters and the autoencoder fault detector on-device via "
    "WebAssembly, and persists the results to an mlPredictions collection. "
    "This upgrades the advisor pipeline from purely generative "
    "recommendations to grounded ones: quantitative forecasts and fault "
    "alerts are injected into the Gemini prompt as structured context, so "
    "the LLM explains validated model outputs rather than speculating from "
    "raw readings."), keep=0)

# Conclusion contribution (iv): integrated, not just exported
i = find("This paper presented the design, deployment, and evaluation")
p = paras[i]
t = p.runs[1].text if len(p.runs) > 1 else p.runs[0].text
t = t.replace(
    "a verified ONNX export (~20 kB in total) enabling in-browser inference "
    "on the serverless Firebase/React platform at zero marginal cloud cost.",
    "a verified ONNX export (~20 kB in total), integrated into the React "
    "dashboard via ONNX Runtime Web, enabling in-browser inference on the "
    "serverless Firebase platform at zero marginal cloud cost.")
(p.runs[1] if len(p.runs) > 1 else p.runs[0]).text = t

# Conclusion future work: drop dashboard integration, keep SUS study
i = find("Key limitations define the future work")
p = paras[i]
t = p.runs[1].text if len(p.runs) > 1 else p.runs[0].text
t = t.replace(
    "Finally, integration of the exported models into the production "
    "dashboard and a structured SUS usability study complete the next "
    "phase.",
    "Finally, a structured SUS usability study of the ML-augmented "
    "dashboard completes the next phase.")
(p.runs[1] if len(p.runs) > 1 else p.runs[0]).text = t

d.save(str(DOC))
print("saved", DOC)
