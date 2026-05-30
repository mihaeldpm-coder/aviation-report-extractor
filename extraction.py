# -*- coding: utf-8 -*-
"""
数据提取与解析模块
------------------
从 Qwen AI 返回的结构化数据中提取标准化指标、识别航空公司、构建 DataFrame。

设计原则：
  - 所有数据均来自通义千问 AI 实时提取，不提供 Mock 回退
  - AI 提取不到的数据字段将显示为空（"—"）
"""

import logging
import re

import pandas as pd

logger = logging.getLogger("aviation_extractor.extraction")

# ===========================================================================
# 航空公司关键词匹配表
# 用于从 AI 输出或 PDF 文本中识别航空公司全称
# ===========================================================================

AIRLINE_KEYWORDS = [
    ("中国国际航空", ["中国国际航空", "国航", "Air China", "CA "]),
    ("中国东方航空", ["中国东方航空", "东方航空", "东航", "China Eastern", "MU "]),
    ("中国南方航空", ["中国南方航空", "南方航空", "南航", "China Southern", "CZ "]),
    ("海南航空",     ["海南航空", "海航", "Hainan Airlines", "HU "]),
    ("春秋航空",     ["春秋航空", "Spring Airlines", "9C "]),
    ("吉祥航空",     ["吉祥航空", "Juneyao Air", "HO "]),
    ("华夏航空",     ["华夏航空", "China Express", "G5 "]),
]


# ===========================================================================
# 指标元数据 — 名称映射与单位
# ===========================================================================

# 指标 key → 中文显示名
METRIC_NAME_MAP = {
    "revenue":          "营业收入",
    "operating_cost":   "营业成本",
    "net_profit":       "归母净利润",
    "fuel_cost":        "航油成本",
    "rd_expense":       "研发投入",
    "fleet_size":       "机队规模",
    "passenger_volume": "旅客运输量",
    "load_factor":      "客座率",
    "ask":              "可用座公里(ASK)",
    "rpk":              "收入客公里(RPK)",
    "total_assets":     "总资产",
    "debt_ratio":       "资产负债率",
}

# 指标 key → 单位
METRIC_UNIT_MAP = {
    "revenue":          "百万元",
    "operating_cost":   "百万元",
    "net_profit":       "百万元",
    "fuel_cost":        "百万元",
    "rd_expense":       "百万元",
    "total_assets":     "百万元",
    "fleet_size":       "架",
    "passenger_volume": "万人次",
    "load_factor":      "%",
    "debt_ratio":       "%",
    "ask":              "百万",
    "rpk":              "百万",
}


# ===========================================================================
# 航空公司识别
# ===========================================================================

def identify_airline(pdf_text: str = "", qwen_airline: str = None) -> str:
    """
    从 PDF 文本和 Qwen 输出中识别航空公司名称。

    优先级：
      1. Qwen 识别的结果
      2. 从 PDF 文本中搜索关键词匹配
      3. 默认返回"中国东方航空"

    Parameters
    ----------
    pdf_text : str
        PDF 提取的纯文本内容。
    qwen_airline : str or None
        Qwen AI 返回的航空公司名称。

    Returns
    -------
    str
        识别的航空公司中文全称。
    """
    # 优先使用 Qwen 的识别结果
    if qwen_airline:
        for name, keywords in AIRLINE_KEYWORDS:
            if any(kw in qwen_airline for kw in keywords):
                return name
        # Qwen 结果不在已知列表中，尝试用全称匹配
        for name, keywords in AIRLINE_KEYWORDS:
            if any(kw in qwen_airline for kw in [name]):
                return name

    # 从 PDF 文本中搜索
    if pdf_text:
        for name, keywords in AIRLINE_KEYWORDS:
            for kw in keywords:
                if kw in pdf_text:
                    logger.info("从 PDF 文本识别到航司: %s (关键词: %s)", name, kw)
                    return name

    logger.info("未能识别航空公司，使用默认（中国东方航空）")
    return "中国东方航空"


# ===========================================================================
# 数据提取工具函数
# ===========================================================================

def safe_get(data: dict, *keys, default=None):
    """
    从字典中按优先级获取第一个存在的 key 对应的值。

    适用场景：AI 返回的 JSON 中字段名可能有多种写法，
    例如 "revenue" 和 "营业收入（百万元）" 都可能是营收字段。

    Parameters
    ----------
    data : dict
        待查询的字典。
    *keys : str
        按优先级排列的候选键名。
    default : any
        所有 key 都不存在时的默认返回值。

    Returns
    -------
    any
        第一个匹配 key 的值，或 default。
    """
    if not isinstance(data, dict):
        return default
    for k in keys:
        if k in data and data[k] is not None:
            return data[k]
    return default


