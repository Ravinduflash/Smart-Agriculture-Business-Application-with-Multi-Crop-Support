"""Like-for-like forecasting comparison for the camera-ready paper.

The original tables scored the LSTM on fewer test samples than the tabular
models (it needs a fully finite 24 h window of every channel). Here every
model and baseline is scored on the SAME test timestamps: the intersection
of the tabular-valid and LSTM-valid test sets. Training is unchanged.

Adds, per split/target/horizon:
  * MAE, RMSE, R^2 for persistence, seasonal-naive, ridge, RF, XGBoost, LSTM
  * skill vs persistence AND vs the stronger of the two baselines
  * 95% day-block bootstrap CI of MAE(ridge) - MAE(LSTM)

Output: tables/forecast_results_common.csv
"""
import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from xgboost import XGBRegressor
import torch

from forecasting import (load_grid, build_supervised, make_split, TARGETS,
                         HORIZONS, TAB, SEED)
from lstm_forecasting import build_sequences, train_eval

N_BOOT = 2000


def tabular_models():
    return {
        "ridge": Ridge(alpha=1.0),
        "random_forest": RandomForestRegressor(
            n_estimators=300, min_samples_leaf=2, n_jobs=-1, random_state=SEED),
        "xgboost": XGBRegressor(
            n_estimators=600, learning_rate=0.05, max_depth=6, subsample=0.9,
            colsample_bytree=0.9, n_jobs=-1, random_state=SEED),
    }


def day_block_ci(y, p_a, p_b, times, rng):
    """95% CI of MAE(a) - MAE(b), resampling whole test days."""
    days = pd.DatetimeIndex(times).normalize()
    uniq = days.unique()
    groups = [np.flatnonzero(days == d) for d in uniq]
    ea, eb = np.abs(y - p_a), np.abs(y - p_b)
    diffs = []
    for _ in range(N_BOOT):
        pick = rng.integers(0, len(groups), len(groups))
        ix = np.concatenate([groups[i] for i in pick])
        diffs.append(ea[ix].mean() - eb[ix].mean())
    return np.percentile(diffs, [2.5, 97.5]), len(uniq)


def main():
    torch.manual_seed(SEED); np.random.seed(SEED)
    rng = np.random.default_rng(SEED)
    g = load_grid()
    rows = []
    for split in ["within", "cross"]:
        for target in TARGETS:
            for hname, h in HORIZONS.items():
                # --- tabular models (unchanged training) ---
                X, y, y_naive = build_supervised(g, target, h)
                tr, te = make_split(X.index, split)
                if te.sum() < 100:
                    continue
                anc_tr, anc_te = y_naive[tr].values, y_naive[te].values
                preds = {"persistence": X[te]["y_lag1"].values,
                         "seasonal_naive_24h": anc_te}
                for mname, m in tabular_models().items():
                    m.fit(X[tr], y[tr].values - anc_tr)
                    preds[mname] = anc_te + m.predict(X[te])
                tab = pd.DataFrame(preds, index=X.index[te])
                tab["y"] = y[te].values

                # --- LSTM (unchanged training) ---
                Xs_, ys_, anc_s, times = build_sequences(g, target, h)
                str_, ste = make_split(times, split)
                mu = Xs_[str_].reshape(-1, Xs_.shape[2]).mean(0)
                sd = Xs_[str_].reshape(-1, Xs_.shape[2]).std(0) + 1e-6
                Xn = (Xs_ - mu) / sd
                r = ys_ - anc_s
                scale = float(np.std(r[str_]) + 1e-6)
                pred_r, _ = train_eval(Xn[str_], r[str_], Xn[ste], scale)
                lstm = pd.Series(anc_s[ste] + pred_r, index=times[ste])

                # --- common test timestamps ---
                common = tab.index.intersection(lstm.index)
                tab = tab.loc[common]
                tab["lstm"] = lstm.loc[common].values
                yt = tab["y"].values
                maes = {m: mean_absolute_error(yt, tab[m]) for m in
                        ["persistence", "seasonal_naive_24h", "ridge",
                         "random_forest", "xgboost", "lstm"]}
                best_base = min(maes["persistence"], maes["seasonal_naive_24h"])
                ci, n_days = day_block_ci(yt, tab["ridge"].values,
                                          tab["lstm"].values, common, rng)
                for m, mae in maes.items():
                    rows.append({
                        "split": split, "target": target, "horizon": hname,
                        "model": m, "n_test": len(common), "test_days": n_days,
                        "MAE": mae,
                        "RMSE": float(np.sqrt(mean_squared_error(yt, tab[m]))),
                        "R2": r2_score(yt, tab[m]),
                        "skill_vs_persistence_%": (1 - mae / maes["persistence"]) * 100,
                        "skill_vs_best_baseline_%": (1 - mae / best_base) * 100,
                        "ridge_minus_lstm_ci_lo": ci[0],
                        "ridge_minus_lstm_ci_hi": ci[1],
                    })
                print(f"{split} {target} {hname}: n={len(common)} "
                      f"ridge={maes['ridge']:.3f} lstm={maes['lstm']:.3f} "
                      f"diff CI=[{ci[0]:.3f}, {ci[1]:.3f}]")

    res = pd.DataFrame(rows)
    res.to_csv(TAB / "forecast_results_common.csv", index=False)
    print("\nSaved", TAB / "forecast_results_common.csv")


if __name__ == "__main__":
    main()
