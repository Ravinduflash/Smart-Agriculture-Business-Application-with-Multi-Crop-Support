"""Sensor-fault / anomaly detection experiment for the SAS paper.

Setup:
  * Detectors are unsupervised, trained only on "commissioning" data: the
    rule-clean rows of deployments D3a + D3b (Aug 7 - Sep 7; 7,428 of 7,448 rows).
    These rows still contain the stuck light channel, and their gas values were
    divided by 350 in an earlier cleaning step (see RESULTS.md, Corrections).
  * Reference labels are the physical-plausibility flags from
    build_master_dataset.py. They are never detector inputs or targets, but they
    select the training rows (the 20 flagged D3 rows are dropped).
  * Test sets:
      - D1 + D2 (Jun 19 - Aug 6): unrescaled gas readings, far above the band
        estimated from the rescaled D3a-D4 data -> measures fault recall
      - D4 (Sep 18 - Oct 11): rule-clean after gas rescaling -> false-alarm rate

Models: robust z-score baseline, Isolation Forest, MLP autoencoder.
Output: tables/anomaly_results.csv, figures/fig5_anomaly_scores.png
"""
import numpy as np
import pandas as pd
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from sklearn.ensemble import IsolationForest
from sklearn.metrics import precision_recall_fscore_support, roc_auc_score
import torch
import torch.nn as nn

HERE = Path(__file__).resolve().parent
FIG = HERE / "figures"; TAB = HERE / "tables"; DATA = HERE / "data"
SEED = 42
np.random.seed(SEED); torch.manual_seed(SEED)

CHANNELS = ["air_temp_c", "humidity_percent", "water_soil_temp_c",
            "air_pressure_hpa", "soil_moisture_raw", "light_level_raw",
            "rain_level_raw", "co2_ppm", "nh3_ppm", "voc_ppm"]
GAS = ["co2_ppm", "nh3_ppm", "voc_ppm"]


def load():
    df = pd.read_csv(DATA / "master_dataset.csv", low_memory=False,
                     parse_dates=["timestamp"])
    # feature matrix: log1p on gas (huge dynamic range), keep NaN for now
    F = df[CHANNELS].copy()
    for c in GAS:
        F[c] = np.log1p(F[c].clip(lower=0))
    return df, F


def standardize(F, train_mask):
    med = F[train_mask].median()
    iqr = (F[train_mask].quantile(0.75) - F[train_mask].quantile(0.25)) + 1e-6
    Z = (F - med) / iqr
    return Z.fillna(0.0), med, iqr   # missing -> 0 = "at the clean median"


class AE(nn.Module):
    def __init__(self, d):
        super().__init__()
        self.enc = nn.Sequential(nn.Linear(d, 16), nn.ReLU(), nn.Linear(16, 4))
        self.dec = nn.Sequential(nn.Linear(4, 16), nn.ReLU(), nn.Linear(16, d))

    def forward(self, x):
        return self.dec(self.enc(x))


def fit_ae(Ztr):
    x = torch.tensor(Ztr.values, dtype=torch.float32)
    model = AE(x.shape[1])
    opt = torch.optim.Adam(model.parameters(), lr=1e-3)
    lossf = nn.MSELoss()
    for epoch in range(200):
        perm = torch.randperm(len(x))
        for i in range(0, len(x), 512):
            b = perm[i:i + 512]
            opt.zero_grad()
            loss = lossf(model(x[b]), x[b])
            loss.backward(); opt.step()
    model.eval()
    return model


def ae_scores(model, Z):
    with torch.no_grad():
        x = torch.tensor(Z.values, dtype=torch.float32)
        rec = model(x)
        return ((rec - x) ** 2).mean(dim=1).numpy()


def main():
    df, F = load()
    is_clean_train = df.source_dataset.isin(["ds3_part1", "ds3_part2"]) & ~df.any_fault
    Z, med, iqr = standardize(F, is_clean_train)

    print(f"Train (clean D3a+D3b): {int(is_clean_train.sum())} rows")

    # ---- detectors ----------------------------------------------------
    scores = {}
    # 1) robust z-score baseline with per-channel calibration: each channel's
    # |z| is normalized by that channel's 99.5th percentile on clean training
    # data (a raw max-|z| fails: diurnal channels like light have tiny
    # night-time IQRs and legitimately reach |z| ~ 400 in daytime).
    ch_thr = Z[is_clean_train].abs().quantile(0.995) + 1e-6
    scores["zscore_calibrated"] = (Z.abs() / ch_thr).max(axis=1).values

    # 2) Isolation Forest
    iso = IsolationForest(n_estimators=300, random_state=SEED, n_jobs=-1)
    iso.fit(Z[is_clean_train])
    scores["isolation_forest"] = -iso.score_samples(Z)

    # 3) Autoencoder reconstruction error
    ae = fit_ae(Z[is_clean_train])
    scores["autoencoder"] = ae_scores(ae, Z)

    # thresholds: 99.5th percentile of scores on the clean training data
    thresholds = {m: np.quantile(s[is_clean_train.values], 0.995)
                  for m, s in scores.items()}

    # ---- evaluation ----------------------------------------------------
    eval_sets = {
        "D1+D2 (calibration-fault era)": df.source_dataset.isin(["ds1", "ds2_failed"]),
        "D4 (clean deployment)": df.source_dataset.eq("ds4"),
        "all test rows": ~df.source_dataset.isin(["ds3_part1", "ds3_part2"]),
    }
    y = df.any_fault.values
    rows = []
    for sname, smask in eval_sets.items():
        sm = smask.values
        for mname, s in scores.items():
            pred = s > thresholds[mname]
            p, r, f1, _ = precision_recall_fscore_support(
                y[sm], pred[sm], average="binary", zero_division=0)
            auc = (roc_auc_score(y[sm], s[sm])
                   if 0 < y[sm].mean() < 1 else np.nan)
            fpr = float(pred[sm & ~y].mean()) if (~y[sm]).any() else np.nan
            rows.append({"eval_set": sname, "model": mname,
                         "n": int(sm.sum()), "fault_rate": round(float(y[sm].mean()), 3),
                         "precision": p, "recall": r, "F1": f1,
                         "ROC_AUC": auc, "FPR": fpr})
    res = pd.DataFrame(rows)
    res.to_csv(TAB / "anomaly_results.csv", index=False)
    print(res.round(3).to_string(index=False))

    # ---- figure: anomaly score timeline (autoencoder) -------------------
    fig, ax = plt.subplots(figsize=(7.0, 2.6))
    s = scores["autoencoder"]
    ok = ~df.any_fault
    ax.plot(df.timestamp[ok], s[ok], ".", ms=1, color="#0072B2",
            label="Normal (reference)", rasterized=True)
    ax.plot(df.timestamp[~ok], s[~ok], ".", ms=1, color="#D55E00",
            label="Faulted (reference)", rasterized=True)
    ax.axhline(thresholds["autoencoder"], color="#333333", lw=0.9,
               ls="--", label="Detection threshold")
    ax.set_yscale("log")
    ax.set_ylabel("AE reconstruction error (log)")
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))
    ax.legend(fontsize=7, frameon=False, ncol=3, markerscale=6)
    fig.savefig(FIG / "fig5_anomaly_scores.png", dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"\nFigure -> {FIG / 'fig5_anomaly_scores.png'}")


if __name__ == "__main__":
    main()
