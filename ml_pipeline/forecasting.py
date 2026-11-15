"""Time-series forecasting experiment for the SAS paper.

Targets:   air_temp_c, humidity_percent, soil_moisture_raw
Horizons:  1 h, 6 h, 24 h ahead (15-min grid)
Splits:    "within"  - chronological last 20% of every deployment held out
                       (primary evaluation; 48 h purge gap avoids leakage)
           "cross"   - train on D1..D3b, test on held-out deployment D4
                       (generalization stress test across redeployment)
Models:    persistence, seasonal-naive (24 h), ridge, random forest, XGBoost
           (ML models predict the residual from the seasonal anchor)
Metrics:   MAE, RMSE, R^2, skill vs persistence

Outputs:   tables/forecast_results.csv, figures/fig4_forecast_example.png,
           data/forecast_supervised_{target}_{h}.npz (reused by the LSTM script)
"""
import numpy as np
import pandas as pd
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.linear_model import Ridge
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from xgboost import XGBRegressor

HERE = Path(__file__).resolve().parent
FIG = HERE / "figures"; TAB = HERE / "tables"; DATA = HERE / "data"

STEP_MIN = 15                       # grid resolution
HORIZONS = {"1h": 4, "6h": 24, "24h": 96}
TARGETS = ["air_temp_c", "humidity_percent", "soil_moisture_raw"]
EXOG = ["air_temp_c", "humidity_percent", "water_soil_temp_c",
        "air_pressure_hpa", "soil_moisture_raw", "light_level_raw"]
TARGET_LAGS = [1, 2, 3, 4, 6, 8, 12, 16, 24, 48, 96]   # up to 24 h
TEST_START = pd.Timestamp("2025-09-18")
DEPLOYMENTS = {          # inclusive date spans of each field deployment
    "D1": ("2025-06-19", "2025-07-22"),
    "D2": ("2025-07-23", "2025-08-06"),
    "D3a": ("2025-08-07", "2025-08-18"),
    "D3b": ("2025-08-22", "2025-09-07"),
    "D4": ("2025-09-18", "2025-10-11"),
}
PURGE = pd.Timedelta("48h")   # gap between train and test inside a deployment

SEED = 42


def make_split(index: pd.DatetimeIndex, mode: str):
    """Boolean train/test masks over sample timestamps."""
    if mode == "cross":
        te = index >= TEST_START
        tr = index < TEST_START - PURGE
        return tr, te
    tr = np.zeros(len(index), bool)
    te = np.zeros(len(index), bool)
    for name, (a, b) in DEPLOYMENTS.items():
        a, b = pd.Timestamp(a), pd.Timestamp(b) + pd.Timedelta("1D")
        in_dep = (index >= a) & (index < b)
        if not in_dep.any():
            continue
        times = index[in_dep]
        cut = times[int(len(times) * 0.8)]
        te |= in_dep & (index >= cut)
        tr |= in_dep & (index < cut - PURGE)
    return tr, te


def load_grid() -> pd.DataFrame:
    g = pd.read_csv(DATA / "master_forecasting.csv", parse_dates=["timestamp"],
                    index_col="timestamp")
    g = g[EXOG].resample(f"{STEP_MIN}min").mean()
    return g


def build_supervised(g: pd.DataFrame, target: str, h_steps: int):
    """Feature matrix with target lags, exogenous context, and time encodings.
    Rows containing any NaN (gaps between deployments) are dropped, which
    guarantees every sample comes from a contiguous window."""
    X = pd.DataFrame(index=g.index)
    for lag in TARGET_LAGS:
        X[f"y_lag{lag}"] = g[target].shift(lag - 1)   # lag1 == current value
    X[f"y_roll1h"] = g[target].rolling(4).mean()
    X[f"y_roll6h"] = g[target].rolling(24).mean()
    X[f"y_roll24h"] = g[target].rolling(96).mean()
    for c in EXOG:
        if c != target:
            X[f"x_{c}"] = g[c]
            X[f"x_{c}_roll1h"] = g[c].rolling(4).mean()
    hour = g.index.hour + g.index.minute / 60
    X["sin_hour"] = np.sin(2 * np.pi * hour / 24)
    X["cos_hour"] = np.cos(2 * np.pi * hour / 24)
    y = g[target].shift(-h_steps)
    y_naive24 = g[target].shift(96 - h_steps)          # value 24 h before target time
    X["anchor"] = y_naive24                            # model sees its own anchor
    ok = X.notna().all(axis=1) & y.notna() & y_naive24.notna()
    return X[ok], y[ok], y_naive24[ok]


