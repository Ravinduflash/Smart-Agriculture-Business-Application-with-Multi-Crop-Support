# SAS ML Pipeline — Methodology & Results Summary

Generated 2026-08-03. Everything below is reproducible by running, in order:

```
python build_master_dataset.py   # merge + fault labels + forecasting grid
python eda_figures.py            # figures 1-3, tables 1-2
python forecasting.py            # baselines, ridge, RF, XGBoost (+ figure 4)
python lstm_forecasting.py       # LSTM comparison (appends to results table)
python anomaly_detection.py      # fault detection experiment (+ figure 5)
python export_onnx.py            # deployment models for the Netlify dashboard
python common_subset_eval.py     # like-for-like comparison = paper Table III
python significance_extra.py     # extra bootstrap CIs cited in the revised paper
python robustness_checks.py      # light-feature ablation + detector threshold sensitivity
```

## Corrections (November 2026, revised camera-ready of Paper 176)

These supersede statements further down where they conflict.

- **Gas-channel rescaling (data).** `../clean_amaranthus_datasets.py` divides every
  CO2/NH3/VOC value above 10,000 by 350 in the D3a, D3b and D4 source logs only; D1 and
  D2 enter the master dataset raw. Raw CO2 medians: D1 75,517, D2 131,897, D3a 172,079,
  D3b 208,493, D4 439,093 ppm (pre-event D1 about 431 ppm), so the gas channel never
  recovered after the 22 June 2025 re-wiring. The gas operating bands behind the rule
  flags are estimated from the rescaled D3a-D4 values, so the near-zero D3a-D4 fault
  rates, the detectors' "clean" training data (D3) and the D4 false-alarm data all rest on
  this rescaling. Forecasting uses no gas channel and is unaffected. Counting the stuck
  light channel and raw D3a-D4 gas, about 82% of rows carry a faulty value (46.9% carry
  a rule flag).
- **LSTM early-stopping bug (fixed).** `lstm_forecasting.py` stored `model.state_dict()`
  without copying, so the "best" state was overwritten and every LSTM was scored with
  its last-epoch weights. Fixed by cloning the tensors. `tables/forecast_results_common.csv`
  (paper Table III) and the LSTM rows of `tables/forecast_results.csv` were regenerated
  with the fixed code. Within deployments at 1 h the LSTM improves from 2.06 to 1.82 C
  and from 5.20 to 4.81 %RH; ridge is still more accurate, but significantly so only for
  humidity (day-block 95% CI for temperature -0.64 to +0.02 C).
- **Extra significance tests.** `significance_extra.py` (new) writes
  `tables/forecast_significance_extra.csv`: day-block bootstrap CIs for ridge vs the best
  naive baseline, XGBoost vs ridge and XGBoost vs the best naive baseline, on the same
  common test timestamps. At 1 h within deployments, ridge's gain over the naive baseline
  is significant for humidity but not for temperature; XGBoost's edge over ridge is not
  significant; XGBoost's gain over the naive baseline is significant for both targets.
- **Fig. 8 time axis.** `make_camera_ready_figs.py` plotted each 6-h forecast at its issue
  time; it now plots at the target time (issue + 6 h). `figures/cr/fig_forecast.png`
  was regenerated.
- **Detector training data.** 7,428 of the 7,448 D3 rows (the rule flags remove 20),
  about 26 days of data; missing inputs are set to the training median.
- **Robustness checks.** `robustness_checks.py` (new) writes two tables.
  `tables/robustness_light_ablation.csv`: refitting ridge without the stuck light
  channel's features changes temperature and humidity MAE by at most 0.6% (Table III's
  common timestamps, both splits, all horizons).
  `tables/robustness_threshold_sensitivity.csv`: the autoencoder keeps 100% recall on the
  D1+D2 faults at alarm percentiles from the 99th to the 99.9th (D4 false alarms 9.7% at
  the 99th, 1.7% at the 99.5th, 0.2% at the 99.9th). The calibrated z-score keeps 99.96%
  recall up to the 99.8th; at the 99.9th, with the channels still calibrated at the
  99.5th, rare light-channel spikes in the D3 training rows set the alarm threshold
  (10.9) and recall falls to 0.2%. Calibrating the channels at the same percentile as the
  alarm keeps recall at 99.96%.
  `tables/robustness_ae_seeds.csv`: the reported autoencoder is one training seed (42). With
  seeds 0-29 its D1+D2 recall stays at or above 99.46% and its ROC AUC is 0.907-1.000 (median
  0.995), but its D4 false-alarm rate varies widely: median 6.3%, range 0.3-22.5%, under 2%
  for only 10 of 30 seeds (seed 42: 1.7%, 10th lowest of 31). The z-score is deterministic
  (0.28%). The paper now says so next to the 1.7%.
- **22 June 2025 timeline.** Logging restarted at 11:44 after the loose-wire crash with the
  channels still correctly wired (readings to 11:51); the faulty re-wiring happened during the
  11:51-12:34 stop, and both faults start at 12:34. `make_camera_ready_figs.py` now marks the
  event at 12:34 (Fig. 6); the pre-event shares in IV-D are unchanged (85% / 53%).
- **Unflagged spikes.** The range checks (0-32,766 for the analog channels) flag only int16
  saturation (11 rows) and three negative light readings; 65 in-range bit-pattern spikes
  (4,095/8,191/16,383/24,575 counts, 0.28% of rows) are not flagged, and 31 of them are in the
  rule-clean D3 training rows.
- **Browser models.** `export_onnx.py` refits ridge on all deployments and the
  autoencoder on rule-clean D3a-D4 rows; these copies were not re-evaluated, so the
  paper's metrics describe the evaluated models. Model files total about 14 kB
  (21.6 kB with `model_spec.json`).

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
