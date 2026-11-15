# SAS ML Pipeline — Methodology & Results Summary

Generated 2026-08-03. Everything below is reproducible by running, in order:

```
python build_master_dataset.py   # merge + fault labels + forecasting grid
python eda_figures.py            # figures 1-3, tables 1-2
python forecasting.py            # baselines, ridge, RF, XGBoost (+ figure 4)
python lstm_forecasting.py       # LSTM comparison (appends to results table)
python anomaly_detection.py      # fault detection experiment (+ figure 5)
python export_onnx.py            # deployment models for the Netlify dashboard
```

## 1. Data

Five field deployments of the Raspberry Pi sensing node, Amaranthus crop,
5-minute sampling, 21 channels. 23,166 unique readings, Jun 19 – Oct 11 2025.

| Deployment | Period | Rows | Fault rate |
|---|---|---|---|
| D1 | Jun 19 – Jul 22 | 8,440 | 88.9% |
| D2 | Jul 23 – Aug 6 | 4,011 | 83.3% |
| D3a | Aug 7 – Aug 18 | 3,126 | 0.3% |
| D3b | Aug 22 – Sep 7 | 4,322 | 0.2% |
| D4 | Sep 18 – Oct 11 | 3,267 | 0.0% |

Fault reference labels are rule-based physical-plausibility checks
(`build_master_dataset.py`). The dominant fault is a **systematic ~150x
scaling error in the MQ135-derived gas channels during D1–D2** (median CO2
estimate 75k–132k ppm vs 490–1,250 ppm in later deployments); minor classes
are point spikes and int16 saturation (32767).

## 2. Forecasting (paper section: microclimate prediction)

- 15-min grid; targets air temperature, relative humidity, soil moisture;
  horizons 1 h / 6 h / 24 h.
- ML models predict the **residual from the seasonal anchor** (same time of
  day, previous day) — removes per-deployment level shift.
- Splits: **within** (last 20% of every deployment, 48 h purge gap) and
  **cross** (train D1–D3b, test D4).
- Full table: `tables/forecast_results.csv`.

MAE, within-deployment split (best per row in **bold**):

| Target | Horizon | Persist. | Seas.naive | Ridge | RF | XGB | LSTM |
|---|---|---|---|---|---|---|---|
| Air temp (°C) | 1 h | 2.25 | 2.09 | **1.50** | 1.79 | 1.66 | 2.08 |
| Air temp (°C) | 6 h | 7.19 | 2.00 | 1.88 | 1.95 | 1.93 | **1.85** |
| Air temp (°C) | 24 h | 1.82 | 1.82 | **1.61** | 2.14 | 1.81 | 1.64 |
| Humidity (%) | 1 h | 5.10 | 5.78 | **3.66** | 4.87 | 4.33 | 5.24 |
| Humidity (%) | 6 h | 18.77 | 5.61 | **4.93** | 5.68 | 5.29 | 4.98 |
| Humidity (%) | 24 h | 5.19 | 5.19 | 5.04 | 5.74 | 5.43 | **4.69** |

Key findings:
1. Ridge regression over engineered lag features is the strongest overall and
   ties the LSTM at long horizons — the dynamics are near-linear once the
   diurnal anchor is removed. The deployed model is < 1 KB.
2. **Soil moisture is not forecastable beyond persistence** (MAE 181 ADC units
   at 1 h, ~0.7% of range): it behaves as a controlled random walk driven by
   discrete irrigation events. Motivates event-aware irrigation modeling as
   future work.
3. Cross-deployment transfer degrades all learned models (see `split=cross`
   rows) — per-deployment recalibration is required for low-cost nodes.
   (Note: LSTM sample counts differ slightly from the tabular models because
   sequence validity requires a contiguous 24 h window.)

## 3. Sensor-fault detection (paper section: data quality / anomaly detection)

Unsupervised detectors trained **only on clean commissioning data**
(fault-free D3a+D3b, 7,428 rows); reference labels never shown to detectors.
Thresholds set at the 99.5th percentile of clean-data scores.
Full table: `tables/anomaly_results.csv`.

| Detector | Fault-era (D1+D2) F1 | Recall | FPR on clean D4 | ROC AUC (all) |
|---|---|---|---|---|
| Calibrated per-channel z-score | **0.977** | 1.00 | 0.3% | 0.908 |
| Isolation Forest | 0.660 | 0.52 | 0.6% | 0.881 |
| Autoencoder (10-16-4-16-10) | 0.964 | 1.00 | 1.7% | **0.971** |

Key findings:
1. Both the calibrated statistical detector and the autoencoder recover 100%
   of the calibration-fault readings with <2% false alarms on a clean
   later deployment.
2. A naive max-|z| detector fails completely (recall 0.6%): diurnal channels
   (light) have tiny night-time IQRs, so their legitimate daytime z-scores
   (~400) swamp the gas-fault signal (~15). Per-channel threshold calibration
   fixes this — a practical lesson for low-cost deployments.
3. The autoencoder ranks best (AUC 0.971) and also surfaces off-distribution
   behaviour in early D1 that the rule labels miss (visible in Fig. 5).

## 4. Deployment artifacts (paper section: system integration)

`onnx_models/` contains browser-ready ONNX models, all verified bit-close
against the native implementations:
- 6 ridge forecasters (temp/humidity x 3 horizons), **< 1 KB each**
- autoencoder fault detector, **11 KB**
- `model_spec.json` — feature engineering + scaling constants for the
  frontend (onnxruntime-web)

Total in-browser ML payload ≈ 20 KB — no cloud inference, no Blaze cost.

## 5. Figures

| File | Content |
|---|---|
| `figures/fig1_data_overview.png` | Temp / humidity / soil moisture across all 5 deployments |
| `figures/fig2_gas_calibration_fault.png` | CO2 channel (log) — systematic calibration fault vs plausible band |
| `figures/fig3_diurnal_cycles.png` | Median + IQR diurnal cycles |
| `figures/fig4_forecast_example.png` | Observed vs ridge vs seasonal-naive, air temp 6 h ahead |
| `figures/fig5_anomaly_scores.png` | Autoencoder reconstruction error timeline vs reference labels |

Tables 1-2 (deployments, channel statistics): `tables/`.
