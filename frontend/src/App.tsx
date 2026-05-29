import React from 'react';
import { AnimatePresence, motion } from 'framer-motion';
import { FileUploader } from './components/FileUploader';
import { StatusIndicator } from './components/StatusIndicator';
import { FinancialMetrics } from './components/FinancialMetrics';
import { OperationChart } from './components/OperationChart';
import { AIReport } from './components/AIReport';
import { TrendCharts } from './components/TrendCharts';
import { ExportPanel } from './components/ExportPanel';
import { useFileUpload } from './hooks/useFileUpload';
import { downloadReport } from './utils/api';

const App: React.FC = () => {
  const { file, status, result, upload, remove } = useFileUpload();

  return (
    <div className="min-h-screen bg-slate-50">
      {/* 顶部导航 */}
      <header className="bg-white border-b border-slate-200 sticky top-0 z-10">
        <div className="max-w-7xl mx-auto px-5 py-3 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <span className="text-2xl">✈️</span>
            <div>
              <h1 className="text-base font-bold text-slate-800 tracking-tight">航空年报智能提取器</h1>
              <p className="text-xs text-slate-400">AI 深度诊断 · 首席分析师级研判报告</p>
            </div>
          </div>
          {result && (
            <span className="text-xs text-slate-400 bg-slate-100 px-2.5 py-1 rounded-full">
              {result.airlineName} · {result.reportYear}年报
            </span>
          )}
        </div>
      </header>

      {/* 主内容区 */}
      <main className="max-w-7xl mx-auto px-5 py-4 space-y-4">
        {/* 上传区 */}
        <FileUploader
          onUpload={upload}
          onRemove={remove}
          file={file}
          disabled={status === 'extracting' || status === 'analyzing'}
        />

        {/* 状态指示器 */}
        <StatusIndicator status={status} />

        {/* Dashboard */}
        <AnimatePresence>
          {status === 'complete' && result && (
            <motion.div
              key="dashboard"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              className="space-y-4"
            >
              {/* KPI 卡片 */}
              <FinancialMetrics result={result} />

              {/* 两栏布局: 左侧图表 + 右侧报告 */}
              <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
                <div className="lg:col-span-2 space-y-4">
                  <OperationChart result={result} />
                  <TrendCharts data={result.trend} />
                </div>
                <div className="space-y-4">
                  <ExportPanel onExport={downloadReport} />
                  <AIReport summary={result.summary} />
                </div>
              </div>
            </motion.div>
          )}
        </AnimatePresence>

        {/* 空状态引导 */}
        {status === 'idle' && (
          <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-10 text-center">
            <div className="text-5xl mb-3 opacity-30">📊</div>
            <p className="text-sm font-semibold text-slate-500 mb-1">上传航空公司年报 PDF，开始 AI 分析</p>
            <p className="text-xs text-slate-400">支持中国国航、南方航空、东方航空等上市航司年度报告</p>
          </div>
        )}
      </main>
    </div>
  );
};

export default App;
