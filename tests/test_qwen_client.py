# -*- coding: utf-8 -*-
"""测试通义千问 API 客户端。"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import json
from unittest.mock import patch, MagicMock
import pytest
from qwen_client import _parse_qwen_response, _normalize_qwen_output, QWEN_SYSTEM_PROMPT


class TestParseQwenResponse:
    def test_valid_json_response(self):
        raw = json.dumps({
            "airline_name": "中国东方航空",
            "report_year": 2024,
            "metrics": {"revenue": 139941, "net_profit": -1633},
            "trend": [],
            "summary": "这是一份测试报告" * 10,
        })
        result = _parse_qwen_response(raw)
        assert result["airline_name"] == "中国东方航空"
        assert result["year"] == 2024
        assert result["metrics"]["revenue"] == 139941

    def test_json_with_markdown_wrapper(self):
        summary = "这是一份测试报告内容" * 5
        raw = f'```json\n{{"airline_name": "国航", "report_year": 2024, "metrics": {{"revenue": 100}}, "trend": [], "summary": "{summary}"}}\n```'
        result = _parse_qwen_response(raw)
        assert result["airline_name"] == "国航"

    def test_plain_text_fallback(self):
        raw = "这是一份纯文本分析报告，没有JSON格式。" * 10
        result = _parse_qwen_response(raw)
        assert result["airline_name"] is None
        assert result["metrics"] == {}
        assert "没有JSON格式" in result["summary"]

    def test_invalid_json_fallback(self):
        raw = '{"broken": json' + "报告内容" * 20
        result = _parse_qwen_response(raw)
        # 应该回退到纯文本模式
        assert len(result["summary"]) > 0

    def test_empty_metrics_to_none(self):
        raw = json.dumps({
            "airline_name": None,
            "report_year": None,
            "metrics": None,
            "trend": [],
            "summary": "测试" * 10,
        })
        result = _parse_qwen_response(raw)
        assert result["metrics"] == {}

    def test_missing_fields(self):
        raw = json.dumps({"airline_name": "东航"})
        result = _parse_qwen_response(raw)
        assert result["metrics"] == {}
        assert result["summary"] == ""


class TestNormalizeQwenOutput:
    def test_full_output(self):
        data = {
            "airline_name": "中国东方航空",
            "report_year": 2024,
            "metrics": {
                "revenue": 139941, "operating_cost": 125830,
                "net_profit": -1633, "fuel_cost": 43690,
                "rd_expense": 4380, "fleet_size": 877,
                "passenger_volume": 14320, "load_factor": 85.86,
                "ask": 316931, "rpk": 272104,
                "total_assets": 301200, "debt_ratio": 76.8,
            },
            "trend": [{"年份": 2024, "营业收入（百万元）": 139941}],
            "summary": "报告内容",
        }
        result = _normalize_qwen_output(data)
        assert result["airline_name"] == "中国东方航空"
        assert result["metrics"]["revenue"] == 139941
        assert result["metrics"]["load_factor"] == 85.86
        assert len(result["trend"]) == 1
        assert result["summary"] == "报告内容"


class TestSystemPrompt:
    def test_prompt_contains_json_instruction(self):
        assert "JSON" in QWEN_SYSTEM_PROMPT

    def test_prompt_contains_metrics_fields(self):
        assert "revenue" in QWEN_SYSTEM_PROMPT
        assert "net_profit" in QWEN_SYSTEM_PROMPT
        assert "load_factor" in QWEN_SYSTEM_PROMPT

    def test_prompt_requests_risk_analysis(self):
        assert "套保" in QWEN_SYSTEM_PROMPT
        assert "风险" in QWEN_SYSTEM_PROMPT
