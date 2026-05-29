import React, { useState } from 'react';
import { motion } from 'framer-motion';
import { ComposedChart, Bar, Line, Area, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';
import type { TrendDataPoint } from '../types';
import { ChevronDown } from 'lucide-react';

interface Props {
  data: TrendDataPoint[];
}

const chartConfigs = [
  {
    key: 'revenue',
    title: '营业收入与净利润',
    barKey: 'revenue', barName: '营业收入 (百万元)', barColor: '#059669',
    lineKey: 'netProfit', lineName: '净利润 (百万元)', lineColor: '#dc2626',
  },
  {
    key: 'passenger',
    title: '旅客运输量与客座率',
    barKey: 'passengers', barName: '旅客运输量 (万人次)', barColor: '#0284c7',
    lineKey: 'loadFactor', lineName: '客座率 (%)', lineColor: '#16a34a',
    isArea: true,
  },
  {
    key: 'fleet',
    title: '机队规模与研发投入',
    barKey: 'fleetSize', barName: '机队规模 (架)', barColor: '#7c3aed',
    lineKey: 'rdExpense', lineName: '研发投入 (百万元)', lineColor: '#f59e0b',
  },
];

export const TrendCharts: React.FC<Props> = ({ data }) => {
  const [expanded, setExpanded] = useState(false);

  return (
    <motion.div
      initial={{ opacity: 0, y: 16 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: 0.4 }}
      className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden"
    >
      <button
        onClick={() => setExpanded(!expanded)}
        className="w-full flex items-center justify-between px-5 py-3 hover:bg-slate-50 transition-colors"
      >
        <h3 className="text-sm font-bold text-slate-800">📈 历史趋势图表</h3>
        <ChevronDown size={18} className={`text-slate-400 transition-transform ${expanded ? 'rotate-180' : ''}`} />
      </button>

      {expanded && (
        <div className="px-4 pb-5 space-y-5">
          {chartConfigs.map((cfg) => (
            <div key={cfg.key} className="h-72">
              <p className="text-xs font-semibold text-slate-500 mb-2">{cfg.title}</p>
              <ResponsiveContainer width="100%" height="100%">
                <ComposedChart data={data}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
                  <XAxis dataKey="year" tick={{ fontSize: 12, fill: '#94a3b8' }} />
                  <YAxis yAxisId="left" tick={{ fontSize: 11, fill: '#94a3b8' }} />
                  <YAxis yAxisId="right" orientation="right" tick={{ fontSize: 11, fill: '#94a3b8' }} />
                  <Tooltip
                    contentStyle={{ borderRadius: 8, border: '1px solid #e2e8f0', fontSize: 12 }}
                  />
                  <Legend wrapperStyle={{ fontSize: 12 }} />
                  {cfg.isArea ? (
                    <Area yAxisId="left" type="monotone" dataKey={cfg.barKey} name={cfg.barName} fill={cfg.barColor} fillOpacity={0.1} stroke={cfg.barColor} strokeWidth={2} />
                  ) : (
                    <Bar yAxisId="left" dataKey={cfg.barKey} name={cfg.barName} fill={cfg.barColor} radius={[4, 4, 0, 0]} barSize={36} />
                  )}
                  <Line yAxisId="right" type="monotone" dataKey={cfg.lineKey} name={cfg.lineName} stroke={cfg.lineColor} strokeWidth={2.5} dot={{ r: 5, fill: cfg.lineColor }} />
                </ComposedChart>
              </ResponsiveContainer>
            </div>
          ))}
        </div>
      )}
    </motion.div>
  );
};
