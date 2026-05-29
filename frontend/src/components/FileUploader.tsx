import React, { useCallback, useRef, useState } from 'react';
import { CloudUpload, FileCheck, X } from 'lucide-react';
import { formatFileSize } from '../utils';

interface Props {
  onUpload: (file: File) => void;
  onRemove: () => void;
  file: File | null;
  disabled?: boolean;
}

export const FileUploader: React.FC<Props> = ({ onUpload, onRemove, file, disabled }) => {
  const [isDragOver, setIsDragOver] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  const handleDragEnter = useCallback((e: React.DragEvent) => {
    e.preventDefault(); e.stopPropagation();
    if (!disabled) setIsDragOver(true);
  }, [disabled]);
  const handleDragLeave = useCallback((e: React.DragEvent) => {
    e.preventDefault(); e.stopPropagation();
    setIsDragOver(false);
  }, []);
  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault(); e.stopPropagation();
    setIsDragOver(false);
    if (disabled) return;
    const dropped = e.dataTransfer.files[0];
    if (dropped?.type === 'application/pdf' || dropped?.name.endsWith('.pdf')) {
      onUpload(dropped);
    }
  }, [onUpload, disabled]);

  const handleFileChange = useCallback((e: React.ChangeEvent<HTMLInputElement>) => {
    const selected = e.target.files?.[0];
    if (selected) onUpload(selected);
  }, [onUpload]);

  if (file) {
    return (
      <div className="rounded-xl bg-emerald-50 border border-emerald-200 px-5 py-4 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-lg bg-emerald-100 flex items-center justify-center">
            <FileCheck size={22} className="text-emerald-600" />
          </div>
          <div>
            <p className="text-sm font-semibold text-emerald-800">{file.name}</p>
            <p className="text-xs text-emerald-600">{formatFileSize(file.size)}</p>
          </div>
        </div>
        <button
          onClick={onRemove}
          className="p-1.5 rounded-lg hover:bg-emerald-200 transition-colors text-emerald-600"
          disabled={disabled}
        >
          <X size={18} />
        </button>
      </div>
    );
  }

  return (
    <div
      onDragEnter={handleDragEnter}
      onDragOver={handleDragEnter}
      onDragLeave={handleDragLeave}
      onDrop={handleDrop}
      onClick={() => inputRef.current?.click()}
      className={`
        relative rounded-xl border-2 cursor-pointer transition-all duration-200
        py-10 px-6 flex flex-col items-center justify-center gap-3
        ${isDragOver
          ? 'border-blue-500 bg-blue-50 border-solid'
          : 'border-slate-300 border-dashed bg-white hover:border-slate-400 hover:bg-slate-50'
        }
      `}
    >
      <input
        ref={inputRef}
        type="file" accept=".pdf" className="hidden"
        onChange={handleFileChange}
        disabled={disabled}
      />
      <div className={`w-14 h-14 rounded-2xl flex items-center justify-center transition-colors ${isDragOver ? 'bg-blue-100' : 'bg-slate-100'}`}>
        <CloudUpload size={28} className={isDragOver ? 'text-blue-500' : 'text-slate-400'} />
      </div>
      <div className="text-center">
        <p className="text-sm font-semibold text-slate-700">
          {isDragOver ? '释放以上传文件' : '拖拽或点击上传 PDF 年报'}
        </p>
        <p className="text-xs text-slate-400 mt-0.5">支持 PDF 格式，最大 200MB</p>
      </div>
    </div>
  );
};
