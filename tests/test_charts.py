# -*- coding: utf-8 -*-
"""测试图表构建模块。"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
import pandas as pd
from charts import build_trend_charts, _find_column


@pytest.fixture
def sample_df():
    return pd.DataFrame({
        "年份": [2020, 2021, 2022, 2023, 2024],
        "营业收入（百万元）": [74500, 89200, 105600, 129400, 139941],
        "净利润（百万元）": [-12850, -7800, -5900, -4320, -1633],
        "旅客运输量（万人次）": [6800, 8100, 9400, 12740, 14320],
        "客座率（%）": [70.6, 73.8, 77.2, 84.1, 85.86],
        "机队规模（架）": [725, 758, 792, 845, 877],
        "研发投入（百万元）": [1800, 2200, 2850, 3790, 4380],
    })


class TestFindColumn:
    def test_exact_match(self, sample_df):
        assert _find_column(sample_df, ["年份"]) == "年份"

    def test_alternative_name(self, sample_df):
        assert _find_column(sample_df, ["xxx", "年份"]) == "年份"

    def test_no_match(self, sample_df):
        assert _find_column(sample_df, ["nonexistent"]) == ""


class TestBuildTrendCharts:
    def test_basic_charts(self, sample_df):
        fig1, fig2, fig3 = build_trend_charts(sample_df)
        assert fig1 is not None
        assert fig2 is not None
        assert fig3 is not None

    def test_chart_with_airline_name(self, sample_df):
        fig1, _, _ = build_trend_charts(sample_df, airline_name="测试航空")
        assert "测试航空" in fig1.layout.title.text

    def test_chart_with_year_range(self, sample_df):
        fig1, _, _ = build_trend_charts(sample_df, year_range=(2022, 2024))
        assert "2022-2024" in fig1.layout.title.text

    def test_empty_df(self):
        fig1, fig2, fig3 = build_trend_charts(pd.DataFrame())
        assert fig1 is None

    def test_none_df(self):
        fig1, fig2, fig3 = build_trend_charts(None)
        assert fig1 is None

    def test_missing_revenue_column(self):
        df = pd.DataFrame({"年份": [2024], "净利润（百万元）": [100]})
        fig1, fig2, fig3 = build_trend_charts(df)
        assert fig1 is None  # 缺少收入列

    def test_fig1_data_traces(self, sample_df):
        fig1, _, _ = build_trend_charts(sample_df)
        # 应该有 2 个 trace: 柱状图(营业收入) + 折线图(净利润)
        assert len(fig1.data) == 2
