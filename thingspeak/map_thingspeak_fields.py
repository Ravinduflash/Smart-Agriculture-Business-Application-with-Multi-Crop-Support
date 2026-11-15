# -*- coding: utf-8 -*-
"""Map the raw ThingSpeak feed export to named sensor columns.

Field mapping is taken from thingspeak/data.txt (channel 2989974):
    field1 -> Air Temperature        (DHT22)
    field2 -> Air Humidity           (DHT22)
    field3 -> Water/Soil Temperature (DS18B20)
    field4 -> Soil Moisture Level    (HW-080)
    field5 -> Light Level            (LDR)
    field6 -> Nitrogen  (N)          (NPK sensor)
    field7 -> Phosphorus (P)         (NPK sensor)
    field8 -> Potassium (K)          (NPK sensor)

Column names match the Firestore/sensor_log schema so the output can be fed
to the same pipeline. Status columns are derived with the same thresholds the
Pi firmware uses, and int16 saturation (32767) is flagged rather than silently
kept, since it is a sensor fault rather than a reading.
"""
import argparse
import numpy as np
import pandas as pd
from pathlib import Path

HERE = Path(__file__).resolve().parent

FIELD_MAP = {
    "field1": "air_temp_c",
    "field2": "humidity_percent",
    "field3": "water_soil_temp_c",
    "field4": "soil_moisture_raw",
    "field5": "light_level_raw",
    "field6": "nitrogen_mg_kg",
    "field7": "phosphorus_mg_kg",
    "field8": "potassium_mg_kg",
}

# Thresholds mirrored from raspberry_module/all_sensors_script_new.py
SOIL_THRESHOLDS = {"low": 23000, "optimal": 16000}
LDR_VERY_DARK, LDR_LOW_LIGHT, LDR_MEDIUM_LIGHT = 22000, 17000, 8000
NPK_THRESHOLDS = {
    "nitrogen_mg_kg": {"low": 60, "optimal": 120},
    "phosphorus_mg_kg": {"low": 25, "optimal": 50},
    "potassium_mg_kg": {"low": 50, "optimal": 100},
}
INT16_SATURATION = 32767


def soil_status(v):
    if pd.isna(v):
        return "N/A"
    if v > SOIL_THRESHOLDS["low"]:
        return "Dry"
    if v > SOIL_THRESHOLDS["optimal"]:
        return "Optimal"
    return "Wet"


def light_status(v):
    if pd.isna(v):
        return "N/A"
    if v > LDR_VERY_DARK:
        return "Very Dark"
    if v > LDR_LOW_LIGHT:
        return "Dark"
    if v > LDR_MEDIUM_LIGHT:
        return "Medium Light"
    return "Bright"


def npk_status(v, channel):
    if pd.isna(v):
        return "N/A"
    th = NPK_THRESHOLDS[channel]
    if v < th["low"]:
        return "Low"
    if v < th["optimal"]:
        return "Normal"
    return "High"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--infile", default="feeds (3).csv")
    ap.add_argument("--outfile", default="thingspeak_mapped.csv")
    args = ap.parse_args()

    src = HERE / args.infile
    df = pd.read_csv(src, low_memory=False)
    print(f"read {len(df)} rows from {src.name}")

    # ThingSpeak stores created_at in UTC; the Pi logs local Sri Lanka time
    # (UTC+5:30). Convert so timestamps line up with the on-device CSVs.
    out = pd.DataFrame()
    out["timestamp"] = (pd.to_datetime(df["created_at"], utc=True)
                        .dt.tz_convert("Asia/Colombo")
                        .dt.tz_localize(None)
                        .dt.strftime("%Y-%m-%d %H:%M:%S"))
    out["entry_id"] = df["entry_id"]

    for field, name in FIELD_MAP.items():
        out[name] = pd.to_numeric(df[field], errors="coerce")

    # int16 saturation is a fault code, not a measurement
    saturated = {}
    for c in ("soil_moisture_raw", "light_level_raw"):
        mask = out[c] == INT16_SATURATION
        saturated[c] = int(mask.sum())
        out.loc[mask, c] = np.nan
    # the LDR occasionally reports negative counts, which is not physical
    neg = int((out["light_level_raw"] < 0).sum())
    out.loc[out["light_level_raw"] < 0, "light_level_raw"] = np.nan

    out["soil_moisture_status"] = out["soil_moisture_raw"].map(soil_status)
    out["light_level_status"] = out["light_level_raw"].map(light_status)
    for c in NPK_THRESHOLDS:
        out[f"{c.split('_')[0]}_status"] = out[c].map(lambda v, ch=c: npk_status(v, ch))

    dst = HERE / args.outfile
    out.to_csv(dst, index=False)

    print(f"\nwrote {dst.name}: {len(out)} rows, {len(out.columns)} columns")
    print(f"period: {out.timestamp.min()} -> {out.timestamp.max()}")
    print("\nint16 saturation (32767) masked as missing:")
    for c, n in saturated.items():
        print(f"  {c:20s} {n:5d} rows")
    print(f"  light_level_raw negative: {neg} rows")
    print("\nNPK coverage (non-zero readings):")
    for c in NPK_THRESHOLDS:
        v = out[c]
        print(f"  {c:20s} {int((v > 0).sum()):6d}/{len(v)} "
              f"({(v > 0).mean() * 100:.1f}%)  max={v.max():.0f} mg/kg")


if __name__ == "__main__":
    main()
