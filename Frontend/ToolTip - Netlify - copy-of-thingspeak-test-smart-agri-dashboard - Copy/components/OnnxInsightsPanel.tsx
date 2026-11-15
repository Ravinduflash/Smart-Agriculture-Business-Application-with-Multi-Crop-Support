import React, { useContext, useState } from 'react';
import { LanguageContext } from '../contexts/LanguageContext';
import Spinner from './Spinner';
import { IconChip, IconPlay } from '../constants';
import { runOnnxInsights, OnnxInsights, ForecastResult } from '../services/onnxMlService';

const TARGET_LABELS: Record<string, { label: string; unit: string }> = {
  air_temp_c: { label: 'Air Temperature', unit: '°C' },
  humidity_percent: { label: 'Relative Humidity', unit: '%' },
};
const HORIZONS = ['1h', '6h', '24h'];

function cell(forecasts: ForecastResult[], target: string, horizon: string): string {
  const f = forecasts.find((x) => x.target === target && x.horizon === horizon);
  return f ? f.value.toFixed(1) : '—';
}

const OnnxInsightsPanel: React.FC = () => {
  const { t } = useContext(LanguageContext);
  const [isRunning, setIsRunning] = useState(false);
  const [insights, setInsights] = useState<OnnxInsights | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleRun = async () => {
    setIsRunning(true);
    setError(null);
    try {
      // same active crop profile the dashboard reads
      setInsights(await runOnnxInsights('crop_1762085977354'));
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Inference failed');
    } finally {
      setIsRunning(false);
    }
  };

  return (
    <div className="bg-card p-6 rounded-xl shadow-lg border-2 border-emerald-200">
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-3 mb-4">
        <div>
          <h3 className="text-lg font-semibold text-textDark flex items-center">
            <IconChip className="w-5 h-5 mr-2 text-emerald-600" />
            {t('onnx.title')}
          </h3>
          <p className="text-sm text-textMedium mt-1">
            {t('onnx.subtitle')}
          </p>
        </div>
        <button
          onClick={handleRun}
          disabled={isRunning}
          className="bg-emerald-600 text-white px-4 py-2 rounded-lg hover:bg-emerald-700 transition-colors text-sm flex items-center disabled:opacity-50 whitespace-nowrap"
        >
          {isRunning ? <Spinner size="sm" color="text-white" /> : (
            <>
              <IconPlay className="w-4 h-4 mr-1" />
              {t('onnx.run')}
            </>
          )}
        </button>
      </div>

      {error && (
        <div className="bg-red-50 border border-red-200 text-red-700 text-sm rounded-lg p-3">
          {error}
        </div>
      )}

      {insights && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          {/* Microclimate forecasts */}
          <div className="bg-gray-50 rounded-lg p-4">
            <h4 className="font-semibold text-sm mb-2 text-textDark">
              {t('onnx.forecast.title')}
            </h4>
            {insights.forecasts.length === 0 ? (
              <p className="text-sm text-textMedium">
                {insights.skipReason ??
                  'No forecast available for the current data window.'}
              </p>
            ) : (
              <table className="w-full text-sm">
                <thead>
                  <tr className="text-left text-textMedium">
                    <th className="py-1 pr-2">{t('onnx.variable')}</th>
                    <th className="py-1 pr-2">{t('onnx.now')}</th>
                    {HORIZONS.map((h) => (
                      <th key={h} className="py-1 pr-2">+{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {Object.keys(TARGET_LABELS).map((target) => {
                    const cur = insights.forecasts.find((f) => f.target === target)?.current;
                    return (
                      <tr key={target} className="border-t border-gray-200">
                        <td className="py-1 pr-2 font-medium whitespace-nowrap">
                          {TARGET_LABELS[target].label}{' '}
                          <span className="text-textMedium font-normal">
                            ({TARGET_LABELS[target].unit})
                          </span>
                        </td>
                        <td className="py-1 pr-2 whitespace-nowrap">
                          {cur != null ? cur.toFixed(1) : '—'}
                        </td>
                        {HORIZONS.map((h) => (
                          <td key={h} className="py-1 pr-2 text-emerald-700 font-medium">
                            {cell(insights.forecasts, target, h)}
                          </td>
                        ))}
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            )}
          </div>

          {/* Sensor fault check */}
          <div className="bg-gray-50 rounded-lg p-4">
            <h4 className="font-semibold text-sm mb-2 text-textDark">
              {t('onnx.health.title')}
            </h4>
            {insights.fault && (
              <div className="text-sm space-y-1">
                <p>
                  Latest reading ({insights.fault.timestamp}):{' '}
                  {insights.fault.isFault ? (
                    <span className="text-red-600 font-semibold">
                      {`⚠ ${t('onnx.health.fault')} ${insights.fault.worstChannel}`}
                    </span>
                  ) : (
                    <span className="text-emerald-700 font-semibold">
                      {`✓ ${t('onnx.health.ok')}`}
                    </span>
                  )}
                </p>
                <p className="text-textMedium">
                  Reconstruction error {insights.fault.score.toFixed(3)} vs
                  threshold {insights.fault.threshold.toFixed(3)}
                </p>
              </div>
            )}
            <p className="text-xs text-textMedium mt-3">
              Data through {insights.dataThrough ?? 'n/a'} ·{' '}
              {insights.readingsUsed} readings · 24 h coverage{' '}
              {insights.coveragePercent}% · inference {insights.latencyMs} ms ·
              results saved to mlPredictions
            </p>
          </div>
        </div>
      )}
    </div>
  );
};

export default OnnxInsightsPanel;
