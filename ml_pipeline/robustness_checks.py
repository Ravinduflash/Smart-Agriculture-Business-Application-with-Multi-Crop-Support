"""Robustness checks cited in the revised camera-ready paper (Nov 2026).

1) Light ablation. The light channel was stuck from the 22 June 2025 re-wiring onward,
   yet it is one of the exogenous forecasting inputs. Ridge is refit (same settings,
   same splits) with and without the light features and both are scored on the same
   common test timestamps as common_subset_eval.py (tabular-valid AND LSTM-window-valid).
   Output: tables/robustness_light_ablation.csv

2) Threshold sensitivity. anomaly_detection.py calibrates the robust z-score per channel
   at the 99.5th percentile of clean training |z| and sets both detectors' alarm
   thresholds at the 99.5th percentile of the clean training scores. This repeats the
   evaluation at alarm percentiles from the 99th to the 99.9th, for the z-score both with
   the channel calibration kept at the 99.5th and with it moved to the alarm percentile,
   reusing that script's data loading, standardization and autoencoder code (same seed).
   Recall is measured on the D1+D2 fault rows, the false-positive rate on rule-clean D4.
   Output: tables/robustness_threshold_sensitivity.csv

3) Autoencoder seed sweep. The reported autoencoder uses seed 42. This refits it with seeds 0-29 (same data, code,
   network and 99.5th-percentile threshold) and records recall, D4 false alarms, the pre-event (before the 22 June
   12:34 re-wiring) flag rate and ROC AUC. Recall and AUC are stable; the D4 false-alarm rate is not (seed 42: 1.7%;
   other seeds: median 6.3%, range 0.3-22.5%).
   Output: tables/robustness_ae_seeds.csv
"""
import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error

from forecasting import load_grid, build_supervised, make_split, HORIZONS, TAB, SEED
from lstm_forecasting import build_sequences

QUANTILES = [0.99, 0.995, 0.998, 0.999]


def light_ablation():
    np.random.seed(SEED)
    g = load_grid()
    rows = []
    for split in ["within", "cross"]:
        for target in ["air_temp_c", "humidity_percent"]:
            for hname, h in HORIZONS.items():
                X, y, y_naive = build_supervised(g, target, h)
                tr, te = make_split(X.index, split)
                _, _, _, times = build_sequences(g, target, h)
                _, ste = make_split(times, split)
                common = X.index[te].intersection(times[ste])
                res = {}
                for name, cols in [("with_light", list(X.columns)),
                                   ("without_light", [c for c in X.columns if "light" not in c])]:
                    m = Ridge(alpha=1.0).fit(X.loc[tr, cols], y[tr].values - y_naive[tr].values)
                    pred = pd.Series(y_naive[te].values + m.predict(X.loc[te, cols]), index=X.index[te])
                    res[name] = mean_absolute_error(y.loc[common], pred.loc[common])
                rows.append({"split": split, "target": target, "horizon": hname, "n_test": len(common),
                             "ridge_mae_with_light": res["with_light"],
                             "ridge_mae_without_light": res["without_light"],
                             "difference": res["without_light"] - res["with_light"]})
                print(f"{split:6s} {target:17s} {hname:3s} with={res['with_light']:.4f} "
                      f"without={res['without_light']:.4f} diff={res['without_light'] - res['with_light']:+.4f}")
    out = pd.DataFrame(rows)
    out.to_csv(TAB / "robustness_light_ablation.csv", index=False)
    print("max |difference|:", round(float(out["difference"].abs().max()), 4))
    print("Saved", TAB / "robustness_light_ablation.csv")


