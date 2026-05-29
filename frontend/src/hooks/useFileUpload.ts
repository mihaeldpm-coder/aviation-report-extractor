import { useState, useCallback } from 'react';
import type { UploadStatus, AnalysisResult } from '../types';
import { analyzePDF } from '../utils/api';

export function useFileUpload() {
  const [file, setFile] = useState<File | null>(null);
  const [status, setStatus] = useState<UploadStatus>('idle');
  const [result, setResult] = useState<AnalysisResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  const upload = useCallback(async (f: File) => {
    setFile(f);
    setError(null);
    try {
      setStatus('extracting');
      const data = await analyzePDF(f);
      setResult(data);
      setStatus('complete');
    } catch (e) {
      setError(e instanceof Error ? e.message : '分析失败');
      setStatus('error');
    }
  }, []);

  const remove = useCallback(() => {
    setFile(null);
    setStatus('idle');
    setResult(null);
    setError(null);
  }, []);

  return { file, status, result, error, upload, remove, setStatus };
}
