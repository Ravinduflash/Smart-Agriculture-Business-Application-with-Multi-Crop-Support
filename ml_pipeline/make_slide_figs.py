"""Slide-size figures for the SLAAI-ICAI 2026 talk (16:9 deck, 1920 px wide).

Each figure is drawn at its on-slide size (figsize in inches x 100 = px) and
saved at 2x, with labels of 18 pt or more (>= 25 px on the slide).
Same data and pipeline as make_camera_ready_figs.py; also prints a check that
the autoencoder reproduces Table IV.
"""
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from pathlib import Path
from sklearn.linear_model import Ridge
from sklearn.metrics import precision_recall_fscore_support, roc_auc_score

HERE = Path(__file__).resolve().parent
OUT = HERE / "figures" / "slides"; OUT.mkdir(exist_ok=True, parents=True)
TAB = HERE / "tables"

plt.rcParams.update({
    "font.family": "Calibri", "font.size": 18, "axes.labelsize": 18,
    "xtick.labelsize": 17, "ytick.labelsize": 17, "legend.fontsize": 17,
    "figure.dpi": 100, "savefig.dpi": 200, "savefig.bbox": "tight",
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": "#E3E8E5", "grid.linewidth": 0.8,
    "axes.axisbelow": True, "axes.edgecolor": "#5B6662",
    "text.color": "#1D2B26", "axes.labelcolor": "#1D2B26",
    "xtick.color": "#3C4A45", "ytick.color": "#3C4A45",
})
GREEN, BLUE, AMBER, GREY = "#2E7D4F", "#8FB0D6", "#B5650D", "#8A949C"
DEP = {"ds1": ("D1", "#2E7D4F"), "ds2_failed": ("D2", "#B5650D"),
       "ds3_part1": ("D3a", "#3D6FA8"), "ds3_part2": ("D3b", "#7A5BA6"),
       "ds4": ("D4", "#8A949C")}
EVENT = pd.Timestamp("2025-06-22 11:44")

df = pd.read_csv(HERE / "data" / "master_dataset.csv", low_memory=False,
                 parse_dates=["timestamp"]).sort_values("timestamp")

# ---- 1. forecasting skill vs the best naive forecast ---------------------
res = pd.read_csv(TAB / "forecast_results_common.csv")
res = res[res.split == "within"]
fig, axs = plt.subplots(1, 2, figsize=(11, 5.4), sharey=True)
hz = ["1h", "6h", "24h"]
x = np.arange(3)
for ax, (tgt, name) in zip(axs, [("air_temp_c", "Temperature"),
                                  ("humidity_percent", "Humidity")]):
    r = res[res.target == tgt].set_index(["model", "horizon"])
    for k, (model, label, color) in enumerate([("ridge", "Ridge (<1 kB)", GREEN),
                                               ("lstm", "LSTM", BLUE)]):
        v = [r.loc[(model, h), "skill_vs_best_baseline_%"] for h in hz]
        bars = ax.bar(x + (k - 0.5) * 0.36, v, 0.34, color=color, label=label)
        for b, val in zip(bars, v):
            txt = "0%" if abs(val) < 0.5 else f"{val:+.0f}%".replace("-", "−")
            ax.text(b.get_x() + b.get_width() / 2,
                    val + (1.2 if val >= 0 else -1.2), txt,
                    ha="center", va="bottom" if val >= 0 else "top", fontsize=18)
    ax.axhline(0, color="#1D2B26", lw=1.2)
    ax.set_xticks(x, ["1 h", "6 h", "24 h"])
    ax.set_title(name, fontsize=20, fontweight="bold", loc="left")
    ax.grid(axis="x", visible=False)
axs[0].set_ylabel("Error reduction vs best naive (%)")
axs[0].set_ylim(-18, 34)
axs[1].legend(frameon=False, loc="upper right")
fig.tight_layout()
fig.savefig(OUT / "slide_skill.png")
plt.close(fig)

# ---- 2. gas channel across the five deployments ---------------------------
fig, ax = plt.subplots(figsize=(9.4, 5.2))
for src, (lbl, color) in DEP.items():
    d = df[(df.source_dataset == src) & (df.co2_ppm > 0)]
    ax.plot(d.timestamp, d.co2_ppm, ".", ms=2.2, color=color, label=lbl,
            rasterized=True)
ax.set_yscale("log")
ax.axhspan(46.6, 8003, color=GREY, alpha=0.15, zorder=0)
ax.text(pd.Timestamp("2025-09-20"), 2600, "plausible band", fontsize=17,
        color="#5B6662")
ax.set_ylabel("CO₂ estimate (ppm, log)")
ax.set_ylim(1e1, 4e5)
ax.xaxis.set_major_locator(mdates.MonthLocator())
ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
ax.legend(ncol=5, frameon=False, loc="lower center", markerscale=6,
          handletextpad=0.2, columnspacing=1.4)
fig.savefig(OUT / "slide_gas.png")
plt.close(fig)

# ---- 3. the 22 June re-wiring event -----------------------------------------
d = df[(df.timestamp >= "2025-06-19") & (df.timestamp < "2025-06-27")]
fig, axs = plt.subplots(3, 1, figsize=(10.4, 6.3), sharex=True)
panels = [("light_level_raw", "Light ch.", AMBER, False),
          ("rain_level_raw", "Rain ch.", "#3D6FA8", False),
          ("co2_ppm", "CO₂ (log)", GREEN, True)]
