/**
 * On-device ML inference via ONNX Runtime Web.
 *
 * Runs the field-trained models exported by the ml_pipeline:
 *  - ridge microclimate forecasters (air temperature & humidity at 1/6/24 h),
 *    which predict the residual from a 24-h seasonal anchor
 *  - an autoencoder sensor-fault detector over 10 channels
 *
 * Feature engineering mirrors ml_pipeline/forecasting.py: readings are
 * aggregated to a 15-minute grid; lags, rolling means, exogenous context and
 * hour-of-day encodings are assembled per public/models/model_spec.json.
 */
import * as ort from 'onnxruntime-web/wasm';
// Vite-resolved URLs for the wasm runtime (works in dev and build; files in
// /public cannot be imported as modules by the dev server)
// @ts-ignore - Vite ?url asset import
import ortWasmUrl from '../assets/ort/ort-wasm-simd-threaded.wasm?url';
// @ts-ignore - Vite ?url asset import
import ortMjsUrl from '../assets/ort/ort-wasm-simd-threaded.mjs?url';
import { collection, addDoc, serverTimestamp } from 'firebase/firestore';
import { db } from '../src/config/firebase';
import { firestoreService, SensorReading } from '../src/services/firestoreService';

ort.env.wasm.wasmPaths = { wasm: ortWasmUrl, mjs: ortMjsUrl };
ort.env.wasm.numThreads = 1; // avoid COOP/COEP requirements on static hosting

const STEP_MIN = 15;
const WINDOW = 96; // 24 h of 15-min buckets
const HORIZON_STEPS: Record<string, number> = { '1h': 4, '6h': 24, '24h': 96 };

export interface ModelSpec {
  grid_minutes: number;
  forecasters: Record<string, {
    target: string;
    horizon: string;
    features: string[];
    n_train: number;
  }>;
  fault_detector: {
    model: string;
    channels: string[];
    preprocess: {
      log1p_channels: string[];
      median: Record<string, number>;
      iqr: Record<string, number>;
    };
    threshold: number;
    n_train: number;
  };
}

export interface ForecastResult {
  target: string;
  horizon: string;
  value: number;
  current: number | null;
}

export interface FaultResult {
  score: number;
  threshold: number;
  isFault: boolean;
  worstChannel: string;
  timestamp: string;
}

export interface OnnxInsights {
  forecasts: ForecastResult[];
  fault: FaultResult | null;
  readingsUsed: number;
  coveragePercent: number;
  latencyMs: number;
  ranAt: string;
  /** Timestamp of the newest reading the models saw. */
  dataThrough: string | null;
  /** Set when no forecast could be produced, explaining why. */
  skipReason: string | null;
}

const sessionCache = new Map<string, ort.InferenceSession>();
let specCache: ModelSpec | null = null;

async function getSpec(): Promise<ModelSpec> {
  if (!specCache) {
    const res = await fetch('/models/model_spec.json');
    if (!res.ok) throw new Error('model_spec.json not found');
    specCache = await res.json();
  }
  return specCache!;
}

async function getSession(file: string): Promise<ort.InferenceSession> {
  let s = sessionCache.get(file);
  if (!s) {
    s = await ort.InferenceSession.create(`/models/${file}`, {
      executionProviders: ['wasm'],
    });
    sessionCache.set(file, s);
  }
  return s;
}

function parseTs(ts: string): Date {
  return new Date(ts.replace(' ', 'T'));
}

const CHANNELS = [
  'air_temp_c', 'humidity_percent', 'water_soil_temp_c', 'air_pressure_hpa',
  'soil_moisture_raw', 'light_level_raw', 'rain_level_raw',
  'co2_ppm', 'nh3_ppm', 'voc_ppm',
] as const;

interface Grid {
  values: Record<string, (number | null)[]>; // per channel, oldest..latest, length WINDOW
  bucketTimes: Date[];
  coveragePercent: number;
}

/** Aggregate 5-min readings onto a contiguous 15-min grid ending at the
 *  latest reading's bucket; gaps are forward-filled. */
