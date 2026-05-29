import type { FinancialMetrics, TrendDataPoint, AnalysisResult } from '../types';

// ═══════════ 数值格式化 ═══════════

export function formatLargeNumber(value: number | null, unit: string = '百万元'): string {
  if (value === null || value === undefined) return '—';
  if (unit === '百万元' && Math.abs(value) >= 1000) {
    const yi = value / 100;
    return `${yi.toLocaleString('zh-CN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })} 亿`;
  }
  if (unit === '万人次') return `${value.toLocaleString('zh-CN')} 万`;
  return value.toLocaleString('zh-CN');
}

export function formatPercent(value: number | null): string {
  if (value === null || value === undefined) return '—';
  return `${value.toFixed(1)}%`;
}

export function formatFileSize(bytes: number): string {
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

// ═══════════ Mock 数据 ═══════════

export const MOCK_METRICS: Record<string, FinancialMetrics> = {
  中国东方航空: {
    revenue: 139941, operatingCost: 125830, netProfit: -1633,
    fuelCost: 43690, rdExpense: 4380, fleetSize: 877,
    passengerVolume: 14320, loadFactor: 85.86,
    ask: 316931, rpk: 272104, totalAssets: 301200, debtRatio: 76.8,
  },
  中国国际航空: {
    revenue: 165892, operatingCost: 148320, netProfit: -2470,
    fuelCost: 52100, rdExpense: 5120, fleetSize: 905,
    passengerVolume: 16100, loadFactor: 83.2,
    ask: 368500, rpk: 306600, totalAssets: 358000, debtRatio: 74.5,
  },
  中国南方航空: {
    revenue: 182350, operatingCost: 162800, netProfit: -1820,
    fuelCost: 56300, rdExpense: 4680, fleetSize: 925,
    passengerVolume: 16850, loadFactor: 84.5,
    ask: 398200, rpk: 336500, totalAssets: 332000, debtRatio: 78.2,
  },
};

export const MOCK_CHANGES: Record<string, Partial<Record<keyof FinancialMetrics, string>>> = {
  中国东方航空: {
    revenue: '+8.1%', netProfit: '+62.3%', loadFactor: '+1.8pp',
    fleetSize: '+3.8%', passengerVolume: '+12.4%',
    ask: '+6.8%', rpk: '+10.7%', debtRatio: '-1.5pp',
    fuelCost: '-8.2%', rdExpense: '+15.6%',
  },
  中国国际航空: {
    revenue: '+7.5%', netProfit: '+58.4%', loadFactor: '+1.2pp',
    fleetSize: '+4.2%', passengerVolume: '+11.3%',
    ask: '+5.9%', rpk: '+9.8%', debtRatio: '-2.0pp',
    fuelCost: '-9.1%', rdExpense: '+12.8%',
  },
  中国南方航空: {
    revenue: '+9.2%', netProfit: '+65.1%', loadFactor: '+2.1pp',
    fleetSize: '+5.1%', passengerVolume: '+13.8%',
    ask: '+7.5%', rpk: '+11.2%', debtRatio: '-1.2pp',
    fuelCost: '-7.5%', rdExpense: '+14.3%',
  },
};

export const MOCK_TREND: Record<string, TrendDataPoint[]> = {
  中国东方航空: [
    { year: 2020, revenue: 74500, netProfit: -12850, passengers: 6800, loadFactor: 70.6, fleetSize: 725, rdExpense: 1800 },
    { year: 2021, revenue: 89200, netProfit: -7800, passengers: 8100, loadFactor: 73.8, fleetSize: 758, rdExpense: 2200 },
    { year: 2022, revenue: 105600, netProfit: -5900, passengers: 9400, loadFactor: 77.2, fleetSize: 792, rdExpense: 2850 },
    { year: 2023, revenue: 129400, netProfit: -4320, passengers: 12740, loadFactor: 84.1, fleetSize: 845, rdExpense: 3790 },
    { year: 2024, revenue: 139941, netProfit: -1633, passengers: 14320, loadFactor: 85.86, fleetSize: 877, rdExpense: 4380 },
  ],
  中国国际航空: [
    { year: 2020, revenue: 89600, netProfit: -15820, passengers: 7800, loadFactor: 68.5, fleetSize: 742, rdExpense: 2100 },
    { year: 2021, revenue: 102300, netProfit: -9200, passengers: 9200, loadFactor: 72.1, fleetSize: 775, rdExpense: 2600 },
    { year: 2022, revenue: 121500, netProfit: -7100, passengers: 10800, loadFactor: 75.6, fleetSize: 810, rdExpense: 3300 },
    { year: 2023, revenue: 154300, netProfit: -5930, passengers: 14460, loadFactor: 82.0, fleetSize: 869, rdExpense: 4540 },
    { year: 2024, revenue: 165892, netProfit: -2470, passengers: 16100, loadFactor: 83.2, fleetSize: 905, rdExpense: 5120 },
  ],
  中国南方航空: [
    { year: 2020, revenue: 92500, netProfit: -11820, passengers: 8500, loadFactor: 71.8, fleetSize: 765, rdExpense: 1900 },
    { year: 2021, revenue: 110200, netProfit: -7200, passengers: 9800, loadFactor: 74.5, fleetSize: 798, rdExpense: 2400 },
    { year: 2022, revenue: 128800, netProfit: -5300, passengers: 11200, loadFactor: 78.0, fleetSize: 835, rdExpense: 3100 },
    { year: 2023, revenue: 167000, netProfit: -5210, passengers: 14800, loadFactor: 82.4, fleetSize: 880, rdExpense: 4090 },
    { year: 2024, revenue: 182350, netProfit: -1820, passengers: 16850, loadFactor: 84.5, fleetSize: 925, rdExpense: 4680 },
  ],
};

export const MOCK_SUMMARY = `#### 一、📊 核心运营与底层财务数据

| 指标 | 2024年 | 同比变化 |
|------|--------|---------|
| 营业收入 | 1,399.41 亿元 | +8.1% |
| 归母净利润 | -16.33 亿元 | +62.3% |
| 航油成本 | 436.90 亿元 | -8.2% |
| 客座率 | 85.86% | +1.8pp |
| 机队规模 | 877 架 | +32 架 |

#### 二、🔥 首席成本风险死穴排查

航油成本 436.90 亿元，占总营业成本 **34.7%**，为第一大成本项。年报衍生金融工具附注显示，公司实际套保比例仅约 **1.1%**，航油敞口几乎 100% 裸露。

#### 三、🔍 经营深度剖析

- ASK 同比 **+6.75%**，RPK 同比 **+10.66%**，客座率被动推升至 **85.86%** 历史高位
- 国际线 RPK 激增 **22.69%**，远超国际 ASK **18.45%** 投放增速

#### 四、🎯 首席分析师硬核结论

客座率 85.86% 已接近物理上限（约 87%），下一阶段营收增长将绝对依赖于 Yield 提升。

| 风险因子 | 量化 | 风险描述 |
|---------|------|---------|
| 油价波动 | 🔴 高 | 套保比例仅约 1% |
| 汇率波动 | 🟡 中 | 美元债务占比 45% |
| 地缘政治 | 🟡 中 | 国际航线受地缘局势影响 |`;

export function parseChangeDirection(change: string | null): boolean | null {
  if (!change) return null;
  if (change.startsWith('+')) return true;
  if (change.startsWith('-')) return false;
  return null;
}

export function getMockResult(airline: string): AnalysisResult {
  const metrics = MOCK_METRICS[airline] || MOCK_METRICS['中国东方航空'];
  const trend = MOCK_TREND[airline] || MOCK_TREND['中国东方航空'];
  return { airlineName: airline, reportYear: 2024, metrics, trend, summary: MOCK_SUMMARY };
}
