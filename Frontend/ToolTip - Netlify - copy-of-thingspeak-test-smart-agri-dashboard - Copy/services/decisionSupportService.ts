/**
 * Knowledge-based decision-support tools.
 *
 * These are deterministic, rule-based advisories that combine published
 * agronomic parameters (cropKnowledgeBase.ts) with the platform's measured
 * sensor history. They are explicitly NOT trained ML models: every output
 * carries the rules and observations that produced it, so a farmer or
 * reviewer can trace the reasoning. Statistical models in this system are
 * limited to the two field-trained ONNX models (see onnxMlService.ts).
 */
import {
  CROP_KNOWLEDGE, CropKnowledge, SEASON_MONTHS, getCrop,
} from './cropKnowledgeBase';
import { firestoreService, SensorReading } from '../src/services/firestoreService';

export interface Evidence {
  label: string;
  detail: string;
  /** 'good' | 'warn' | 'bad' drives the icon/colour in the UI. */
  verdict: 'good' | 'warn' | 'bad';
}

export interface CropSuitability {
  crop: CropKnowledge;
  score: number;              // 0-100
  evidence: Evidence[];
}

export interface PlantingWindow {
  crop: CropKnowledge;
  recommendedMonths: string[];
  currentMonthSuitable: boolean;
  rationale: string;
  expectedHarvestIfSownNow: string;
}

export interface HarvestEstimate {
  crop: CropKnowledge;
  plantingDate: string;
  earliestHarvest: string;
  latestHarvest: string;
  daysElapsed: number;
  daysRemaining: number;
  progressPercent: number;
  /** True when the planting date has not arrived yet. */
  notYetPlanted: boolean;
  thermalNote: string;
  expectedPerPlantG: [number, number];
}

const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July',
  'August', 'September', 'October', 'November', 'December'];

/** Mean of the finite values of one channel across recent readings. */
function channelMean(readings: SensorReading[], key: keyof SensorReading): number | null {
  const vals = readings
    .map((r) => r[key])
    .filter((v): v is number => typeof v === 'number' && isFinite(v));
  if (vals.length === 0) return null;
  return vals.reduce((s, v) => s + v, 0) / vals.length;
}

/**
 * Score a measured value against a crop's optimal band.
 *
 * Inside the band the score is graded rather than a flat 1.0: a value at the
 * band centre scores 1.0 and one at the very edge scores 0.9. Without this,
 * every crop whose band merely contains the site mean ties at 100/100, which
 * tells the farmer nothing when several crops are viable.
 */
function bandScore(value: number, [lo, hi]: [number, number],
                   [tolLo, tolHi]: [number, number]): number {
  if (value >= lo && value <= hi) {
    const mid = (lo + hi) / 2;
    const halfWidth = (hi - lo) / 2 || 1;
    return 1 - 0.1 * (Math.abs(value - mid) / halfWidth);
  }
  if (value < lo) {
    if (value <= tolLo) return 0;
    return 0.9 * ((value - tolLo) / (lo - tolLo));
  }
  if (value >= tolHi) return 0;
  return 0.9 * ((tolHi - value) / (tolHi - hi));
}

/**
 * Rank the known crops against the site's recently measured conditions.
 * Scoring weights temperature and humidity, which the platform measures
 * directly and continuously.
 */
export async function recommendCrops(
  cropIdForReadings = 'crop_1762085977354', sampleSize = 288,
): Promise<{ ranked: CropSuitability[]; basis: string }> {
  const readings = await firestoreService.getLatestSensorReadings(
    cropIdForReadings, sampleSize);
  const temp = channelMean(readings, 'air_temp_c');
  const hum = channelMean(readings, 'humidity_percent');

  const basis = readings.length
    ? `${readings.length} readings, latest ${readings[0].timestamp}` +
      (temp != null ? `; mean air temp ${temp.toFixed(1)} °C` : '') +
      (hum != null ? `, mean humidity ${hum.toFixed(0)}%` : '')
    : 'No sensor readings available — showing agronomic defaults only.';

  const ranked = Object.values(CROP_KNOWLEDGE).map((crop) => {
    const evidence: Evidence[] = [];
    const parts: number[] = [];

    const inBand = (v: number, [lo, hi]: [number, number]) => v >= lo && v <= hi;

    if (temp != null) {
      const s = bandScore(temp, crop.tempOptimal, crop.tempTolerated);
      parts.push(s);
      const ok = inBand(temp, crop.tempOptimal);
      evidence.push({
        label: 'Air temperature',
        detail: `Site mean ${temp.toFixed(1)} °C vs optimal ` +
          `${crop.tempOptimal[0]}-${crop.tempOptimal[1]} °C` +
          (ok ? '' : ' (outside band)'),
        verdict: ok ? 'good' : s > 0.4 ? 'warn' : 'bad',
      });
    }
    if (hum != null) {
      const s = bandScore(hum, crop.humidityOptimal, [30, 100]);
      parts.push(s);
      const ok = inBand(hum, crop.humidityOptimal);
      evidence.push({
        label: 'Relative humidity',
        detail: `Site mean ${hum.toFixed(0)}% vs preferred ` +
          `${crop.humidityOptimal[0]}-${crop.humidityOptimal[1]}%` +
          (ok ? '' : ' (outside band)'),
        verdict: ok ? 'good' : s > 0.4 ? 'warn' : 'bad',
      });
    }

    const month = new Date().getMonth() + 1;
    const inSeason = crop.plantingMonths.includes(month);
    parts.push(inSeason ? 1 : 0.5);
    evidence.push({
      label: 'Planting season',
      detail: inSeason
        ? `${MONTHS[month - 1]} falls in the recommended sowing window`
        : `${MONTHS[month - 1]} is outside the preferred sowing window`,
      verdict: inSeason ? 'good' : 'warn',
    });

    const score = parts.length
      ? Math.round((parts.reduce((s, v) => s + v, 0) / parts.length) * 100)
      : 0;
    return { crop, score, evidence };
  });

  ranked.sort((a, b) => b.score - a.score);
  return { ranked, basis };
}

