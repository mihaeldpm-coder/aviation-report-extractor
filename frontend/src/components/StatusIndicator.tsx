import React from 'react';
import { motion } from 'framer-motion';
import { Loader2, CheckCircle2, AlertCircle } from 'lucide-react';
import type { UploadStatus } from '../types';

interface Props {
  status: UploadStatus;
}

const fadeInUp = {
  initial: { opacity: 0, y: 20 },
  animate: { opacity: 1, y: 0 },
  exit: { opacity: 0, y: -10 },
};

export const StatusIndicator: React.FC<Props> = ({ status }) => {
  if (status === 'idle' || status === 'uploading') return null;

  if (status === 'error') {
    return (
      <motion.div {...fadeInUp} className="rounded-xl bg-red-50 border border-red-200 px-5 py-4 flex items-center gap-3">
        <AlertCircle size={20} className="text-red-500 shrink-0" />
        <p className="text-sm text-red-700">AI 分析失败，请重试或使用演示数据。</p>
      </motion.div>
    );
  }

  if (status === 'extracting' || status === 'analyzing') {
    return (
      <motion.div {...fadeInUp} className="rounded-xl bg-white border border-slate-200 shadow-sm px-6 py-8">
        <div className="w-full bg-slate-100 rounded-full h-2 mb-4 overflow-hidden">
          <motion.div
            className="h-full rounded-full bg-gradient-to-r from-emerald-500 to-emerald-400"
            initial={{ width: '10%' }}
            animate={{ width: status === 'extracting' ? '40%' : '80%' }}
            transition={{ duration: 1.5, ease: 'easeInOut' }}
          />
        </div>
        <div className="flex items-center gap-3 justify-center">
          <Loader2 size={18} className="text-emerald-600 animate-spin" />
          <p className="text-sm text-slate-600">
            {status === 'extracting' ? '📄 正在解析 PDF 文本…' : '🤖 通义千问 AI 深度诊断中…'}
          </p>
        </div>
        <div className="mt-8 grid grid-cols-4 gap-3">
          {[...Array(4)].map((_, i) => (
            <div key={i} className="rounded-lg bg-slate-100 animate-pulse h-20" />
          ))}
        </div>
      </motion.div>
    );
  }

  if (status === 'complete') {
    return (
      <motion.div {...fadeInUp} className="rounded-xl bg-emerald-50 border border-emerald-200 px-5 py-3 flex items-center gap-2">
        <CheckCircle2 size={18} className="text-emerald-600" />
        <p className="text-sm font-medium text-emerald-700">AI 诊断完成</p>
      </motion.div>
    );
  }

  return null;
};
