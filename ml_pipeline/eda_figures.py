"""EDA + publication figures for the SAS paper.

Reads ml_pipeline/data/master_dataset.csv, writes 300-dpi figures to
ml_pipeline/figures/ and summary tables to ml_pipeline/tables/.
"""
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIG = HERE / "figures"; FIG.mkdir(exist_ok=True)
TAB = HERE / "tables"; TAB.mkdir(exist_ok=True)

# Okabe-Ito derived, CVD-validated order
C = {"blue": "#0072B2", "orange": "#E69F00", "green": "#009E73",
     "verm": "#D55E00", "pink": "#CC79A7", "gray": "#6E6E6E"}
DEPLOY_COLORS = [C["blue"], C["orange"], C["green"], C["verm"], C["pink"]]
DEPLOY_LABELS = {
    "ds1": "D1 (Jun 19–Jul 22)", "ds2_failed": "D2 (Jul 23–Aug 6)",
    "ds3_part1": "D3a (Aug 7–18)", "ds3_part2": "D3b (Aug 22–Sep 7)",
    "ds4": "D4 (Sep 18–Oct 11)",
}

plt.rcParams.update({
    "font.size": 8.5, "axes.titlesize": 9, "axes.labelsize": 8.5,
    "figure.dpi": 300, "savefig.dpi": 300, "savefig.bbox": "tight",
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": "#e6e6e6", "grid.linewidth": 0.5,
    "axes.axisbelow": True,
})

df = pd.read_csv(HERE / "data" / "master_dataset.csv", low_memory=False)
df["timestamp"] = pd.to_datetime(df["timestamp"])
order = ["ds1", "ds2_failed", "ds3_part1", "ds3_part2", "ds4"]

# ---------------------------------------------------------------- fig 1
# Data overview: temp / humidity / soil moisture across all deployments
fig, axes = plt.subplots(3, 1, figsize=(7.0, 5.2), sharex=True)
panels = [("air_temp_c", "Air temperature (°C)"),
          ("humidity_percent", "Relative humidity (%)"),
          ("soil_moisture_raw", "Soil moisture (raw ADC)")]
for ax, (col, label) in zip(axes, panels):
    for i, src in enumerate(order):
        d = df[df.source_dataset == src].copy()
        v = d[col].where(~d[f"fault_{col}"]) if f"fault_{col}" in d else d[col]
        # break the line where the sampling gap exceeds 30 min
        gap = d.timestamp.diff().dt.total_seconds() > 1800
        v = v.mask(gap)
        ax.plot(d.timestamp, v, lw=0.5, color=DEPLOY_COLORS[i],
                label=DEPLOY_LABELS[src])
    ax.set_ylabel(label)
axes[0].legend(ncol=3, fontsize=7, frameon=False, loc="upper left",
               bbox_to_anchor=(0, 1.35))
axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))
fig.align_ylabels(axes)
fig.savefig(FIG / "fig1_data_overview.png")
plt.close(fig)

# ---------------------------------------------------------------- fig 2
# Systematic gas calibration fault: CO2 channel, log scale
fig, ax = plt.subplots(figsize=(7.0, 2.8))
for i, src in enumerate(order):
    d = df[(df.source_dataset == src) & (df.co2_ppm > 0)]
    ax.plot(d.timestamp, d.co2_ppm, ".", ms=1.2, color=DEPLOY_COLORS[i],
            label=DEPLOY_LABELS[src], rasterized=True)
ax.set_yscale("log")
ax.axhspan(46.6, 8003, color=C["gray"], alpha=0.12, zorder=0)
ax.text(df.timestamp.iloc[100], 1500, "plausible operating band",
        fontsize=7, color=C["gray"])
ax.set_ylabel("CO$_2$ estimate (ppm, log)")
ax.legend(ncol=3, fontsize=7, frameon=False, loc="upper right")
ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))
fig.savefig(FIG / "fig2_gas_calibration_fault.png")
plt.close(fig)

# ---------------------------------------------------------------- fig 3
# Diurnal cycles (median + IQR), good data only
dfg = df[~df.any_fault | True].copy()  # temp/hum faults are rare; mask per-channel
dfg["hour"] = dfg.timestamp.dt.hour
fig, axes = plt.subplots(1, 3, figsize=(7.0, 2.3))
for ax, (col, label, color) in zip(axes, [
        ("air_temp_c", "Air temp (°C)", C["blue"]),
        ("humidity_percent", "Humidity (%)", C["green"]),
        ("soil_moisture_raw", "Soil moisture (raw)", C["orange"])]):
    v = dfg[col].where(~dfg[f"fault_{col}"])
    g = dfg.assign(v=v).groupby("hour")["v"]
    med, q1, q3 = g.median(), g.quantile(0.25), g.quantile(0.75)
    ax.fill_between(med.index, q1, q3, color=color, alpha=0.18, lw=0)
    ax.plot(med.index, med, color=color, lw=1.6)
    ax.set_title(label)
    ax.set_xlabel("Hour of day")
    ax.set_xticks([0, 6, 12, 18, 23])
fig.tight_layout()
fig.savefig(FIG / "fig3_diurnal_cycles.png")
plt.close(fig)

# ---------------------------------------------------------------- tables
num_cols = ["air_temp_c", "humidity_percent", "water_soil_temp_c",
            "air_pressure_hpa", "soil_moisture_raw", "light_level_raw",
            "co2_ppm", "nh3_ppm", "voc_ppm",
            "nitrogen_mg_kg", "phosphorus_mg_kg", "potassium_mg_kg"]

# Table 1: dataset summary per deployment
rows = []
for src in order:
    d = df[df.source_dataset == src]
    rows.append({
        "deployment": DEPLOY_LABELS[src], "rows": len(d),
        "start": d.timestamp.min().date(), "end": d.timestamp.max().date(),
        "days": (d.timestamp.max() - d.timestamp.min()).days + 1,
        "fault_rate_%": round(d.any_fault.mean() * 100, 1),
    })
t1 = pd.DataFrame(rows)
t1.to_csv(TAB / "table1_deployments.csv", index=False)

# Table 2: per-channel stats on non-faulted data
rows = []
for c in num_cols:
    v = df[c].where(~df[f"fault_{c}"]) if f"fault_{c}" in df else df[c]
    rows.append({
        "channel": c, "n": int(v.notna().sum()),
        "missing_%": round(v.isna().mean() * 100, 1),
        "mean": round(v.mean(), 1), "std": round(v.std(), 1),
        "min": round(v.min(), 1), "median": round(v.median(), 1),
        "max": round(v.max(), 1),
        "fault_%": round(df[f"fault_{c}"].mean() * 100, 2) if f"fault_{c}" in df else 0.0,
    })
t2 = pd.DataFrame(rows)
t2.to_csv(TAB / "table2_channel_stats.csv", index=False)

print(t1.to_string(index=False))
print()
print(t2.to_string(index=False))
print(f"\nFigures -> {FIG}\nTables  -> {TAB}")