/** Recommended sowing months and what sowing today would imply. */
export function plantingWindow(cropId: string, from = new Date()): PlantingWindow | null {
  const crop = getCrop(cropId);
  if (!crop) return null;
  const month = from.getMonth() + 1;
  const recommendedMonths = crop.plantingMonths.map((m) => MONTHS[m - 1]);
  const currentMonthSuitable = crop.plantingMonths.includes(month);

  const seasonNames = crop.seasons
    .filter((s) => s !== 'Year-round')
    .map((s) => `${s} (${SEASON_MONTHS[s as 'Maha' | 'Yala']
      .map((m) => MONTHS[m - 1].slice(0, 3)).join(', ')})`);

  const early = new Date(from);
  early.setDate(early.getDate() + crop.daysToHarvest[0]);
  const late = new Date(from);
  late.setDate(late.getDate() + crop.daysToHarvest[1]);

  return {
    crop,
    recommendedMonths,
    currentMonthSuitable,
    rationale: crop.seasons.includes('Year-round')
      ? `${crop.name} can be sown year-round in the Wet Zone; ` +
        (seasonNames.length ? `most reliable in ${seasonNames.join(' and ')}.` : '')
      : `Preferred seasons: ${seasonNames.join(' and ')}.`,
    expectedHarvestIfSownNow:
      `${early.toDateString()} – ${late.toDateString()} ` +
      `(${crop.daysToHarvest[0]}–${crop.daysToHarvest[1]} days after sowing)`,
  };
}

/**
 * Harvest-time estimate from the recorded planting date, adjusted by measured
 * mean temperature: development slows below the crop's optimal band.
 */
export async function estimateHarvest(
  cropId: string, plantingDate: Date,
  cropIdForReadings = 'crop_1762085977354',
): Promise<HarvestEstimate | null> {
  const crop = getCrop(cropId);
  if (!crop) return null;

  const readings = await firestoreService.getLatestSensorReadings(
    cropIdForReadings, 288);
  const temp = channelMean(readings, 'air_temp_c');

  // Below the optimal band development slows roughly proportionally; above it
  // the crop is heat-stressed but not faster. Bounded to +-20% so the estimate
  // never departs far from the published range.
  let factor = 1;
  let thermalNote = 'No recent temperature data; using published duration.';
  if (temp != null) {
    const [lo, hi] = crop.tempOptimal;
    if (temp < lo) {
      factor = Math.min(1.2, 1 + (lo - temp) / 40);
      thermalNote = `Mean ${temp.toFixed(1)} °C is below the optimal ` +
        `${lo}-${hi} °C band; maturity extended ~${Math.round((factor - 1) * 100)}%.`;
    } else if (temp > hi) {
      factor = 1;
      thermalNote = `Mean ${temp.toFixed(1)} °C exceeds the optimal ` +
        `${lo}-${hi} °C band; heat stress may reduce quality.`;
    } else {
      thermalNote = `Mean ${temp.toFixed(1)} °C sits within the optimal ` +
        `${lo}-${hi} °C band.`;
    }
  }

  const now = new Date();
  const rawElapsed = Math.floor(
    (now.getTime() - plantingDate.getTime()) / 86400000);
  const notYetPlanted = rawElapsed < 0;
  const daysElapsed = Math.max(0, rawElapsed);
  const early = new Date(plantingDate);
  early.setDate(early.getDate() + Math.round(crop.daysToHarvest[0] * factor));
  const late = new Date(plantingDate);
  late.setDate(late.getDate() + Math.round(crop.daysToHarvest[1] * factor));

  const target = Math.round(crop.daysToHarvest[1] * factor);
  return {
    crop,
    plantingDate: plantingDate.toDateString(),
    earliestHarvest: early.toDateString(),
    latestHarvest: late.toDateString(),
    daysElapsed,
    daysRemaining: Math.max(0, target - daysElapsed),
    progressPercent: notYetPlanted
      ? 0 : Math.min(100, Math.round((daysElapsed / target) * 100)),
    notYetPlanted,
    thermalNote,
    expectedPerPlantG: crop.perPlantYield,
  };
}