function buildGrid(readings: SensorReading[]): Grid | null {
  const asc = [...readings].sort(
    (a, b) => parseTs(a.timestamp).getTime() - parseTs(b.timestamp).getTime());
  if (asc.length === 0) return null;

  const bucketOf = (d: Date) => Math.floor(d.getTime() / (STEP_MIN * 60000));
  const lastBucket = bucketOf(parseTs(asc[asc.length - 1].timestamp));
  const firstBucket = lastBucket - WINDOW + 1;

  const sums: Record<string, number[]> = {};
  const counts: Record<string, number[]> = {};
  for (const c of CHANNELS) {
    sums[c] = new Array(WINDOW).fill(0);
    counts[c] = new Array(WINDOW).fill(0);
  }
  for (const r of asc) {
    const idx = bucketOf(parseTs(r.timestamp)) - firstBucket;
    if (idx < 0 || idx >= WINDOW) continue;
    for (const c of CHANNELS) {
      const v = (r as any)[c];
      if (typeof v === 'number' && isFinite(v)) {
        sums[c][idx] += v;
        counts[c][idx] += 1;
      }
    }
  }

  // Gaps are only bridged up to MAX_FILL buckets (30 min), matching the
  // training pipeline. Longer gaps stay null so a window that stitches
  // together readings from different days is rejected rather than silently
  // producing a physically meaningless forecast.
  const MAX_FILL = 2;
  const values: Record<string, (number | null)[]> = {};
  let filledBuckets = 0;
  for (const c of CHANNELS) {
    const raw: (number | null)[] = new Array(WINDOW).fill(null);
    for (let i = 0; i < WINDOW; i++) {
      if (counts[c][i] > 0) raw[i] = sums[c][i] / counts[c][i];
    }
    const arr = [...raw];
    let run = 0;
    for (let i = 0; i < WINDOW; i++) {
      if (raw[i] !== null) { run = 0; continue; }
      run += 1;
      if (run <= MAX_FILL && i > 0 && arr[i - 1] !== null) arr[i] = arr[i - 1];
    }
    values[c] = arr;
  }
  for (let i = 0; i < WINDOW; i++) {
    if (values['air_temp_c'][i] !== null) filledBuckets += 1;
  }
  const bucketTimes = Array.from({ length: WINDOW }, (_, i) =>
    new Date((firstBucket + i) * STEP_MIN * 60000));
  return { values, bucketTimes, coveragePercent: (filledBuckets / WINDOW) * 100 };
}

/** A forecast is only meaningful if the model's own target channel has no
 *  gaps across the whole 24-h window. */
function isUsable(grid: Grid, target: string): boolean {
  return (grid.values[target] as (number | null)[]).every((v) => v !== null);
}

function mean(a: number[]): number {
  return a.reduce((s, v) => s + v, 0) / a.length;
}

/** Assemble the feature vector for one forecaster from the grid, following
 *  the exact feature name order recorded in model_spec.json. */
function buildFeatures(
  featureNames: string[], target: string, hSteps: number, grid: Grid,
): Float32Array | null {
  const y = grid.values[target] as number[];
  if (y.some((v) => v === null)) return null;
  const t = WINDOW - 1;
  const cur = grid.bucketTimes[t];
  const hour = cur.getHours() + cur.getMinutes() / 60;

  const out = new Float32Array(featureNames.length);
  featureNames.forEach((name, i) => {
    let v: number;
    if (name.startsWith('y_lag')) {
      const lag = parseInt(name.slice(5), 10);
      v = y[t - (lag - 1)];
    } else if (name === 'y_roll1h') v = mean(y.slice(t - 3));
    else if (name === 'y_roll6h') v = mean(y.slice(t - 23));
    else if (name === 'y_roll24h') v = mean(y);
    else if (name === 'sin_hour') v = Math.sin((2 * Math.PI * hour) / 24);
    else if (name === 'cos_hour') v = Math.cos((2 * Math.PI * hour) / 24);
    else if (name === 'anchor') v = y[hSteps - 1];
    else if (name.endsWith('_roll1h')) {
      const ch = name.slice(2, -7);
      v = mean((grid.values[ch] as number[]).slice(t - 3));
    } else {
      const ch = name.slice(2); // x_<channel>
      v = (grid.values[ch] as number[])[t];
    }
    out[i] = v;
  });
  return out;
}

