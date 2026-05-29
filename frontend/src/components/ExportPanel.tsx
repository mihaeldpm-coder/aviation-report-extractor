import React from 'react';
import { FileText, FileSpreadsheet, File } from 'lucide-react';

interface Props {
  onExport: (format: 'pdf' | 'docx' | 'xlsx') => void;
}

const buttons: { format: 'pdf' | 'docx' | 'xlsx'; label: string; icon: React.ReactNode }[] = [
  { format: 'pdf', label: 'PDF 报告', icon: <File size={15} /> },
  { format: 'docx', label: 'Word 文档', icon: <FileText size={15} /> },
  { format: 'xlsx', label: 'Excel 数据', icon: <FileSpreadsheet size={15} /> },
];

export const ExportPanel: React.FC<Props> = ({ onExport }) => (
  <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-4">
    <p className="text-xs font-semibold text-slate-500 mb-3">📥 导出报告</p>
    <div className="flex gap-2">
      {buttons.map(({ format, label, icon }) => (
        <button
          key={format}
          onClick={() => onExport(format)}
          className="flex-1 flex items-center justify-center gap-2 py-2 px-3 rounded-lg border border-slate-200 text-sm font-medium text-slate-600 hover:bg-emerald-50 hover:text-emerald-700 hover:border-emerald-200 transition-colors"
        >
          {icon}
          {label}
        </button>
      ))}
    </div>
  </div>
);
