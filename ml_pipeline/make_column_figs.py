"""Column-width (3.45 in) versions of the manuscript figures."""
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from pathlib import Path
from sklearn.linear_model import Ridge

HERE = Path(__file__).resolve().parent
COL = HERE / "figures" / "col"; COL.mkdir(exist_ok=True, parents=True)

plt.rcParams.update({
    "font.size": 7, "axes.titlesize": 7.5, "axes.labelsize": 7,
    "figure.dpi": 300, "savefig.dpi": 300, "savefig.bbox": "tight",
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": "#e6e6e6", "grid.linewidth": 0.4,
    "axes.axisbelow": True, "legend.fontsize": 6,
})
W = 3.45

C = {"blue": "#0072B2", "orange": "#E69F00", "green": "#009E73",
     "verm": "#D55E00", "pink": "#CC79A7", "gray": "#6E6E6E"}
DEPLOY_COLORS = [C["blue"], C["orange"], C["green"], C["verm"], C["pink"]]
LBL = {"ds1": "D1", "ds2_failed": "D2", "ds3_part1": "D3a",
       "ds3_part2": "D3b", "ds4": "D4"}
ORDER = list(LBL)

df = pd.read_csv(HERE / "data" / "master_dataset.csv", low_memory=False,
                 parse_dates=["timestamp"])

# ---- Fig: gas calibration fault (log scale) ---------------------------
fig, ax = plt.subplots(figsize=(W, 2.1))
for i, src in enumerate(ORDER):
    d = df[(df.source_dataset == src) & (df.co2_ppm > 0)]
    ax.plot(d.timestamp, d.co2_ppm, ".", ms=0.8, color=DEPLOY_COLORS[i],
            label=LBL[src], rasterized=True)
ax.set_yscale("log")
ax.axhspan(46.6, 8003, color=C["gray"], alpha=0.12, zorder=0)
ax.text(df.timestamp.iloc[200], 1800, "plausible band", fontsize=6,
        color=C["gray"])
ax.set_ylabel("CO$_2$ estimate (ppm, log)")
ax.xaxis.set_major_locator(mdates.MonthLocator())
ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
ax.legend(ncol=5, frameon=False, loc="upper right", markerscale=6,
          handletextpad=0.1, columnspacing=0.8)
fig.savefig(COL / "fig_gas_col.png")
plt.close(fig)

# ---- Fig: forecast example (air temp, 6 h, within split) ---------------
from forecasting import load_grid, build_supervised, make_split
g = load_grid()
X, y, y_naive = build_supervised(g, "air_temp_c", 24)
tr, te = make_split(X.index, "within")
m = Ridge(alpha=1.0).fit(X[tr], y[tr].values - y_naive[tr].values)
pred = y_naive[te].values + m.predict(X[te])
idx = X.index[te]
win = idx >= idx.max() - pd.Timedelta("3D")
fig, ax = plt.subplots(figsize=(W, 2.0))
ax.plot(idx[win], y[te][win], color="#333333", lw=1.1, label="Observed")
ax.plot(idx[win], pred[win], color=C["blue"], lw=0.9, label="Ridge (6 h ahead)")
ax.plot(idx[win], y_naive[te][win], color=C["orange"], lw=0.8, ls="--",
        label="Seasonal naive")
ax.set_ylabel("Air temperature (°C)")
ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))
ax.legend(frameon=False, ncol=1, loc="upper left")
fig.savefig(COL / "fig_forecast_col.png")
plt.close(fig)

# ---- Fig: autoencoder anomaly scores -----------------------------------
from anomaly_detection import load as load_anom, standardize, fit_ae, ae_scores
df2, F = load_anom()
is_clean = df2.source_dataset.isin(["ds3_part1", "ds3_part2"]) & ~df2.any_fault
Z, med, iqr = standardize(F, is_clean)
ae = fit_ae(Z[is_clean])
s = ae_scores(ae, Z)
thr = np.quantile(s[is_clean.values], 0.995)
ok = ~df2.any_fault
fig, ax = plt.subplots(figsize=(W, 2.1))
ax.plot(df2.timestamp[ok], s[ok], ".", ms=0.8, color=C["blue"],
        label="Normal (reference)", rasterized=True)
ax.plot(df2.timestamp[~ok], s[~ok], ".", ms=0.8, color=C["verm"],
        label="Faulted (reference)", rasterized=True)
ax.axhline(thr, color="#333333", lw=0.8, ls="--", label="Threshold")
ax.set_yscale("log")
ax.set_ylabel("AE reconstruction error")
ax.xaxis.set_major_locator(mdates.MonthLocator())
ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
ax.legend(frameon=False, ncol=1, loc="lower right", markerscale=6)
fig.savefig(COL / "fig_anomaly_col.png")
plt.close(fig)

print("saved to", COL)
