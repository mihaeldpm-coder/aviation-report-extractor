import React from 'react';
import { motion } from 'framer-motion';
import { RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, Radar, ResponsiveContainer, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip } from 'recharts';
import type { AnalysisResult } from '../types';

interface Props {
  result: AnalysisResult;
}

export const OperationChart: React.FC<Props> = ({ result }) => {
  const { metrics } = result;

  // 雷达图数据：归一化各指标（用行业最大估算值做参照）
  const radarData = [
    { name: 'ASK', value: (metrics.ask ?? 0) / 400000 * 100, raw: metrics.ask },
    { name: 'RPK', value: (metrics.rpk ?? 0) / 350000 * 100, raw: metrics.rpk },
    { name: '客运量', value: (metrics.passengerVolume ?? 0) / 20000 * 100, raw: metrics.passengerVolume },
    { name: '客座率', value: metrics.loadFactor ?? 0, raw: metrics.loadFactor },
  ];

  // 柱状图数据
  const barData = [
    { name: 'ASK', 值: (metrics.ask ?? 0) / 1000, unit: '十亿座公里' },
    { name: 'RPK', 值: (metrics.rpk ?? 0) / 1000, unit: '十亿客公里' },
    { name: '客运量', 值: (metrics.passengerVolume ?? 0) / 10000, unit: '亿人次' },
    { name: '资产负债率', 值: metrics.debtRatio ?? 0, unit: '%' },
  ];

  return (
    <motion.div
      initial={{ opacity: 0, y: 16 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: 0.2 }}
      className="bg-white rounded-xl border border-slate-200 shadow-sm p-5"
    >
      <h3 className="text-sm font-bold text-slate-800 mb-3">运营指标总览</h3>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {/* 雷达图 */}
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <RadarChart data={radarData}>
              <PolarGrid stroke="#e2e8f0" />
              <PolarAngleAxis dataKey="name" tick={{ fontSize: 12, fill: '#64748b' }} />
              <PolarRadiusAxis domain={[0, 100]} tick={false} axisLine={false} />
              <Radar name="指标" dataKey="value" stroke="#059669" fill="#059669" fillOpacity={0.2} strokeWidth={2} />
            </RadarChart>
          </ResponsiveContainer>
        </div>
        {/* 柱状图 */}
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={barData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
              <XAxis dataKey="name" tick={{ fontSize: 11, fill: '#64748b' }} />
              <YAxis tick={{ fontSize: 11, fill: '#94a3b8' }} />
              <Tooltip
                contentStyle={{ borderRadius: 8, border: '1px solid #e2e8f0', fontSize: 13 }}
                formatter={(value: unknown, _name: unknown, props: unknown) => {
                  const num = Number(value);
                  const unit = (props as { payload?: { unit?: string } })?.payload?.unit ?? '';
                  return [`${num.toLocaleString()} ${unit}`, ''];
                }}
              />
              <Bar dataKey="值" fill="#059669" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
    </motion.div>
  );
};
