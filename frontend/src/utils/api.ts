import type { AnalysisResult } from '../types';
import { getMockResult } from './index';

// 简单的 fetch 封装，后续对接真实 API 时替换
const API_BASE = '/api';

export async function analyzePDF(_file: File): Promise<AnalysisResult> {
  // TODO: 对接真实后端 API
  // const formData = new FormData();
  // formData.append('file', file);
  // const resp = await fetch(`${API_BASE}/analyze`, { method: 'POST', body: formData });
  // return resp.json();

  // 当前使用 Mock 数据模拟 API 延迟
  return new Promise((resolve) => {
    setTimeout(() => {
      resolve(getMockResult('中国东方航空'));
    }, 3000);
  });
}

export async function downloadReport(format: 'pdf' | 'docx' | 'xlsx'): Promise<void> {
  const resp = await fetch(`${API_BASE}/export?format=${format}`);
  const blob = await resp.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `分析报告.${format === 'xlsx' ? 'xlsx' : format === 'docx' ? 'docx' : 'pdf'}`;
  a.click();
  URL.revokeObjectURL(url);
}
