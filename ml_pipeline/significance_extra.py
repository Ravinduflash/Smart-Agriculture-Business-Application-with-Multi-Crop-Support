"""Extra day-block bootstrap intervals cited in the revised camera-ready paper (Nov 2026).

common_subset_eval.py stores only the ridge-minus-LSTM interval. The revised paper
also states, for the 1-h forecasts, whether ridge beats the best naive baseline,
whether XGBoost beats ridge, and whether XGBoost beats the best naive baseline.
This script recomputes those intervals on exactly the same common test timestamps
as common_subset_eval.py (tabular-valid AND LSTM-window-valid), with the same
day-block bootstrap (2,000 resamples). Each comparison uses a fresh
default_rng(SEED), so every comparison sees the same day resamples.
No LSTM is trained: only its valid input windows are needed to define the test set.

Negative CI = the first model has the lower MAE; an interval that excludes zero
is reported as significant.

Output: tables/forecast_significance_extra.csv
"""
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error

from forecasting import (load_grid, build_supervised, make_split, TARGETS,
                         HORIZONS, TAB, SEED)
from lstm_forecasting import build_sequences
from common_subset_eval import tabular_models, day_block_ci

COMPARISONS = [("ridge", "best_naive"), ("xgboost", "ridge"), ("xgboost", "best_naive")]


def main():
    np.random.seed(SEED)
    g = load_grid()
    rows = []
    for split in ["within", "cross"]:
        for target in TARGETS:
            for hname, h in HORIZONS.items():
                X, y, y_naive = build_supervised(g, target, h)
                tr, te = make_split(X.index, split)
                if te.sum() < 100:
                    continue
                anc_tr, anc_te = y_naive[tr].values, y_naive[te].values
                preds = {"persistence": X[te]["y_lag1"].values,
                         "seasonal_naive_24h": anc_te}
                models = tabular_models()
                for mname in ("ridge", "xgboost"):
                    m = models[mname]
                    m.fit(X[tr], y[tr].values - anc_tr)
                    preds[mname] = anc_te + m.predict(X[te])
                tab = pd.DataFrame(preds, index=X.index[te])
                tab["y"] = y[te].values

                # same common test timestamps as common_subset_eval.py
                _, _, _, times = build_sequences(g, target, h)
                _, ste = make_split(times, split)
                common = tab.index.intersection(times[ste])
                tab = tab.loc[common]
                yt = tab["y"].values
                mae = {m: mean_absolute_error(yt, tab[m]) for m in
                       ["persistence", "seasonal_naive_24h", "ridge", "xgboost"]}
                best = min(["persistence", "seasonal_naive_24h"], key=lambda m: mae[m])
                tab["best_naive"] = tab[best]
                mae["best_naive"] = mae[best]
                for a, b in COMPARISONS:
                    rng = np.random.default_rng(SEED)
                    ci, n_days = day_block_ci(yt, tab[a].values, tab[b].values,
                                              common, rng)
                    rows.append({
                        "split": split, "target": target, "horizon": hname,
                        "comparison": f"{a}_minus_{b}", "best_naive": best,
                        "n_test": len(common), "test_days": n_days,
                        "mae_a": mae[a], "mae_b": mae[b],
                        "ci_lo": ci[0], "ci_hi": ci[1],
                        "significant": bool(ci[0] > 0 or ci[1] < 0),
                    })
                    print(f"{split:6s} {target:17s} {hname:3s} {a}-{b}: "
                          f"{mae[a]:.3f} vs {mae[b]:.3f}  CI=[{ci[0]:+.3f}, {ci[1]:+.3f}]")

    out = TAB / "forecast_significance_extra.csv"
    pd.DataFrame(rows).to_csv(out, index=False)
    print("\nSaved", out)


if __name__ == "__main__":
    main()
