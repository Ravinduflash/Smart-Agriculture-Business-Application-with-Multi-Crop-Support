/**
 * Agronomic knowledge base for the decision-support models.
 *
 * Every value is transcribed from published Sri Lankan cultivation guidance
 * (HORDI / Department of Agriculture crop guides and the compiled cultivation
 * references in /crops). These are documented agronomic parameters, NOT
 * learned model outputs — the tools built on them are deterministic,
 * rule-based advisories whose reasoning can be traced back to a source.
 */

export type Season = 'Maha' | 'Yala' | 'Year-round';

export interface CropKnowledge {
  cropId: string;
  name: string;
  scientificName: string;
  localName: string;
  /** Optimal mean air temperature band (°C). */
  tempOptimal: [number, number];
  /** Absolute tolerance band before growth is impaired (°C). */
  tempTolerated: [number, number];
  /** Preferred soil pH band. */
  phOptimal: [number, number];
  /** Days after sowing to first harvest. */
  daysToHarvest: [number, number];
  /** Relative humidity band favouring healthy growth (%). */
  humidityOptimal: [number, number];
  /** Preferred sowing seasons in the Sri Lankan calendar. */
  seasons: Season[];
  /** Best months to sow (1 = January). */
  plantingMonths: number[];
  /** Expected marketable leaf yield (t/ha). */
  yieldRange: [number, number];
  /** Typical per-plant fresh weight at harvest (g). */
  perPlantYield: [number, number];
  basalFertilizer: string;
  spacing: string;
  notes: string;
  source: string;
}

export const CROP_KNOWLEDGE: Record<string, CropKnowledge> = {
  amaranthus: {
    cropId: 'amaranthus',
    name: 'Amaranthus',
    scientificName: 'Amaranthus spp.',
    localName: 'Thampala / Koora',
    tempOptimal: [21, 30],
    tempTolerated: [18, 35],
    phOptimal: [5.5, 7.5],
    daysToHarvest: [35, 40],
    humidityOptimal: [60, 80],
    seasons: ['Year-round', 'Maha'],
    plantingMonths: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12],
    yieldRange: [8, 15],
    perPlantYield: [80, 160],
    basalFertilizer: 'Urea 85 kg/ha, TSP 130 kg/ha, MOP 100 kg/ha at planting',
    spacing: 'Broadcast 2-5 g/m²; sowing depth 0.5-1 cm',
    notes:
      'C4 species with high heat and drought tolerance; grows island-wide up ' +
      'to 2000 m. Tolerates acidic to slightly alkaline soils. Requires full ' +
      'sun. Maha season (Oct-Jan) is most reliable in the Dry Zone.',
    source: 'HORDI Thampala guidance; Sri Lankan Amaranthus cultivation guide',
  },
  kangkong: {
    cropId: 'kangkong',
    name: 'Kangkong (Water Spinach)',
    scientificName: 'Ipomoea aquatica',
    localName: 'Kankun',
    tempOptimal: [25, 30],
    tempTolerated: [20, 35],
    phOptimal: [5.0, 7.0],
    daysToHarvest: [20, 25],
    humidityOptimal: [65, 90],
    seasons: ['Yala', 'Year-round'],
    plantingMonths: [4, 5, 6, 7, 8, 9],
    yieldRange: [10, 20],
    perPlantYield: [60, 120],
    basalFertilizer:
      'Organic matter incorporated before sowing; top-dress N after each cut',
    spacing:
      'Row spacing promoting air circulation; avoid dense stands to limit ' +
      'leaf wetness',
    notes:
      "'LIAO 9' is early-maturing and late-flowering, giving a long harvest " +
      'window. Heat-loving semi-aquatic plant; performs best in the dry ' +
      'season with good drainage. Seed standard: min. 85% germination.',
    source: "HORDI Kangkong guidance; 'LIAO 9' cultivation guide",
  },
};

/** Sri Lankan cultivation seasons (approximate month spans). */
export const SEASON_MONTHS: Record<Exclude<Season, 'Year-round'>, number[]> = {
  Maha: [10, 11, 12, 1],
  Yala: [5, 6, 7],
};

export function getCrop(cropId: string): CropKnowledge | null {
  const key = cropId.toLowerCase();
  if (CROP_KNOWLEDGE[key]) return CROP_KNOWLEDGE[key];
  return (
    Object.values(CROP_KNOWLEDGE).find((c) =>
      key.includes(c.cropId) || c.name.toLowerCase().includes(key),
    ) ?? null
  );
}