def evaluate(name, y_true, y_pred, mae_persist):
    mae = mean_absolute_error(y_true, y_pred)
    return {
        "model": name,
        "MAE": mae,
        "RMSE": float(np.sqrt(mean_squared_error(y_true, y_pred))),
        "R2": r2_score(y_true, y_pred),
        "skill_vs_persistence_%": (1 - mae / mae_persist) * 100,
    }


def main():
    g = load_grid()
    print(f"Grid: {len(g)} slots @ {STEP_MIN} min, "
          f"{g.index.min()} -> {g.index.max()}")
    results = []
    example = None

    for split in ["within", "cross"]:
      for target in TARGETS:
        for hname, hsteps in HORIZONS.items():
            X, y, y_naive = build_supervised(g, target, hsteps)
            tr, te = make_split(X.index, split)
            if te.sum() < 100:
                print(f"skip {split}/{target}/{hname}: too few test samples"); continue
            Xtr, ytr, Xte, yte = X[tr], y[tr], X[te], y[te]
            print(f"{split} {target} {hname}: train={tr.sum()} test={te.sum()}")

            persist = Xte["y_lag1"].values
            mae_p = mean_absolute_error(yte, persist)
            preds = {
                "persistence": persist,
                "seasonal_naive_24h": y_naive[te].values,
            }

            models = {
                "ridge": Ridge(alpha=1.0),
                "random_forest": RandomForestRegressor(
                    n_estimators=300, min_samples_leaf=2, n_jobs=-1,
                    random_state=SEED),
                "xgboost": XGBRegressor(
                    n_estimators=600, learning_rate=0.05, max_depth=6,
                    subsample=0.9, colsample_bytree=0.9, n_jobs=-1,
                    random_state=SEED),
            }
            # Train on the residual from the seasonal anchor (same time the
            # previous day). This removes per-deployment level shift so the
            # models learn dynamics rather than absolute sensor levels.
            anc_tr, anc_te = y_naive[tr].values, y_naive[te].values
            for mname, m in models.items():
                m.fit(Xtr, ytr.values - anc_tr)
                preds[mname] = anc_te + m.predict(Xte)

            for mname, p in preds.items():
                row = evaluate(mname, yte, p, mae_p)
                row.update(split=split, target=target, horizon=hname,
                           n_train=int(tr.sum()), n_test=int(te.sum()))
                results.append(row)

            if split == "within":
                # save supervised arrays for the LSTM script
                np.savez_compressed(
                    DATA / f"forecast_supervised_{target}_{hname}.npz",
                    Xtr=Xtr.values, ytr=ytr.values,
                    Xte=Xte.values, yte=yte.values,
                    anc_tr=anc_tr, anc_te=anc_te,
                    te_index=Xte.index.astype("int64"),
                    feature_names=np.array(X.columns.tolist()))
                if target == "air_temp_c" and hname == "6h":
                    example = (yte, preds, Xte.index)

    res = pd.DataFrame(results)[
        ["split", "target", "horizon", "model", "n_train", "n_test",
         "MAE", "RMSE", "R2", "skill_vs_persistence_%"]]
    res.to_csv(TAB / "forecast_results.csv", index=False)
    print()
    print(res.round(3).to_string(index=False))

    # Example forecast figure: air temperature, 6 h ahead, last test days
    if example:
        import matplotlib.dates as mdates
        yte, preds, idx = example
        week = idx >= idx.max() - pd.Timedelta("4D")   # last test days
        fig, ax = plt.subplots(figsize=(7.0, 2.6))
        ax.plot(idx[week], yte[week], color="#333333", lw=1.4, label="Observed")
        ax.plot(idx[week], preds["ridge"][week], color="#0072B2", lw=1.1,
                label="Ridge (6 h ahead)")
        ax.plot(idx[week], preds["seasonal_naive_24h"][week], color="#E69F00",
                lw=0.9, ls="--", label="Seasonal naive (24 h)")
        ax.set_ylabel("Air temperature (°C)")
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %d %H:%M"))
        ax.legend(fontsize=7, frameon=False, ncol=3)
        fig.savefig(FIG / "fig4_forecast_example.png", dpi=300,
                    bbox_inches="tight")
        plt.close(fig)
        print(f"\nExample figure -> {FIG/'fig4_forecast_example.png'}")


if __name__ == "__main__":
    main()
