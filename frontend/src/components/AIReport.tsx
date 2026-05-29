import React from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { motion } from 'framer-motion';

interface Props {
  summary: string;
}

export const AIReport: React.FC<Props> = ({ summary }) => (
  <motion.div
    initial={{ opacity: 0, y: 16 }}
    animate={{ opacity: 1, y: 0 }}
    transition={{ delay: 0.35 }}
    className="bg-white rounded-xl border border-slate-200 shadow-sm p-6 max-h-[70vh] overflow-y-auto"
  >
    <div className="prose prose-sm max-w-none prose-headings:text-slate-800 prose-headings:font-bold prose-h2:text-lg prose-h3:text-base prose-h4:text-sm prose-p:text-slate-600 prose-p:leading-relaxed prose-table:text-sm prose-th:bg-emerald-50 prose-th:text-slate-700 prose-th:font-semibold prose-td:text-slate-600 prose-li:text-slate-600 prose-strong:text-slate-800 prose-hr:border-slate-200">
      <ReactMarkdown remarkPlugins={[remarkGfm]}>
        {summary}
      </ReactMarkdown>
    </div>
  </motion.div>
);
