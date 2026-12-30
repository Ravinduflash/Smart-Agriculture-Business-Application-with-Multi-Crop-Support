"""LSTM forecasting comparison for the SAS paper.

Same task formulation as forecasting.py (residual from the 24 h seasonal
anchor, within/cross splits), but the input is a true sequence: the last 24 h
(96 steps x channels) of standardized sensor data + hour-of-day encodings.
Appends rows (model='lstm') to tables/forecast_results.csv.
"""
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from pathlib import Path
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

from forecasting import (load_grid, make_split, EXOG, TARGETS, HORIZONS,
                         TAB, SEED)

HERE = Path(__file__).resolve().parent
LOOKBACK = 96          # 24 h at 15 min
DEVICE = "cpu"
torch.manual_seed(SEED)
np.random.seed(SEED)


def build_sequences(g: pd.DataFrame, target: str, h: int):
    """Return X_seq [n, LOOKBACK, C], y, anchor, and sample timestamps."""
    hour = g.index.hour + g.index.minute / 60
    feats = g[EXOG].copy()
    feats["sin_hour"] = np.sin(2 * np.pi * hour / 24)
    feats["cos_hour"] = np.cos(2 * np.pi * hour / 24)
    F = feats.values.astype(np.float32)
    yv = g[target].values.astype(np.float32)
    n = len(g)

    idx = []
    for t in range(LOOKBACK - 1, n - h):
        a = t - (96 - h)
        if a < 0:
            continue
        idx.append((t, a))
    idx = np.array(idx)
    t_arr, a_arr = idx[:, 0], idx[:, 1]

    # validity: finite window, finite target and anchor
    finite_row = np.isfinite(F).all(axis=1)
    cum = np.concatenate([[0], np.cumsum(finite_row)])
    win_ok = (cum[t_arr + 1] - cum[t_arr + 1 - LOOKBACK]) == LOOKBACK
    ok = win_ok & np.isfinite(yv[t_arr + h]) & np.isfinite(yv[a_arr])
    t_arr, a_arr = t_arr[ok], a_arr[ok]

    X = np.stack([F[t + 1 - LOOKBACK:t + 1] for t in t_arr])
    y = yv[t_arr + h]
    anchor = yv[a_arr]
    times = g.index[t_arr]
    return X, y, anchor, times


class LSTMReg(nn.Module):
    def __init__(self, n_ch, hidden=64):
        super().__init__()
        self.lstm = nn.LSTM(n_ch, hidden, batch_first=True)
        self.head = nn.Sequential(nn.Linear(hidden, 32), nn.ReLU(),
                                  nn.Linear(32, 1))

    def forward(self, x):
        out, _ = self.lstm(x)
        return self.head(out[:, -1]).squeeze(-1)


def train_eval(Xtr, rtr, Xte, scale):
    n_val = max(64, int(len(Xtr) * 0.1))
    Xva, rva = Xtr[-n_val:], rtr[-n_val:]
    Xtr, rtr = Xtr[:-n_val], rtr[:-n_val]

    model = LSTMReg(Xtr.shape[2]).to(DEVICE)
    opt = torch.optim.Adam(model.parameters(), lr=1e-3)
    lossf = nn.SmoothL1Loss()
    Xtr_t = torch.tensor(Xtr); rtr_t = torch.tensor(rtr / scale)
    Xva_t = torch.tensor(Xva); rva_t = torch.tensor(rva / scale)

    best, best_state, patience = np.inf, None, 0
    for epoch in range(60):
        model.train()
        perm = torch.randperm(len(Xtr_t))
        for i in range(0, len(perm), 256):
            b = perm[i:i + 256]
            opt.zero_grad()
            loss = lossf(model(Xtr_t[b]), rtr_t[b])
            loss.backward()
            opt.step()
        model.eval()
        with torch.no_grad():
            vl = lossf(model(Xva_t), rva_t).item()
        if vl < best - 1e-5:
            # copy: state_dict() returns views of the live weights, which the
            # optimizer keeps updating, so an uncopied "best" is the last epoch
            best_state = {k: v.detach().clone()
                          for k, v in model.state_dict().items()}
            best, patience = vl, 0
        else:
            patience += 1
            if patience >= 6:
                break
    model.load_state_dict(best_state)
    model.eval()
    with torch.no_grad():
        pred = model(torch.tensor(Xte)).numpy() * scale
    return pred, epoch + 1


def main():
    g = load_grid()
    results = []
    for split in ["within", "cross"]:
        for target in TARGETS:
            for hname, h in HORIZONS.items():
                X, y, anchor, times = build_sequences(g, target, h)
                tr, te = make_split(times, split)
                if te.sum() < 100:
                    continue
                # standardize channels with train stats
                mu = X[tr].reshape(-1, X.shape[2]).mean(0)
                sd = X[tr].reshape(-1, X.shape[2]).std(0) + 1e-6
                Xs = (X - mu) / sd
                r = y - anchor                      # residual target
                scale = float(np.std(r[tr]) + 1e-6)

                pred_r, n_ep = train_eval(Xs[tr], r[tr], Xs[te], scale)
                pred = anchor[te] + pred_r

                # persistence = current value at prediction time
                persist = g[target].reindex(times[te]).values
                mae_p = mean_absolute_error(y[te], persist)
                mae = mean_absolute_error(y[te], pred)
                results.append({
                    "split": split, "target": target, "horizon": hname,
                    "model": "lstm", "n_train": int(tr.sum()),
                    "n_test": int(te.sum()), "MAE": mae,
                    "RMSE": float(np.sqrt(mean_squared_error(y[te], pred))),
                    "R2": r2_score(y[te], pred),
                    "skill_vs_persistence_%": (1 - mae / mae_p) * 100,
                })
                print(f"{split} {target} {hname}: MAE={mae:.3f} "
                      f"(persist {mae_p:.3f}), epochs={n_ep}")

    new = pd.DataFrame(results)
    res = pd.read_csv(TAB / "forecast_results.csv")
    res = res[res.model != "lstm"]
    res = pd.concat([res, new], ignore_index=True)
    res = res.sort_values(["split", "target", "horizon", "model"])
    res.to_csv(TAB / "forecast_results.csv", index=False)
    print("\nUpdated", TAB / "forecast_results.csv")


if __name__ == "__main__":
    main()
