import React, { useContext, useState } from 'react';
import { LanguageContext } from '../contexts/LanguageContext';
import Spinner from './Spinner';
import { IconChip, IconPlay } from '../constants';
import {
  recommendCrops, plantingWindow, estimateHarvest,
  CropSuitability, PlantingWindow, HarvestEstimate, Evidence,
} from '../services/decisionSupportService';
import { CROP_KNOWLEDGE } from '../services/cropKnowledgeBase';

const VERDICT_STYLE: Record<Evidence['verdict'], string> = {
  good: 'text-emerald-700',
  warn: 'text-amber-700',
  bad: 'text-red-700',
};
const VERDICT_ICON: Record<Evidence['verdict'], string> = {
  good: '✓', warn: '!', bad: '✕',
};

const DecisionSupportPanel: React.FC = () => {
  const { t } = useContext(LanguageContext);
  const [isRunning, setIsRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [ranked, setRanked] = useState<CropSuitability[] | null>(null);
  const [basis, setBasis] = useState('');
  const [window, setWindow] = useState<PlantingWindow | null>(null);
  const [harvest, setHarvest] = useState<HarvestEstimate | null>(null);

  const [selectedCrop, setSelectedCrop] = useState('amaranthus');
  const [plantingDate, setPlantingDate] = useState('');

  const handleRun = async () => {
    setIsRunning(true);
    setError(null);
    try {
      const rec = await recommendCrops();
      setRanked(rec.ranked);
      setBasis(rec.basis);
      setWindow(plantingWindow(selectedCrop));
      setHarvest(plantingDate
        ? await estimateHarvest(selectedCrop, new Date(plantingDate))
        : null);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Advisory failed');
    } finally {
      setIsRunning(false);
    }
  };

  return (
    <div className="bg-card p-6 rounded-xl shadow-lg border-2 border-sky-200">
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-3 mb-4">
        <div>
          <h3 className="text-lg font-semibold text-textDark flex items-center">
            <IconChip className="w-5 h-5 mr-2 text-sky-600" />
            {t('advisory.title')}
          </h3>
          <p className="text-sm text-textMedium mt-1">
            {t('advisory.subtitle')}
          </p>
        </div>
      </div>

      <div className="flex flex-wrap items-end gap-3 mb-4">
        <div>
          <label className="block text-xs font-medium text-gray-700 mb-1">{t('advisory.crop')}</label>
          <select
            value={selectedCrop}
            onChange={(e) => setSelectedCrop(e.target.value)}
            className="px-3 py-2 border border-gray-300 rounded-md text-sm text-gray-900"
          >
            {Object.values(CROP_KNOWLEDGE).map((c) => (
              <option key={c.cropId} value={c.cropId}>{c.name}</option>
            ))}
          </select>
        </div>
        <div>
          <label className="block text-xs font-medium text-gray-700 mb-1">
            {t('advisory.plantingDate')}
          </label>
          <input
            type="date"
            value={plantingDate}
            onChange={(e) => setPlantingDate(e.target.value)}
            className="px-3 py-2 border border-gray-300 rounded-md text-sm text-gray-900"
          />
        </div>
        <button
          onClick={handleRun}
          disabled={isRunning}
          className="bg-sky-600 text-white px-4 py-2 rounded-lg hover:bg-sky-700 transition-colors text-sm flex items-center disabled:opacity-50"
        >
          {isRunning ? <Spinner size="sm" color="text-white" /> : (
            <><IconPlay className="w-4 h-4 mr-1" />{t('advisory.run')}</>
          )}
        </button>
      </div>

      {error && (
        <div className="bg-red-50 border border-red-200 text-red-700 text-sm rounded-lg p-3">
          {error}
        </div>
      )}

      {ranked && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
          {/* Crop suitability ranking */}
          <div className="bg-gray-50 rounded-lg p-4">
            <h4 className="font-semibold text-sm mb-2 text-textDark">
              {t('advisory.suitability')}
            </h4>
            {ranked.map((r) => (
              <div key={r.crop.cropId} className="mb-3">
                <div className="flex justify-between items-baseline gap-2">
                  <span className="text-sm font-medium text-textDark truncate">
                    {r.crop.name}
                  </span>
                  <span className="text-sm font-semibold text-sky-700 whitespace-nowrap">
                    {r.score}/100
                  </span>
                </div>
                <div className="h-1.5 bg-gray-200 rounded mt-1 mb-1">
                  <div className="h-1.5 bg-sky-600 rounded"
                       style={{ width: `${r.score}%` }} />
                </div>
                <ul className="text-xs space-y-0.5">
                  {r.evidence.map((e, i) => (
                    <li key={i} className={VERDICT_STYLE[e.verdict]}>
                      {VERDICT_ICON[e.verdict]} {e.detail}
                    </li>
                  ))}
                </ul>
              </div>
            ))}
            <p className="text-xs text-textMedium mt-2">{t('advisory.basis')} {basis}</p>
          </div>

          {/* Planting window */}
          <div className="bg-gray-50 rounded-lg p-4">
            <h4 className="font-semibold text-sm mb-2 text-textDark">
              {t('advisory.plantingPeriod')}
            </h4>
            {window && (
              <div className="text-sm space-y-2">
                <p className={window.currentMonthSuitable
                  ? 'text-emerald-700' : 'text-amber-700'}>
                  {window.currentMonthSuitable
                    ? `✓ ${t('advisory.inWindow')}`
                    : `! ${t('advisory.outOfWindow')}`}
                </p>
                <p className="text-textMedium">{window.rationale}</p>
                <p className="text-sm text-textDark">
                  {`${t('advisory.ifSownToday')} ${window.expectedHarvestIfSownNow}`}
                </p>
                <p className="text-xs text-textMedium">
                  {`${t('advisory.spacing')} ${window.crop.spacing}`}
                </p>
                <p className="text-xs text-textMedium">
                  {`${t('advisory.basalFertilizer')} ${window.crop.basalFertilizer}`}
                </p>
              </div>
            )}
          </div>

          {/* Harvest estimate */}
          <div className="bg-gray-50 rounded-lg p-4">
            <h4 className="font-semibold text-sm mb-2 text-textDark">
              {t('advisory.harvestEstimate')}
            </h4>
            {harvest ? (
              <div className="text-sm space-y-2">
                <div className="h-1.5 bg-gray-200 rounded">
                  <div className="h-1.5 bg-emerald-600 rounded"
                       style={{ width: `${harvest.progressPercent}%` }} />
                </div>
                {harvest.notYetPlanted ? (
                  <p className="text-sm text-amber-700">
                    {t('advisory.futurePlanting')}
                  </p>
                ) : (
                  <p className="text-sm text-textDark">
                    {`${t('advisory.dayOfCycle')} ${harvest.daysElapsed} ${t('advisory.ofCycle')} · ${harvest.daysRemaining} ${t('advisory.daysRemaining')}`}
                  </p>
                )}
                <p className="text-sm text-textDark">
                  {`${t('advisory.harvestWindow')} ${harvest.earliestHarvest} – ${harvest.latestHarvest}`}
                </p>
                <p className="text-xs text-textMedium">{harvest.thermalNote}</p>
                <p className="text-xs text-textMedium">
                  {`${t('advisory.publishedYield')} ${harvest.expectedPerPlantG[0]}–${harvest.expectedPerPlantG[1]} g`}
                </p>
              </div>
            ) : (
              <p className="text-sm text-textMedium">
                {t('advisory.enterDate')}
              </p>
            )}
          </div>
        </div>
      )}

      {ranked && (
        <p className="text-xs text-textMedium mt-4">
          {t('advisory.sources')} {Object.values(CROP_KNOWLEDGE)
            .map((c) => c.source).join(' · ')}
        </p>
      )}
    </div>
  );
};

export default DecisionSupportPanel;
