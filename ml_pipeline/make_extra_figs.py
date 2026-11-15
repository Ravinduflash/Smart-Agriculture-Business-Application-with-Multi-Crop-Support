# -*- coding: utf-8 -*-
"""Figures for the manuscript's originally-referenced Figs. 1-5:
   architecture diagram, light diurnal figure, potassium step figure,
   and resized field photos for the two-panel node figure."""
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from pathlib import Path
from PIL import Image

HERE = Path(__file__).resolve().parent
COL = HERE / "figures" / "col"; COL.mkdir(parents=True, exist_ok=True)
RES = Path(r"d:\lectures\Research")

plt.rcParams.update({
    "font.size": 7, "axes.labelsize": 7, "figure.dpi": 300,
    "savefig.dpi": 300, "savefig.bbox": "tight",
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": "#e6e6e6", "grid.linewidth": 0.4,
    "axes.axisbelow": True, "legend.fontsize": 6,
})
W = 3.45
BLUE, GREEN, ORANGE = "#0072B2", "#009E73", "#E69F00"

# ---- Fig 1: three-tier architecture diagram ----------------------------
fig, ax = plt.subplots(figsize=(W, 3.1))
ax.axis("off"); ax.set_xlim(0, 10); ax.set_ylim(0, 13)

def box(y, h, title, lines, fc):
    ax.add_patch(FancyBboxPatch((0.4, y), 9.2, h, boxstyle="round,pad=0.15",
                                fc=fc, ec="#444444", lw=0.8))
    ax.text(5, y + h - 0.55, title, ha="center", fontsize=7.5,
            weight="bold", color="#1a1a1a")
    for k, ln in enumerate(lines):
        ax.text(5, y + h - 1.25 - 0.62 * k, ln, ha="center", fontsize=6.3,
                color="#333333")

def arrow(y1, y2, label, side=5):
    ax.add_patch(FancyArrowPatch((side, y1), (side, y2), arrowstyle="<->",
                                 mutation_scale=9, lw=0.9, color="#444444"))
    ax.text(side + 0.25, (y1 + y2) / 2, label, fontsize=6, va="center",
            color="#444444")

box(9.6, 3.1, "Tier 1 \u2014 Field Sensor Node",
    ["Raspberry Pi 4B + ADS1115 (16-bit ADC)",
     "T/RH, soil moisture & temp., NPK (RS-485),",
     "MQ135 gas, light, rain, pressure \u2014 5-min sampling"],
    "#e8f1f8")
arrow(9.5, 8.4, "Wi-Fi / REST ingest")
box(5.3, 3.0, "Tier 2 \u2014 Google Firebase (serverless)",
    ["Realtime DB / Firestore (sensorReadings,",
     "piConfigs, predictions)", "Auth \u00b7 security rules \u00b7 Cloud Functions"],
    "#e6f4ee")
arrow(5.2, 4.1, "REST / onSnapshot")
box(0.7, 3.3, "Tier 3 \u2014 Web Application (Netlify CDN)",
    ["React + TypeScript SPA \u00b7 Recharts dashboards",
     "ONNX Runtime Web: ridge forecasters (<1 kB),",
     "autoencoder fault detector \u00b7 Gemini API advisor"],
    "#fdf3e2")
fig.savefig(COL / "fig_arch_col.png")
plt.close(fig)

# ---- data-driven figs ---------------------------------------------------
df = pd.read_csv(HERE / "data" / "master_dataset.csv", low_memory=False,
                 parse_dates=["timestamp"])
d1 = df[df.source_dataset == "ds1"].set_index("timestamp")

# Fig 4: light level diurnal + cloud variability (4 days of D1)
win = d1.loc["2025-06-24":"2025-06-27"]
fig, ax = plt.subplots(figsize=(W, 1.9))
ax.plot(win.index, win.light_level_raw, lw=0.7, color=ORANGE)
ax.set_ylabel("Light level (raw ADC)")
ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))
fig.savefig(COL / "fig_light_col.png")
plt.close(fig)

# Fig 5: stepwise potassium decline over deployment D1
fig, ax = plt.subplots(figsize=(W, 1.9))
ax.plot(d1.index, d1.potassium_mg_kg, lw=0.7, color=GREEN)
ax.set_ylabel("Soil potassium (mg/kg)")
ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))
fig.savefig(COL / "fig_potassium_col.png")
plt.close(fig)

# ---- resized photos ------------------------------------------------------
def shrink(src, dst, width=1400, quality=85):
    im = Image.open(src)
    im = im.convert("RGB")
    h = round(im.height * width / im.width)
    im.resize((width, h), Image.LANCZOS).save(dst, "JPEG", quality=quality)
    print(dst.name, f"{dst.stat().st_size/1024:.0f} KB")

shrink(RES / "WhatsApp Image 2025-10-31 at 7.36.45 PM.jpeg",
       COL / "photo_node.jpg")
shrink(RES / "WhatsApp Image 2025-10-31 at 7.36.46 PM.jpeg",
       COL / "photo_plot.jpg")
print("done ->", COL)
