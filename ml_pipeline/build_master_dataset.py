"""Merge all Amaranthus Pi sensor CSVs into one master dataset.

Outputs (in ml_pipeline/data/):
  master_dataset.csv        - all rows, numeric-coerced, physical-fault flags added
  master_forecasting.csv    - 5-min regular grid, faults masked, short gaps interpolated

Fault flags are rule-based physical-plausibility checks; they serve as the
reference labels for the sensor-fault detection evaluation.
"""
import pandas as pd
import numpy as np
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(__file__).resolve().parent / "data"
OUT.mkdir(exist_ok=True)

SOURCES = {
    "ds1": ROOT / "amaranthus_dataset_1_aligned.csv",
    "ds2_failed": ROOT / "amaranthus 2nd dataset failed.csv",
    "ds3_part1": ROOT / "amaranthus_3rd_part1_cleaned.csv",
    "ds3_part2": ROOT / "amaranthus_3rd_part2_cleaned.csv",
    "ds4": ROOT / "sensor_log_cleaned.csv",
}

NUM_COLS = [
    "air_temp_c", "humidity_percent", "water_soil_temp_c", "air_pressure_hpa",
    "soil_moisture_raw", "light_level_raw", "rain_level_raw",
    "co2_ppm", "nh3_ppm", "voc_ppm",
    "nitrogen_mg_kg", "phosphorus_mg_kg", "potassium_mg_kg",
]
STATUS_COLS = [
    "air_pressure_status", "soil_moisture_status", "light_level_status",
    "rain_level_status", "nitrogen_status", "phosphorus_status", "potassium_status",
]

# Physical plausibility ranges (inclusive). Outside -> fault flag.
PLAUSIBLE = {
    "air_temp_c": (5, 60),
    "humidity_percent": (0, 100),
    "water_soil_temp_c": (5, 60),
    "air_pressure_hpa": (850, 1100),
    "soil_moisture_raw": (0, 32766),   # 32767 = int16 saturation fault
    "light_level_raw": (0, 32766),
    "rain_level_raw": (0, 32766),
    # Gas channels (MQ135-derived, uncalibrated): bounds set data-driven below
    # from the well-calibrated deployments (ds3_part1, ds3_part2, ds4).
    "co2_ppm": None,
    "nh3_ppm": None,
    "voc_ppm": None,
    "nitrogen_mg_kg": (0, 2000),
    "phosphorus_mg_kg": (0, 2000),
    "potassium_mg_kg": (0, 2000),
}


def load_one(name: str, path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, low_memory=False)
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    df = df.dropna(subset=["timestamp"]).copy()
    for c in NUM_COLS:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df["source_dataset"] = name
    return df[["timestamp", "source_dataset"] + NUM_COLS + STATUS_COLS]


def main():
    frames = [load_one(n, p) for n, p in SOURCES.items()]
    df = pd.concat(frames, ignore_index=True)
    df = df.sort_values("timestamp").drop_duplicates(subset="timestamp").reset_index(drop=True)

    # Data-driven operating bands for uncalibrated gas channels, from the
    # D3a-D4 deployments, whose gas values above 10,000 were divided by 350 in an
    # earlier cleaning step (../clean_amaranthus_datasets.py). ds1/ds2 enter raw:
    # after the 22 June 2025 re-wiring their gas readings sit far above these
    # bands (50-100x the pre-event level, rising) -> systematic gas fault.
    # See RESULTS.md, "Corrections (November 2026)".
    good = df[df.source_dataset.isin(["ds3_part1", "ds3_part2", "ds4"])]
    for c in ["co2_ppm", "nh3_ppm", "voc_ppm"]:
        lo = max(0.0, good[c].quantile(0.001) * 0.5)
        hi = good[c].quantile(0.999) * 2.0
        PLAUSIBLE[c] = (lo, hi)
        print(f"gas band {c}: ({lo:.1f}, {hi:.1f})")

    # Fault flags: missing or physically implausible
    for c, (lo, hi) in PLAUSIBLE.items():
        df[f"fault_{c}"] = (~df[c].between(lo, hi)) & df[c].notna()
    fault_cols = [f"fault_{c}" for c in PLAUSIBLE]
    df["n_faults"] = df[fault_cols].sum(axis=1)
    df["any_fault"] = df["n_faults"] > 0

    df.to_csv(OUT / "master_dataset.csv", index=False)

    # ---- Forecasting version: mask faults, regular 5-min grid, interpolate short gaps
    fc = df.set_index("timestamp").copy()
    for c in PLAUSIBLE:
        fc.loc[fc[f"fault_{c}"], c] = np.nan
    fc = fc[NUM_COLS].resample("5min").mean()
    # interpolate gaps up to 30 min (6 steps); leave longer gaps as NaN
    fc = fc.interpolate(method="time", limit=6, limit_direction="both")
    fc.to_csv(OUT / "master_forecasting.csv")

    # ---- Report
    print(f"Master: {len(df)} rows, {df.timestamp.min()} -> {df.timestamp.max()}")
    print(f"Rows with >=1 fault: {int(df.any_fault.sum())} ({df.any_fault.mean()*100:.1f}%)")
    print("\nFaults by sensor:")
    for c in PLAUSIBLE:
        n = int(df[f'fault_{c}'].sum())
        if n:
            print(f"  {c:22s} {n:6d} ({n/len(df)*100:.2f}%)")
    print("\nFault rate by source dataset:")
    print(df.groupby("source_dataset")["any_fault"].agg(["sum", "mean", "count"]))
    print(f"\nForecasting grid: {len(fc)} 5-min slots, "
          f"missing after interpolation:")
    miss = fc.isna().mean().sort_values(ascending=False) * 100
    print(miss.round(1).to_string())


if __name__ == "__main__":
    main()
