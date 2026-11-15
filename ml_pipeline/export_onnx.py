"""Export deployment models to ONNX for the Netlify dashboard (onnxruntime-web).

Exports (to ml_pipeline/onnx_models/):
  forecast_ridge_{target}_{horizon}.onnx  - best forecasting model per task,
                                            refit on ALL valid data
  fault_autoencoder.onnx                  - reconstruction-error fault detector,
                                            refit on all clean rows
  model_spec.json                         - feature engineering + scaling
                                            parameters the frontend must apply

Every export is verified against the native model with onnxruntime.
"""
import json
import numpy as np
import pandas as pd
from pathlib import Path
from sklearn.linear_model import Ridge
from skl2onnx import convert_sklearn
from skl2onnx.common.data_types import FloatTensorType
import onnxruntime as ort
import torch

from forecasting import load_grid, build_supervised, HORIZONS, TARGETS
from anomaly_detection import load as load_anom, standardize, AE, fit_ae, CHANNELS, GAS

HERE = Path(__file__).resolve().parent
OUT = HERE / "onnx_models"; OUT.mkdir(exist_ok=True)
SEED = 42


def export_forecasters(spec):
    g = load_grid()
    for target in ["air_temp_c", "humidity_percent"]:   # ridge-winning targets
        for hname, h in HORIZONS.items():
            X, y, y_naive = build_supervised(g, target, h)
            resid = y.values - y_naive.values
            model = Ridge(alpha=1.0).fit(X, resid)

            name = f"forecast_ridge_{target}_{hname}"
            onx = convert_sklearn(
                model, initial_types=[("input", FloatTensorType([None, X.shape[1]]))],
                target_opset=17)
            path = OUT / f"{name}.onnx"
            path.write_bytes(onx.SerializeToString())

            # verify
            sess = ort.InferenceSession(str(path))
            sample = X.values[:64].astype(np.float32)
            got = sess.run(None, {"input": sample})[0].ravel()
            want = model.predict(sample)
            assert np.allclose(got, want, atol=1e-3), f"{name} mismatch"

            spec["forecasters"][name] = {
                "target": target, "horizon": hname,
                "prediction": "anchor + model_output, anchor = value of target "
                              "at the same time of day on the previous day",
                "features": X.columns.tolist(),
                "n_train": int(len(X)),
            }
            print(f"exported {name} ({len(X)} samples)")


def export_autoencoder(spec):
    df, F = load_anom()
    clean = ~df.any_fault & df.source_dataset.isin(
        ["ds3_part1", "ds3_part2", "ds4"])
    Z, med, iqr = standardize(F, clean)
    torch.manual_seed(SEED)
    model = fit_ae(Z[clean])

    # threshold: 99.5th percentile of reconstruction error on clean data
    with torch.no_grad():
        x = torch.tensor(Z[clean].values, dtype=torch.float32)
        err = ((model(x) - x) ** 2).mean(dim=1).numpy()
    thr = float(np.quantile(err, 0.995))

    path = OUT / "fault_autoencoder.onnx"
    dummy = torch.zeros(1, len(CHANNELS))
    torch.onnx.export(model, (dummy,), str(path), input_names=["input"],
                      output_names=["reconstruction"],
                      dynamic_axes={"input": {0: "n"}, "reconstruction": {0: "n"}})

    sess = ort.InferenceSession(str(path))
    sample = Z[clean].values[:64].astype(np.float32)
    got = sess.run(None, {"input": sample})[0]
    with torch.no_grad():
        want = model(torch.tensor(sample)).numpy()
    assert np.allclose(got, want, atol=1e-4), "autoencoder mismatch"

    spec["fault_detector"] = {
        "model": "fault_autoencoder.onnx",
        "channels": CHANNELS,
        "preprocess": {
            "log1p_channels": GAS,
            "median": {c: float(med[c]) for c in CHANNELS},
            "iqr": {c: float(iqr[c]) for c in CHANNELS},
            "note": "z = (log1p(x) if gas else x - median) / iqr; "
                    "missing values -> 0 after scaling",
        },
        "score": "mean squared error between input and reconstruction",
        "threshold": thr,
        "n_train": int(clean.sum()),
    }
    print(f"exported fault_autoencoder (threshold {thr:.4f}, "
          f"{int(clean.sum())} clean rows)")


def main():
    spec = {"grid_minutes": 15, "forecasters": {}}
    export_forecasters(spec)
    export_autoencoder(spec)
    (OUT / "model_spec.json").write_text(json.dumps(spec, indent=2))
    sizes = {p.name: f"{p.stat().st_size/1024:.0f} KB" for p in OUT.iterdir()}
    print("\nArtifacts:", json.dumps(sizes, indent=2))


if __name__ == "__main__":
    main()
