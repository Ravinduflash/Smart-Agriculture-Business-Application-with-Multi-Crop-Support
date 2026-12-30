
import React, { useState, useEffect, useContext } from 'react';
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip as RechartsTooltip, Legend, LineChart, Line } from 'recharts';
import { AnalyticsMetric, MonthlyReportData } from '../types';
import { IconLeaf, SHOW_UNFINISHED_FEATURES } from '../constants';
import ChartCard from '../components/ChartCard';
import DashboardCard from '../components/DashboardCard';
import { generateDataInsights } from '../services/geminiService';
import Spinner from '../components/Spinner';
import GeminiResponseDisplay from '../components/GeminiResponseDisplay';
import { LanguageContext } from '../contexts/LanguageContext';
import { useTooltipContent } from '../hooks/useTooltipContent';
import { firestoreService } from '../src/services/firestoreService';

export default function AnalyticsPage(): JSX.Element {
  const { currentLanguage, t } = useContext(LanguageContext);
  const { getAnalyticsTooltip } = useTooltipContent();
  const [metrics, setMetrics] = useState<AnalyticsMetric[]>([]);
  const [monthlyYield, setMonthlyYield] = useState<MonthlyReportData[]>([]);
  const [soilMoisture, setSoilMoisture] = useState<MonthlyReportData[]>([]);
  const [pestIncidence, setPestIncidence] = useState<MonthlyReportData[]>([]);
  const [insights, setInsights] = useState<string | null>(null);
  const [isLoadingInsights, setIsLoadingInsights] = useState(false);

  useEffect(() => {
    // Only recorded data is shown. These calls return 0 or an empty list when nothing
    // is recorded or Firestore cannot be reached, and the page then says "No Data".
    const loadData = async () => {
      const [{ totalYieldKg }, yieldByCycle, moistureByDay, pestLossByCycle] = await Promise.all([
        firestoreService.getTotalYieldFromHarvestCycles(),
        firestoreService.getHarvestCyclesYieldData(),
        firestoreService.getSoilMoistureTrendsByCycle(),
        firestoreService.getPestLossDataByCycle(),
      ]);
      setMetrics([{
        key: 'analytics.metric.totalYieldYTD',
        label: 'Total Yield (YTD)',
        value: totalYieldKg.toFixed(1),
        unit: 'kg',
        status: totalYieldKg > 0 ? undefined : 'No Data',
        icon: React.createElement(IconLeaf, { className: 'w-6 h-6' }),
      }]);
      setMonthlyYield(yieldByCycle);
      setSoilMoisture(moistureByDay);
      setPestIncidence(pestLossByCycle);
    };

    loadData().catch(error => console.error('Error loading analytics data:', error));
  }, []);

  const handleGenerateInsights = async () => {
    setIsLoadingInsights(true);
    const fetchedInsights = await generateDataInsights({
      yieldData: monthlyYield,
      moistureData: soilMoisture,
      pestData: pestIncidence.map(p => ({month: p.name, incidenceRate: p.value}))
    }, currentLanguage, t);
    setInsights(fetchedInsights);
    setIsLoadingInsights(false);
  };

  const hasData = monthlyYield.length > 0 || soilMoisture.length > 0 || pestIncidence.length > 0;
  const noData = (
    <div className="h-full flex items-center justify-center text-sm text-textMedium">{t('analytics.status.nodata')}</div>
  );

  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-semibold text-textDark">{t('analytics.pageTitle')}</h2>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 sm:gap-6">
        {metrics.map((metric) => (
          <DashboardCard
            key={metric.key}
            title={t(metric.key)}
            value={metric.value}
            unit={metric.unit ? (metric.unit === 'tons' ? t('analytics.units.tons') : metric.unit === 'kg' ? 'kg' : metric.unit) : undefined}
            status={metric.status ? t(`analytics.status.${metric.status.toLowerCase().replace(/ /g, '')}`) : undefined}
            icon={metric.icon}
            tooltipContent={getAnalyticsTooltip('metrics_cards')}
          />
        ))}
      </div>
      
      <div className="bg-card p-6 rounded-xl shadow-lg relative group">
        <div className="absolute top-4 right-4 z-10">
          <div className="w-4 h-4 bg-gray-300 rounded-full flex items-center justify-center text-xs font-bold cursor-help hover:bg-gray-400 transition-colors">
            ?
          </div>
          <div className="absolute right-0 top-6 w-64 bg-gray-800 text-white text-xs rounded-lg p-2 opacity-0 group-hover:opacity-100 transition-opacity duration-300 pointer-events-none z-20">
            {getAnalyticsTooltip('ai_data_analyst')}
          </div>
        </div>
        <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center mb-4">
          <h3 className="text-lg font-semibold text-textDark mb-2 sm:mb-0">{t('analytics.intelligenceDataAnalyst.title')}</h3>
          <button
            onClick={handleGenerateInsights}
            disabled={isLoadingInsights || !hasData}
            className="bg-primary text-white px-4 py-2 rounded-lg shadow hover:bg-primary-dark transition-colors disabled:opacity-50 flex items-center justify-center self-start sm:self-center"
          >
            {isLoadingInsights ? <Spinner size="sm" color="text-white" /> : t('analytics.intelligenceDataAnalyst.button')}
          </button>
        </div>
        {isLoadingInsights && <Spinner />}
        {!isLoadingInsights && insights && <GeminiResponseDisplay response={insights} />}
         {!isLoadingInsights && !insights && <p className="text-sm text-textMedium">{t('analytics.intelligenceDataAnalyst.initialMessage')}</p>}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 sm:gap-6">
        <ChartCard 
          title={monthlyYield.length > 0 && monthlyYield[0].name.includes('Cycle') ? t('analytics.harvestCycles.title') : t('analytics.monthlyYield.title')}
          subtitle={monthlyYield.length > 0 && monthlyYield[0].name.includes('Cycle') ? t('analytics.harvestCycles.subtitle') : t('analytics.monthlyYield.subtitle')}
          tooltipContent={getAnalyticsTooltip('monthly_yield')}
        >
          {monthlyYield.length > 0 ? (
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={monthlyYield} margin={{ top: 5, right: 20, left: -10, bottom: 5 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e0e0e0" />
              <XAxis dataKey="name" tick={{ fill: '#6B7280', fontSize: 12 }} />
              <YAxis tick={{ fill: '#6B7280', fontSize: 12 }} unit={monthlyYield.length > 0 && monthlyYield[0].name.includes('Cycle') ? ' kg' : ` ${t('analytics.units.tons')}`} />
              <RechartsTooltip contentStyle={{ backgroundColor: 'white', border: '1px solid #ccc', borderRadius: '4px' }} />
              <Legend wrapperStyle={{ fontSize: '12px' }} />
              <Bar dataKey="value" name={t('analytics.monthlyYield.legend')} fill="#10B981" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
          ) : noData}
        </ChartCard>

        <ChartCard 
          title={soilMoisture.length > 0 && soilMoisture[0].name.includes('Aug') ? t('analytics.soilMoistureCycle.title') : t('analytics.soilMoisture.title')}
          subtitle={soilMoisture.length > 0 && soilMoisture[0].name.includes('Aug') ? t('analytics.soilMoistureCycle.subtitle') : t('analytics.soilMoisture.subtitle')}
          tooltipContent={getAnalyticsTooltip('soil_moisture_trends')}
        >
          {soilMoisture.length > 0 ? (
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={soilMoisture} margin={{ top: 5, right: 20, left: -10, bottom: 5 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e0e0e0" />
              <XAxis dataKey="name" tick={{ fill: '#6B7280', fontSize: 12 }} />
              <YAxis tick={{ fill: '#6B7280', fontSize: 12 }} unit={soilMoisture.length > 0 && soilMoisture[0].name.includes('Aug') ? '' : '%'} />
              <RechartsTooltip contentStyle={{ backgroundColor: 'white', border: '1px solid #ccc', borderRadius: '4px' }} />
              <Legend wrapperStyle={{ fontSize: '12px' }} />
              <Line type="monotone" dataKey="value" name={soilMoisture.length > 0 && soilMoisture[0].name.includes('Aug') ? t('analytics.soilMoistureCycle.legend') : t('analytics.soilMoisture.legend')} stroke="#3B82F6" strokeWidth={2} />
            </LineChart>
          </ResponsiveContainer>
          ) : noData}
        </ChartCard>
        
        <ChartCard 
          title={pestIncidence.length > 0 && pestIncidence[0].name.includes('Cycle') ? t('analytics.pestLossCycle.title') : t('analytics.pestIncidence.title')}
          subtitle={pestIncidence.length > 0 && pestIncidence[0].name.includes('Cycle') ? t('analytics.pestLossCycle.subtitle') : t('analytics.pestIncidence.subtitle')}
          className="lg:col-span-2"
          tooltipContent={getAnalyticsTooltip('pest_incidence')}
        >
            {pestIncidence.length > 0 ? (
            <ResponsiveContainer width="100%" height="100%">
                <LineChart data={pestIncidence} margin={{ top: 5, right: 20, left: -10, bottom: 5 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e0e0e0" />
                    <XAxis dataKey="name" tick={{ fill: '#6B7280', fontSize: 12 }} />
                    <YAxis tick={{ fill: '#6B7280', fontSize: 12 }} unit="%" />
                    <RechartsTooltip contentStyle={{ backgroundColor: 'white', border: '1px solid #ccc', borderRadius: '4px' }} />
                    <Legend wrapperStyle={{ fontSize: '12px' }} />
                    <Line type="monotone" dataKey="value" name={pestIncidence.length > 0 && pestIncidence[0].name.includes('Cycle') ? t('analytics.pestLossCycle.legend') : t('analytics.pestIncidence.legend')} stroke="#EF4444" strokeWidth={2} />
                </LineChart>
            </ResponsiveContainer>
            ) : noData}
        </ChartCard>
      </div>

      {SHOW_UNFINISHED_FEATURES && (
      <div className="bg-card p-6 rounded-xl shadow-lg text-center">
        <h3 className="text-lg font-semibold text-textDark mb-4">{t('analytics.downloadReports.title')}</h3>
        <div className="space-x-0 space-y-2 sm:space-x-3 sm:space-y-0">
          <button className="bg-gray-200 text-gray-700 px-4 py-2 rounded-lg hover:bg-gray-300 transition-colors w-full sm:w-auto">{t('analytics.downloadReports.monthlyPdf')}</button>
          <button className="bg-gray-200 text-gray-700 px-4 py-2 rounded-lg hover:bg-gray-300 transition-colors w-full sm:w-auto">{t('analytics.downloadReports.yearlyCsv')}</button>
        </div>
      </div>
      )}
    </div>
  );
}