def threshold_sensitivity():
    import torch
    import anomaly_detection as ad

    df, F = ad.load()
    is_clean_train = df.source_dataset.isin(["ds3_part1", "ds3_part2"]) & ~df.any_fault
    Z, _, _ = ad.standardize(F, is_clean_train)
    train = is_clean_train.values
    y = df.any_fault.values
    faults_d12 = df.source_dataset.isin(["ds1", "ds2_failed"]).values & y
    clean_d4 = df.source_dataset.eq("ds4").values & ~y

    # same seed and the same order of random draws as anomaly_detection.main()
    np.random.seed(ad.SEED); torch.manual_seed(ad.SEED)
    s_ae = ad.ae_scores(ad.fit_ae(Z[is_clean_train]), Z)
    Ztr_abs = Z[is_clean_train].abs()

    def score_row(model, s, alarm_q, calib_q=np.nan):
        thr = np.quantile(s[train], alarm_q)
        pred = s > thr
        row = {"model": model, "calibration_percentile": calib_q * 100,
               "alarm_percentile": alarm_q * 100, "alarm_threshold": float(thr),
               "recall_D1D2_faults": float(pred[faults_d12].mean()),
               "FPR_D4": float(pred[clean_d4].mean())}
        print(f"{model:18s} calib={row['calibration_percentile']:5.1f} alarm={alarm_q * 100:5.1f} "
              f"thr={thr:8.3f} recall(D1+D2)={row['recall_D1D2_faults']:.4f} FPR(D4)={row['FPR_D4']:.4f}")
        return row

    rows = []
    # z-score: (a) channel calibration fixed at the 99.5th, only the alarm percentile varied;
    #          (b) calibration and alarm at the same percentile
    pairs = [(0.995, q) for q in QUANTILES] + [(q, q) for q in QUANTILES if q != 0.995]
    for calib_q, alarm_q in pairs:
        s_z = (Z.abs() / (Ztr_abs.quantile(calib_q) + 1e-6)).max(axis=1).values
        rows.append(score_row("zscore_calibrated", s_z, alarm_q, calib_q))
    for q in QUANTILES:
        rows.append(score_row("autoencoder", s_ae, q))
    out = pd.DataFrame(rows)
    out.to_csv(TAB / "robustness_threshold_sensitivity.csv", index=False)
    print("Saved", TAB / "robustness_threshold_sensitivity.csv")


def autoencoder_seed_sweep(seeds=range(30)):
    """Refit the autoencoder with other torch/numpy seeds (same data, code and 99.5th-percentile threshold)."""
    import torch
    from sklearn.metrics import roc_auc_score
    import anomaly_detection as ad

    df, F = ad.load()
    is_clean_train = df.source_dataset.isin(["ds3_part1", "ds3_part2"]) & ~df.any_fault
    Z, _, _ = ad.standardize(F, is_clean_train)
    train = is_clean_train.values
    y = df.any_fault.values
    d12 = df.source_dataset.isin(["ds1", "ds2_failed"]).values
    d4 = df.source_dataset.eq("ds4").values
    pre = (df.timestamp < pd.Timestamp("2025-06-22 12:34")).values & ~y   # P78's pre-event clean readings
    rows = []
    for seed in [ad.SEED] + [s for s in seeds if s != ad.SEED]:
        np.random.seed(seed); torch.manual_seed(seed)
        s = ad.ae_scores(ad.fit_ae(Z[is_clean_train]), Z)
        row = {"seed": seed}
        for q in (0.995, 0.999):
            pred = s > np.quantile(s[train], q)
            tag = f"{q * 100:g}"
            row[f"recall_D1D2_{tag}"] = float(pred[d12 & y].mean())
            row[f"FPR_D4_{tag}"] = float(pred[d4 & ~y].mean())
        row["pre_event_flagged_99.5"] = float((s > np.quantile(s[train], 0.995))[pre].mean())
        sm = d12 | d4
        row["ROC_AUC_D1D2D4"] = float(roc_auc_score(y[sm], s[sm]))
        rows.append(row)
        print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in row.items()})
    out = pd.DataFrame(rows)
    out.to_csv(TAB / "robustness_ae_seeds.csv", index=False)
    other = out[out.seed != ad.SEED]
    print("other seeds: FPR_D4_99.5 median %.4f (min %.4f, max %.4f); under 2%%: %d of %d"
          % (other["FPR_D4_99.5"].median(), other["FPR_D4_99.5"].min(), other["FPR_D4_99.5"].max(),
             int((other["FPR_D4_99.5"] < 0.02).sum()), len(other)))
    print("Saved", TAB / "robustness_ae_seeds.csv")


def main():
    light_ablation()
    threshold_sensitivity()
    autoencoder_seed_sweep()


if __name__ == "__main__":
    main()
