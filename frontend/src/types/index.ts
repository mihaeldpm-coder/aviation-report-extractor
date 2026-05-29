// 航空年报数据结构

export interface FinancialMetrics {
  revenue: number | null;         // 营业收入 (百万元)
  operatingCost: number | null;   // 营业成本
  netProfit: number | null;       // 归母净利润
  fuelCost: number | null;        // 航油成本
  rdExpense: number | null;       // 研发投入
  fleetSize: number | null;       // 机队规模 (架)
  passengerVolume: number | null; // 旅客运输量 (万人次)
  loadFactor: number | null;      // 客座率 (%)
  ask: number | null;             // ASK (百万)
  rpk: number | null;             // RPK (百万)
  totalAssets: number | null;     // 总资产
  debtRatio: number | null;       // 资产负债率 (%)
}

export interface TrendDataPoint {
  year: number;
  revenue: number;
  netProfit: number;
  passengers: number;
  loadFactor: number;
  fleetSize: number;
  rdExpense: number;
}

export interface AnalysisResult {
  airlineName: string;
  reportYear: number;
  metrics: FinancialMetrics;
  trend: TrendDataPoint[];
  summary: string;
}

export type UploadStatus =
  | 'idle'
  | 'uploading'
  | 'extracting'
  | 'analyzing'
  | 'complete'
  | 'error';

export interface KpiItem {
  label: string;
  key: keyof FinancialMetrics;
  unit: string;
  change: string | null;
  changePositive: boolean | null;
}