for ax, (col, label, color, log) in zip(axs, panels):
    v = d[col].where(d[col] > 0) if log else d[col]
    ax.plot(d.timestamp, v, lw=1.4, color=color)
    ax.axvline(EVENT, color="#1D2B26", lw=1.6, ls="--")
    ax.set_ylabel(label)
    if log:
        ax.set_yscale("log")
        ax.set_ylim(10, 2e5)
    else:
        ax.set_yticks([0, 10000, 20000], ["0", "10k", "20k"])
axs[0].text(EVENT + pd.Timedelta("2h"), 23000, "re-wiring, 22 Jun 11:44",
            fontsize=17, va="top")
axs[-1].xaxis.set_major_locator(mdates.DayLocator())
axs[-1].xaxis.set_major_formatter(mdates.DateFormatter("%d"))
axs[-1].set_xlabel("June 2025")
fig.align_ylabels(axs)
fig.tight_layout()
fig.savefig(OUT / "slide_rewire.png")
plt.close(fig)

# ---- 4. forecast example (enclosure air temperature, 6 h ahead) -----------
from forecasting import load_grid, build_supervised, make_split
g = load_grid()
X, y, y_naive = build_supervised(g, "air_temp_c", 24)
tr, te = make_split(X.index, "within")
m = Ridge(alpha=1.0).fit(X[tr], y[tr].values - y_naive[tr].values)
pred = y_naive[te].values + m.predict(X[te])
# rows are indexed by forecast-issue time t; the target is the value at t + 6 h,
# so plot everything at the time the temperature is actually observed
idx = X.index[te] + pd.Timedelta("6h")
win = idx >= idx.max() - pd.Timedelta("3D")
fig, ax = plt.subplots(figsize=(9.4, 5.0))
ax.plot(idx[win], y[te][win], color="#1D2B26", lw=2.4, label="Observed")
ax.plot(idx[win], pred[win], color=GREEN, lw=2.2, label="Ridge, 6 h ahead")
ax.plot(idx[win], y_naive[te][win], color=AMBER, lw=2.0, ls="--",
        label="Same time yesterday")
ax.set_ylabel("Enclosure air temp. (°C)")
loc = mdates.HourLocator(byhour=[0, 6, 12, 18])
ax.xaxis.set_major_locator(loc)
ax.xaxis.set_major_formatter(mdates.ConciseDateFormatter(loc))
ax.legend(frameon=False, ncol=3, loc="lower center", bbox_to_anchor=(0.5, 1.0),
          handlelength=1.8)
fig.savefig(OUT / "slide_forecast.png")
plt.close(fig)

# ---- 5. autoencoder reconstruction error + reproduction check -------------
from anomaly_detection import load as load_anom, standardize, fit_ae, ae_scores
df2, F = load_anom()
is_clean = df2.source_dataset.isin(["ds3_part1", "ds3_part2"]) & ~df2.any_fault
Z, med, iqr = standardize(F, is_clean)
ae = fit_ae(Z[is_clean])
s = ae_scores(ae, Z)
thr = np.quantile(s[is_clean.values], 0.995)
ok = ~df2.any_fault
fig, ax = plt.subplots(figsize=(9.6, 5.2))
ax.plot(df2.timestamp[ok], s[ok], ".", ms=2.2, color="#3D6FA8",
        label="Normal (reference)", rasterized=True)
ax.plot(df2.timestamp[~ok], s[~ok], ".", ms=2.2, color=AMBER,
        label="Faulted (reference)", rasterized=True)
ax.axhline(thr, color="#1D2B26", lw=1.6, ls="--", label="Threshold")
ax.set_yscale("log")
ax.set_ylabel("Reconstruction error (log)")
ax.annotate("light sensor still\nworking (pre-22 Jun)",
            xy=(pd.Timestamp("2025-06-21 12:00"), 1.2),
            xytext=(pd.Timestamp("2025-06-30"), 0.0012), fontsize=17,
            arrowprops=dict(arrowstyle="-", lw=1.2, color="#1D2B26"))
ax.xaxis.set_major_locator(mdates.MonthLocator())
ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
ax.legend(frameon=False, ncol=3, loc="lower center", bbox_to_anchor=(0.5, 1.0),
          markerscale=6, handletextpad=0.3, columnspacing=1.2)
fig.savefig(OUT / "slide_anomaly.png")
plt.close(fig)

y_true = df2.any_fault.values
pred_ae = s > thr
fe = df2.source_dataset.isin(["ds1", "ds2_failed"]).values
d4 = df2.source_dataset.eq("ds4").values
test = ~df2.source_dataset.isin(["ds3_part1", "ds3_part2"]).values
_, rec, f1, _ = precision_recall_fscore_support(y_true[fe], pred_ae[fe],
                                                average="binary")
print(f"AE check: D1+D2 F1={f1:.3f} recall={rec:.3f} | D4 FPR={pred_ae[d4].mean():.4f}"
      f" | AUC(all test)={roc_auc_score(y_true[test], s[test]):.3f}"
      "  (Table IV: 0.964 / 1.00 / 0.0168 / 0.971)")
print("skill table used:")
print(res[res.model.isin(["ridge", "lstm"])].pivot_table(
    index="model", columns=["target", "horizon"],
    values="skill_vs_best_baseline_%").round(1).to_string())
print("saved to", OUT)
