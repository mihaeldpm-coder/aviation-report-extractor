# -*- coding: utf-8 -*-
"""测试数据提取与解析模块（无 Mock 版本）。

所有 Mock 数据已移除，测试验证 AI 提取模式下空数据返回空结果的行为。
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
import pandas as pd
from extraction import (
    identify_airline, safe_get, extract_structured_metrics,
    get_core_metrics_df, get_trend_data, get_ai_summary,
    format_metric_value,
)


class TestIdentifyAirline:
    def test_full_name(self):
        assert identify_airline("中国国际航空股份有限公司2024年报") == "中国国际航空"

    def test_abbreviation(self):
        assert identify_airline("东航2024年度报告全文") == "中国东方航空"
        assert identify_airline("国航年报") == "中国国际航空"
        assert identify_airline("南航股份有限公司年度报告") == "中国南方航空"

    def test_default_fallback(self):
        assert identify_airline("某未知公司报告") == "中国东方航空"

    def test_qwen_result_priority(self):
        result = identify_airline("某未知文本", qwen_airline="中国南方航空")
        assert result == "中国南方航空"


class TestSafeGet:
    def test_exact_key(self):
        assert safe_get({"a": 1}, "a") == 1

    def test_fallback_key(self):
        assert safe_get({"b": 2}, "a", "b") == 2

    def test_missing(self):
        assert safe_get({"a": 1}, "x", "y") is None

    def test_none_dict(self):
        assert safe_get(None, "a") is None

    def test_none_value_skipped(self):
        assert safe_get({"a": None, "b": 42}, "a", "b") == 42


class TestFormatMetricValue:
    def test_large_revenue(self):
        assert format_metric_value(139941, "百万元") == "1,399.41 亿"

    def test_small_value_no_conversion(self):
        assert format_metric_value(500, "百万元") == "500"

    def test_none_value(self):
        assert format_metric_value(None) == "—"

    def test_string_value(self):
        assert format_metric_value("N/A") == "—"
        assert format_metric_value("其他文本") == "其他文本"


class TestGetCoreMetricsDF:
    def test_none_extracted(self):
        """无数据时应返回空 DataFrame。"""
        df = get_core_metrics_df(None)
        assert isinstance(df, pd.DataFrame)
        assert len(df) == 0

    def test_with_real_metrics(self):
        extracted = {
            "airline_name": "中国东方航空",
            "metrics": {
                "revenue": 139941, "net_profit": -1633,
                "load_factor": 85.86, "fleet_size": 877,
                "passenger_volume": 14320, "ask": 316931, "rpk": 272104,
                "debt_ratio": 76.8, "rd_expense": 4380,
                "operating_cost": 125830, "fuel_cost": 43690,
                "total_assets": 301200,
            },
            "trend": [],
            "summary": "",
        }
        df = get_core_metrics_df(extracted)
        assert 139941 in df["2024年数值"].values

    def test_empty_metrics_returns_empty(self):
        """空 metrics 时返回空 DataFrame（无 Mock 回退）。"""
        extracted = {"airline_name": None, "metrics": {}, "trend": [], "summary": ""}
        df = get_core_metrics_df(extracted)
        assert isinstance(df, pd.DataFrame)
        assert len(df) == 0

    def test_partial_metrics_works(self):
        """部分字段有值、部分为 None 时仍能构建 DataFrame。"""
        extracted = {
            "airline_name": "中国国际航空",
            "metrics": {"revenue": 165892, "net_profit": None, "fleet_size": 905},
            "trend": [],
            "summary": "",
        }
        df = get_core_metrics_df(extracted)
        assert len(df) == 12
        assert "营业收入" in df["财务指标"].values


class TestGetTrendData:
    def test_none_extracted(self):
        """无数据时应返回空 DataFrame。"""
        df = get_trend_data(None)
        assert isinstance(df, pd.DataFrame)
        assert len(df) == 0

    def test_with_trend_array(self):
        extracted = {
            "airline_name": None,
            "metrics": {},
            "trend": [
                {"年份": 2023, "营业收入（百万元）": 1000},
                {"年份": 2024, "营业收入（百万元）": 1200},
            ],
            "summary": "",
        }
        df = get_trend_data(extracted)
        assert len(df) == 2

    def test_empty_trend_returns_empty(self):
        """空 trend 时返回空 DataFrame（无 Mock 回退）。"""
        extracted = {"airline_name": None, "metrics": {}, "trend": [], "summary": ""}
        df = get_trend_data(extracted)
        assert len(df) == 0


class TestGetAISummary:
    def test_none_extracted(self):
        """无数据时应返回空字符串。"""
        s = get_ai_summary(None)
        assert s == ""

    def test_with_summary(self):
        extracted = {"airline_name": None, "metrics": {}, "trend": [], "summary": "A" * 200}
        s = get_ai_summary(extracted)
        assert len(s) == 200

    def test_short_summary_ignored(self):
        """短于 100 字的 summary 视为无效，返回空字符串。"""
        extracted = {"airline_name": None, "metrics": {}, "trend": [], "summary": "too short"}
        s = get_ai_summary(extracted)
        assert s == ""

    def test_empty_summary_returns_empty(self):
        """空 summary 返回空字符串（无 Mock 回退）。"""
        extracted = {"airline_name": "中国南方航空", "metrics": {}, "trend": [], "summary": ""}
        s = get_ai_summary(extracted)
        assert s == ""