def format_metric_value(value, unit: str = "百万元") -> str:
    """
    将原始数值格式化为适合 KPI 卡片显示的字符串。

    转换规则：
      - None / N/A → "—"
      - 百万元且值 ≥ 1000 → 转换为亿元显示（如 "1,399.41 亿"）
      - 其他 → 千分位格式化整数

    Parameters
    ----------
    value : int, float, str, or None
        原始数值。
    unit : str
        单位，用于决定转换策略。

    Returns
    -------
    str
        格式化后的显示字符串。
    """
    if value is None:
        return "—"
    if isinstance(value, str) and value.lower() in ("n/a", "na", "-", "--"):
        return "—"
    if not isinstance(value, (int, float)):
        return str(value)

    # 百万元 → 亿元转换（≥ 10 亿时更易读）
    if unit == "百万元" and abs(value) >= 1000:
        yi = value / 100
        return f"{yi:,.2f} 亿"
    return f"{value:,.0f}"


# ===========================================================================
# 结构化数据提取
# ===========================================================================

def extract_structured_metrics(extracted_data: dict) -> dict:
    """
    从 Qwen 返回的原始数据中提取标准化结构。

    Parameters
    ----------
    extracted_data : dict
        Qwen 返回的完整数据字典。

    Returns
    -------
    dict or None
        标准化后的字典，包含 airline, year, metrics, trend, summary 五个字段。
        输入无效时返回 None。
    """
    if not extracted_data or not isinstance(extracted_data, dict):
        return None

    return {
        "airline": extracted_data.get("airline_name"),
        "year":     extracted_data.get("year"),
        "metrics":  extracted_data.get("metrics", {}),
        "trend":    extracted_data.get("trend", []),
        "summary":  extracted_data.get("summary", ""),
    }


# ===========================================================================
# DataFrame 构建
# ===========================================================================

def get_core_metrics_df(extracted_data: dict = None) -> pd.DataFrame:
    """
    将 AI 提取的核心财务指标转为 DataFrame。

    包含营收、净利润、航油成本、机队规模等 12 项指标，
    每行一个指标，列为：财务指标 | 数值 | 单位 | 同比变化。

    Parameters
    ----------
    extracted_data : dict or None
        Qwen 返回的完整数据。

    Returns
    -------
    pd.DataFrame
        核心指标数据表。无 AI 数据时返回空 DataFrame。
    """
    if not extracted_data or not isinstance(extracted_data, dict):
        return pd.DataFrame()

    metrics = extracted_data.get("metrics", {})
    if not metrics or not any(v is not None for v in metrics.values()):
        logger.info("无 AI 提取数据可用，返回空 DataFrame")
        return pd.DataFrame()

    logger.info("使用 AI 提取的结构化指标数据")
    return _build_metrics_df(metrics)


def _build_metrics_df(metrics: dict) -> pd.DataFrame:
    """
    将 metrics 字典转换为标准格式的 DataFrame。

    每行一个指标，列包括：名称、数值、单位、同比变化（暂时为空）。
    """
    names, values, units, changes = [], [], [], []

    for key, label in METRIC_NAME_MAP.items():
        val = metrics.get(key)
        names.append(label)
        values.append(val if val is not None else "N/A")
        units.append(METRIC_UNIT_MAP.get(key, ""))
        changes.append("")  # 同比变化暂不计算

    return pd.DataFrame({
        "财务指标":   names,
        "2024年数值": values,
        "单位":       units,
        "同比变化":   changes,
    })


def get_trend_data(extracted_data: dict = None) -> pd.DataFrame:
    """
    从 AI 提取的多年度趋势数据构建 DataFrame。

    每行代表一年，包含营收、净利润、旅客量、客座率、机队、研发投入。

    Parameters
    ----------
    extracted_data : dict or None
        Qwen 返回的完整数据。

    Returns
    -------
    pd.DataFrame
        趋势数据表。无数据时返回空 DataFrame。
    """
    if not extracted_data or not isinstance(extracted_data, dict):
        return pd.DataFrame()

    trend = extracted_data.get("trend", [])
    if not trend or not isinstance(trend, list) or len(trend) == 0:
        logger.info("无 AI 趋势数据可用，返回空 DataFrame")
        return pd.DataFrame()

    try:
        df = pd.DataFrame(trend)
        if not df.empty:
            logger.info("使用 AI 提取的趋势数据 (%d 年)", len(df))
            return df
    except Exception:
        logger.warning("趋势数据 DataFrame 构建失败")

    return pd.DataFrame()


def get_ai_summary(extracted_data: dict = None) -> str:
    """
    从 AI 提取结果中获取分析报告文本。

    Parameters
    ----------
    extracted_data : dict or None
        Qwen 返回的完整数据。

    Returns
    -------
    str
        AI 分析报告文本。无数据或文本太短时返回空字符串。
    """
    if not extracted_data or not isinstance(extracted_data, dict):
        return ""

    summary = extracted_data.get("summary", "")
    if summary and isinstance(summary, str) and len(summary) > 100:
        return summary

    logger.info("无 AI 分析报告可用")
    return ""