async function runForecaster(
  name: string, spec: ModelSpec, grid: Grid,
): Promise<ForecastResult | null> {
  const f = spec.forecasters[name];
  const hSteps = HORIZON_STEPS[f.horizon];
  const x = buildFeatures(f.features, f.target, hSteps, grid);
  if (!x) return null;
  const session = await getSession(`${name}.onnx`);
  const feeds: Record<string, ort.Tensor> = {
    [session.inputNames[0]]: new ort.Tensor('float32', x, [1, x.length]),
  };
  const res = await session.run(feeds);
  const residual = (res[session.outputNames[0]].data as Float32Array)[0];
  const anchor = x[f.features.indexOf('anchor')];
  const t = WINDOW - 1;
  return {
    target: f.target,
    horizon: f.horizon,
    value: anchor + residual,
    current: (grid.values[f.target] as number[])[t],
  };
}

async function runFaultDetector(
  spec: ModelSpec, latest: SensorReading,
): Promise<FaultResult> {
  const fd = spec.fault_detector;
  const z = new Float32Array(fd.channels.length);
  fd.channels.forEach((c, i) => {
    const raw = (latest as any)[c];
    if (typeof raw !== 'number' || !isFinite(raw)) {
      z[i] = 0; // missing -> clean-data median
      return;
    }
    const x = fd.preprocess.log1p_channels.includes(c)
      ? Math.log1p(Math.max(0, raw)) : raw;
    z[i] = (x - fd.preprocess.median[c]) / fd.preprocess.iqr[c];
  });
  const session = await getSession(fd.model);
  const feeds: Record<string, ort.Tensor> = {
    [session.inputNames[0]]: new ort.Tensor('float32', z, [1, z.length]),
  };
  const res = await session.run(feeds);
  const recon = res[session.outputNames[0]].data as Float32Array;
  let mse = 0, worst = 0, worstIdx = 0;
  for (let i = 0; i < z.length; i++) {
    const e = (recon[i] - z[i]) ** 2;
    mse += e;
    if (e > worst) { worst = e; worstIdx = i; }
  }
  mse /= z.length;
  return {
    score: mse,
    threshold: fd.threshold,
    isFault: mse > fd.threshold,
    worstChannel: fd.channels[worstIdx],
    timestamp: latest.timestamp,
  };
}

/** Fetch recent readings, run all on-device models, persist to Firestore. */
export async function runOnnxInsights(
  cropType: string = 'amaranthus',
): Promise<OnnxInsights> {
  const t0 = performance.now();
  const spec = await getSpec();
  // 24 h of 5-min readings + margin
  const readings = await firestoreService.getLatestSensorReadings(cropType, 320);
  if (readings.length === 0) throw new Error('No sensor readings available');

  const grid = buildGrid(readings);
  const forecasts: ForecastResult[] = [];
  let skipReason: string | null = null;
  if (!grid) {
    skipReason = 'No readings available.';
  } else {
    for (const name of Object.keys(spec.forecasters)) {
      if (!isUsable(grid, spec.forecasters[name].target)) continue;
      const r = await runForecaster(name, spec, grid);
      if (r) forecasts.push(r);
    }
    if (forecasts.length === 0) {
      skipReason =
        `The last 24 h of data has gaps (${Math.round(grid.coveragePercent)}% ` +
        'of 15-minute slots present). Forecasting needs an uninterrupted ' +
        '24-hour window, so no forecast is shown rather than an unreliable one.';
    }
  }
  const fault = await runFaultDetector(spec, readings[0]);
  const latencyMs = performance.now() - t0;

  const insights: OnnxInsights = {
    forecasts,
    fault,
    readingsUsed: readings.length,
    coveragePercent: grid ? Math.round(grid.coveragePercent) : 0,
    latencyMs: Math.round(latencyMs),
    ranAt: new Date().toISOString(),
    dataThrough: readings[0]?.timestamp ?? null,
    skipReason,
  };

  // persist for the dashboard / advisor prompt; non-fatal if rules deny it
  try {
    await addDoc(collection(db, 'mlPredictions'), {
      crop_id: cropType,
      created_at: serverTimestamp(),
      source: 'onnxruntime-web',
      forecasts: forecasts.map((f) => ({
        target: f.target, horizon: f.horizon,
        value: Number(f.value.toFixed(2)),
      })),
      fault: {
        score: Number(fault.score.toFixed(4)),
        is_fault: fault.isFault,
        worst_channel: fault.worstChannel,
        reading_timestamp: fault.timestamp,
      },
      latency_ms: insights.latencyMs,
    });
  } catch (e) {
    console.warn('mlPredictions write skipped:', e);
  }
  return insights;
}
