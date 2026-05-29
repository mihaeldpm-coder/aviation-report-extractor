import React from 'react';
import { motion } from 'framer-motion';
import { TrendingUp, TrendingDown, Minus } from 'lucide-react';
import type { AnalysisResult, KpiItem } from '../types';
import { formatLargeNumber, formatPercent, parseChangeDirection, MOCK_CHANGES } from '../utils';

interface Props {
  result: AnalysisResult;
}

function buildKpis(result: AnalysisResult): KpiItem[] {
  const { airlineName } = result;
  const changes = MOCK_CHANGES[airlineName] || MOCK_CHANGES['中国东方航空'];

  const raw: Omit<KpiItem, 'changePositive'>[] = [
    { label: '营业收入', key: 'revenue', unit: '百万元', change: changes.revenue ?? null },
    { label: '归母净利润', key: 'netProfit', unit: '百万元', change: changes.netProfit ?? null },
    { label: '客座率', key: 'loadFactor', unit: '%', change: changes.loadFactor ?? null },
    { label: '机队规模', key: 'fleetSize', unit: '架', change: changes.fleetSize ?? null },
  ];
  return raw.map(k => ({ ...k, changePositive: parseChangeDirection(k.change) }));
}

export const FinancialMetrics: React.FC<Props> = ({ result }) => {
  const { metrics } = result;
  const kpis: KpiItem[] = buildKpis(result);

  return (
    <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
      {kpis.map((kpi, i) => (
        <motion.div
          key={kpi.key}
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: i * 0.08 }}
          className="bg-white rounded-xl border border-slate-200 shadow-sm p-4 hover:shadow-md transition-shadow"
        >
          <p className="text-xs font-semibold text-slate-500 uppercase tracking-wide mb-1">{kpi.label}</p>
          <div className="flex items-baseline gap-1.5">
            <span className="text-xl font-bold text-slate-900 tracking-tight">
              {kpi.unit === '%'
                ? formatPercent(metrics[kpi.key] as number)
                : formatLargeNumber(metrics[kpi.key] as number, kpi.unit)}
            </span>
            <span className="text-xs text-slate-400">{kpi.unit === '百万元' ? '百万元' : kpi.unit}</span>
          </div>
          {kpi.change && (
            <div className={`flex items-center gap-0.5 mt-1.5 text-xs font-semibold ${
              kpi.changePositive === true ? 'text-emerald-600' :
              kpi.changePositive === false ? 'text-red-500' : 'text-slate-400'
            }`}>
              {kpi.changePositive === true ? <TrendingUp size={12} /> :
               kpi.changePositive === false ? <TrendingDown size={12} /> :
               <Minus size={12} />}
              {kpi.change}
            </div>
          )}
        </motion.div>
      ))}
    </div>
  );
};
