# -*- coding: utf-8 -*-
"""数据提取与解析 —— 从 Qwen 输出中提取结构化指标、识别航司、构建 DataFrame。

所有数据均来自通义千问 AI 实时提取，不再提供 Mock 回退。
AI 提取不到的数据字段将显示为空（"—"）。
"""

import logging
import re

import pandas as pd

from config import get_config

logger = logging.getLogger("aviation_extractor.extraction")

# ── 航司关键词匹配表 ──

AIRLINE_KEYWORDS = [
    ("中国国际航空", ["中国国际航空", "国航", "Air China", "CA "]),
    ("中国东方航空", ["中国东方航空", "东方航空", "东航", "China Eastern", "MU "]),
    ("中国南方航空", ["中国南方航空", "南方航空", "南航", "China Southern", "CZ "]),
    ("海南航空", ["海南航空", "海航", "Hainan Airlines", "HU "]),
    ("春秋航空", ["春秋航空", "Spring Airlines", "9C "]),
    ("吉祥航空", ["吉祥航空", "Juneyao Air", "HO "]),
    ("华夏航空", ["华夏航空", "China Express", "G5 "]),
]


def identify_airline(pdf_text: str, qwen_airline: str = None) -> str:
    """从 PDF 文本和 Qwen 输出中识别航司名称，匹配不到返回默认东航。"""
    # 优先使用 Qwen 识别的结果
    if qwen_airline:
        for name, keywords in AIRLINE_KEYWORDS:
            if any(kw in qwen_airline for kw in keywords):
                return name
        # Qwen 结果不在已知列表中，尝试用关键词匹配
        for name, keywords in AIRLINE_KEYWORDS:
            if any(kw in qwen_airline for kw in [name]):
                return name

    # 从 PDF 文本中搜索
    if pdf_text:
        # 优先搜索全称
        for name, keywords in AIRLINE_KEYWORDS:
            for kw in keywords:
                if kw in pdf_text:
                    logger.info("从 PDF 文本识别到航司: %s (关键词: %s)", name, kw)
                    return name

    logger.info("未能识别航司，使用默认（中国东方航空）")
    return "中国东方航空"


def safe_get(data: dict, *keys, default=None):
    """从字典中按优先级取第一个存在的 key，全缺则返回 default。"""
    if not isinstance(data, dict):
        return default
    for k in keys:
        if k in data and data[k] is not None:
            return data[k]
    return default


def extract_structured_metrics(extracted_data: dict) -> dict:
    """从 Qwen 返回的结构化数据中提取标准化指标。

    Returns:
        dict: {"airline": str, "year": int, "metrics": ..., "trend": ..., "summary": str}
    """
    if not extracted_data or not isinstance(extracted_data, dict):
        return None

    return {
        "airline": extracted_data.get("airline_name"),
        "year": extracted_data.get("year"),
        "metrics": extracted_data.get("metrics", {}),
        "trend": extracted_data.get("trend", []),
        "summary": extracted_data.get("summary", ""),
    }


def get_core_metrics_df(extracted_data: dict = None) -> pd.DataFrame:
    """返回核心财务指标 DataFrame，仅使用 AI 提取数据。

    AI 未提取到数据时返回空 DataFrame。
    """
    if extracted_data and isinstance(extracted_data, dict):
        metrics = extracted_data.get("metrics", {})
        if metrics and any(v is not None for v in metrics.values()):
            logger.info("使用 AI 提取的结构化指标数据")
            return _build_metrics_df(metrics)

    logger.info("无 AI 提取数据可用，返回空 DataFrame")
    return pd.DataFrame()


def _build_metrics_df(metrics: dict) -> pd.DataFrame:
    """将 metrics 字典转为标准 DataFrame 格式。"""
    units_map = {
        "revenue": "百万元", "operating_cost": "百万元", "net_profit": "百万元",
        "fuel_cost": "百万元", "rd_expense": "百万元", "total_assets": "百万元",
        "fleet_size": "架", "passenger_volume": "万人次",
        "load_factor": "%", "debt_ratio": "%",
        "ask": "百万", "rpk": "百万",
    }
    name_map = {
        "revenue": "营业收入", "operating_cost": "营业成本", "net_profit": "归母净利润",
        "fuel_cost": "航油成本", "rd_expense": "研发投入", "fleet_size": "机队规模",
        "passenger_volume": "旅客运输量", "load_factor": "客座率",
        "ask": "可用座公里(ASK)", "rpk": "收入客公里(RPK)",
        "total_assets": "总资产", "debt_ratio": "资产负债率",
    }

    names, values, units, changes = [], [], [], []
    for key, label in name_map.items():
        val = metrics.get(key)
        names.append(label)
        values.append(val if val is not None else "N/A")
        units.append(units_map.get(key, ""))
        changes.append("")

    return pd.DataFrame({
        "财务指标": names,
        "2024年数值": values,
        "单位": units,
        "同比变化": changes,
    })


def get_trend_data(extracted_data: dict = None) -> pd.DataFrame:
    """返回多年趋势数据 DataFrame，仅使用 AI 提取数据。

    AI 未提取到时返回空 DataFrame。
    """
    if extracted_data and isinstance(extracted_data, dict):
        trend = extracted_data.get("trend", [])
        if trend and isinstance(trend, list) and len(trend) > 0:
            try:
                df = pd.DataFrame(trend)
                if not df.empty:
                    logger.info("使用 AI 提取的趋势数据 (%d 年)", len(df))
                    return df
            except Exception:
                logger.warning("趋势数据 DataFrame 构建失败")

    logger.info("无 AI 趋势数据可用，返回空 DataFrame")
    return pd.DataFrame()


def get_ai_summary(extracted_data: dict = None) -> str:
    """返回 AI 分析报告文本，仅使用 AI 提取数据。

    AI 未提取到时返回空字符串。
    """
    if extracted_data and isinstance(extracted_data, dict):
        summary = extracted_data.get("summary", "")
        if summary and isinstance(summary, str) and len(summary) > 100:
            return summary

    logger.info("无 AI 分析报告可用")
    return ""


def format_metric_value(value, unit: str = "百万元") -> str:
    """将原始数值格式化为适合 KPI 卡片显示的值。

    如 139941 (百万元) → "1,399.41 亿"
    """
    if value is None:
        return "—"
    if isinstance(value, str) and value.lower() in ("n/a", "na", "-", "--"):
        return "—"
    if not isinstance(value, (int, float)):
        return str(value)

    if unit == "百万元" and abs(value) >= 1000:
        yi = value / 100
        return f"{yi:,.2f} 亿"
    return f"{value:,.0f}"