"""Column-width (3.45 in) figures for the camera-ready manuscript.

Fixes over the submitted figures: readable date axes, legends outside the
data, and a new figure documenting the 22 June 2025 re-wiring event that
started both the gas scaling fault and the light-channel fault.
Also prints a check that the autoencoder reproduces Table IV.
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
OUT = HERE / "figures" / "cr"; OUT.mkdir(exist_ok=True, parents=True)

plt.rcParams.update({
    "font.size": 7, "axes.titlesize": 7.5, "axes.labelsize": 7,
    "figure.dpi": 300, "savefig.dpi": 300, "savefig.bbox": "tight",
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": "#e6e6e6", "grid.linewidth": 0.4,
    "axes.axisbelow": True, "legend.fontsize": 6,
})
W = 3.45
C = {"blue": "#0072B2", "orange": "#E69F00", "green": "#009E73",
     "verm": "#D55E00", "gray": "#6E6E6E"}
# Logging restarted at 11:44 after the loose-wire crash with the channels still correct (to 11:51); the faulty
# re-wiring happened during the 11:51-12:34 stop, and both faults start when logging resumes at 12:34.
EVENT = pd.Timestamp("2025-06-22 12:34")

df = pd.read_csv(HERE / "data" / "master_dataset.csv", low_memory=False,
                 parse_dates=["timestamp"]).sort_values("timestamp")


def day_axis(ax, interval=1, fmt="%b %d"):
    ax.xaxis.set_major_locator(mdates.DayLocator(interval=interval))
    ax.xaxis.set_major_formatter(mdates.DateFormatter(fmt))


# ---- Fig: 22 June re-wiring event (light, rain, CO2) --------------------
d = df[(df.timestamp >= "2025-06-19") & (df.timestamp < "2025-06-27")]
fig, axs = plt.subplots(3, 1, figsize=(W, 2.35), sharex=True)
panels = [("light_level_raw", "Light ch.\n(raw ADC)", C["orange"], False),
          ("rain_level_raw", "Rain ch.\n(raw ADC)", C["blue"], False),
          ("co2_ppm", "CO$_2$ est.\n(ppm, log)", C["verm"], True)]
for ax, (col, label, color, log) in zip(axs, panels):
    v = d[col].where(d[col] > 0) if log else d[col]
    ax.plot(d.timestamp, v, lw=0.6, color=color)
    ax.axvline(EVENT, color="#333333", lw=0.8, ls="--")
    ax.set_ylabel(label)
    if log:
        ax.set_yscale("log")
        ax.set_ylim(10, 2e5)
axs[0].text(EVENT, axs[0].get_ylim()[1], " re-wiring, 22 Jun 12:34",
            fontsize=6, va="top")
day_axis(axs[-1], fmt="%d")
axs[-1].set_xlabel("June 2025")
fig.align_ylabels(axs)
fig.savefig(OUT / "fig_rewire_event.png")
plt.close(fig)

# ---- Fig: soil N and K across D1 ----------------------------------------
d1 = df[df.source_dataset == "ds1"]
fig, axs = plt.subplots(2, 1, figsize=(W, 1.75), sharex=True)
axs[0].plot(d1.timestamp, d1.nitrogen_mg_kg, lw=0.6, color=C["blue"])
axs[0].set_ylabel("N (mg/kg)")
axs[1].plot(d1.timestamp, d1.potassium_mg_kg, lw=0.6, color=C["green"])
axs[1].set_ylabel("K (mg/kg)")
day_axis(axs[1], interval=7)
fig.align_ylabels(axs)
fig.savefig(OUT / "fig_npk.png")
plt.close(fig)

# ---- Fig: forecast example (air temp, 6 h, within split) ----------------
from forecasting import load_grid, build_supervised, make_split
g = load_grid()
X, y, y_naive = build_supervised(g, "air_temp_c", 24)
tr, te = make_split(X.index, "within")
m = Ridge(alpha=1.0).fit(X[tr], y[tr].values - y_naive[tr].values)
pred = y_naive[te].values + m.predict(X[te])
# rows are indexed by forecast-issue time t; the target is the value at t + 6 h,
# so plot everything at the target time (when the temperature is observed)
idx = X.index[te] + pd.Timedelta("6h")
win = idx >= idx.max() - pd.Timedelta("3D")
fig, ax = plt.subplots(figsize=(W, 1.9))
ax.plot(idx[win], y[te][win], color="#333333", lw=1.1, label="Observed")
ax.plot(idx[win], pred[win], color=C["blue"], lw=0.9, label="Ridge, 6 h ahead")
ax.plot(idx[win], y_naive[te][win], color=C["orange"], lw=0.8, ls="--",
        label="Seasonal naive")
ax.set_ylabel("Enclosure air temp. (°C)")
loc = mdates.HourLocator(byhour=[0, 6, 12, 18])
ax.xaxis.set_major_locator(loc)
ax.xaxis.set_major_formatter(mdates.ConciseDateFormatter(loc))
ax.legend(frameon=False, ncol=3, loc="lower center",
          bbox_to_anchor=(0.5, 1.0), handlelength=1.6)
fig.savefig(OUT / "fig_forecast.png")
plt.close(fig)

# ---- Fig: autoencoder anomaly scores + reproduction check ---------------
from anomaly_detection import load as load_anom, standardize, fit_ae, ae_scores
df2, F = load_anom()
is_clean = df2.source_dataset.isin(["ds3_part1", "ds3_part2"]) & ~df2.any_fault
Z, med, iqr = standardize(F, is_clean)
ae = fit_ae(Z[is_clean])
s = ae_scores(ae, Z)
thr = np.quantile(s[is_clean.values], 0.995)
ok = ~df2.any_fault
fig, ax = plt.subplots(figsize=(W, 2.0))
ax.plot(df2.timestamp[ok], s[ok], ".", ms=0.8, color=C["blue"],
        label="Normal (reference)", rasterized=True)
ax.plot(df2.timestamp[~ok], s[~ok], ".", ms=0.8, color=C["verm"],
        label="Faulted (reference)", rasterized=True)
ax.axhline(thr, color="#333333", lw=0.8, ls="--", label="Threshold")
ax.set_yscale("log")
ax.set_ylabel("AE reconstruction error")
ax.annotate("light sensor still\nworking (pre-22 Jun)", xy=(pd.Timestamp("2025-06-21 12:00"), 1.2),
            xytext=(pd.Timestamp("2025-06-27"), 0.0011), fontsize=5.5,
            arrowprops=dict(arrowstyle="-", lw=0.5, color="#333333"))
ax.xaxis.set_major_locator(mdates.MonthLocator())
ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
ax.legend(frameon=False, ncol=3, loc="lower center", bbox_to_anchor=(0.5, 1.0),
          markerscale=6, handletextpad=0.2, columnspacing=1.0)
fig.savefig(OUT / "fig_anomaly.png")
plt.close(fig)

y_true = df2.any_fault.values
pred_ae = s > thr
fe = df2.source_dataset.isin(["ds1", "ds2_failed"]).values
d4 = df2.source_dataset.eq("ds4").values
_, r, f1, _ = precision_recall_fscore_support(y_true[fe], pred_ae[fe],
                                              average="binary")
test = ~df2.source_dataset.isin(["ds3_part1", "ds3_part2"]).values
print(f"AE check: D1+D2 F1={f1:.3f} recall={r:.3f} | D4 FPR={pred_ae[d4].mean():.4f}"
      f" | AUC(all test)={roc_auc_score(y_true[test], s[test]):.3f}"
      "  (Table IV: 0.964 / 1.00 / 0.0168 / 0.971)")

# which rule-clean D1+D2 rows does the AE flag?
clean_fe = fe & ~y_true
pre = clean_fe & (df2.timestamp < EVENT).values
post = clean_fe & (df2.timestamp >= EVENT).values
print(f"rule-clean D1+D2 rows: {clean_fe.sum()} | before 22 Jun event: {pre.sum()}"
      f" flagged {pred_ae[pre].mean():.2f} | after: {post.sum()} flagged {pred_ae[post].mean():.2f}")
top = (Z.abs()[pre]).mean().sort_values(ascending=False).head(3).round(1)
print("largest mean |z| channels before the event:", top.to_dict())
print("saved to", OUT)
