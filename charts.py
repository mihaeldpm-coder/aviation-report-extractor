# -*- coding: utf-8 -*-
"""
Plotly 图表构建模块
-------------------
根据趋势数据 DataFrame 生成三张交互式组合图表：
  1. 营业收入 + 净利润（双轴柱线图）
  2. 旅客运输量 + 客座率趋势
  3. 机队规模 + 研发投入
"""

import logging
import plotly.graph_objects as go
from plotly.subplots import make_subplots

logger = logging.getLogger("aviation_extractor.charts")


def build_trend_charts(df, airline_name: str = "", year_range: tuple = None):
    """
    根据趋势数据 DataFrame 构建三张 Plotly 组合图表。

    图表说明：
      - 图1: 营业收入柱状图 + 净利润折线图（双 Y 轴）
      - 图2: 旅客运输量面积图 + 客座率虚线（双 Y 轴）
      - 图3: 机队规模柱状图 + 研发投入折线（双 Y 轴）

    Parameters
    ----------
    df : pd.DataFrame
        包含年份和财务数据的 DataFrame。
    airline_name : str
        航空公司名称，用于图表标题。
    year_range : tuple of (int, int) or None
        年份范围，默认从数据中自动推断。

    Returns
    -------
    tuple of (fig1, fig2, fig3)
        三张 Plotly Figure 对象。对应数据缺失时返回 None。
    """
    if df is None or df.empty:
        logger.warning("图表数据为空，无法构建图表")
        return None, None, None

    # 动态检测列名（兼容中英文字段名）
    year_col      = _find_column(df, ["年份", "year", "Year"])
    revenue_col   = _find_column(df, ["营业收入", "revenue", "营业收入（百万元）"])
    profit_col    = _find_column(df, ["净利润", "net_profit", "净利润（百万元）"])
    passenger_col = _find_column(df, ["旅客运输量", "passengers", "旅客运输量（万人次）"])
    load_col      = _find_column(df, ["客座率", "load_factor", "客座率（%）"])
    fleet_col     = _find_column(df, ["机队规模", "fleet", "机队规模（架）"])
    rd_col        = _find_column(df, ["研发投入", "rd_expense", "研发投入（百万元）"])

    # 最基本的图和列必须存在
    if not all([year_col, revenue_col, profit_col]):
        logger.warning(
            "缺少必要的图表列: year=%s, revenue=%s, profit=%s",
            year_col, revenue_col, profit_col,
        )
        return None, None, None

    # 标题后缀
    title_suffix = f" — {airline_name}" if airline_name else ""

    # 年份标签
    if year_range:
        yr_start, yr_end = year_range
    else:
        yr_start, yr_end = df[year_col].min(), df[year_col].max()
    yr_label = f"（{yr_start}-{yr_end}）"

    # ------------------------------------------------------------------
    # 图1: 营业收入 + 净利润（双轴柱线图）
    # ------------------------------------------------------------------
    fig1 = make_subplots(specs=[[{"secondary_y": True}]])
    fig1.add_trace(
        go.Bar(
            x=df[year_col], y=df[revenue_col],
            name="营业收入",
            marker_color="#2E7D32",
            text=df[revenue_col], textposition="outside",
            hovertemplate="%{y:,}",
        ),
        secondary_y=False,
    )
    fig1.add_trace(
        go.Scatter(
            x=df[year_col], y=df[profit_col],
            name="净利润",
            mode="lines+markers+text",
            line=dict(color="#dc2626", width=3),
            marker=dict(size=10, color="#dc2626"),
            text=df[profit_col], textposition="top center",
            hovertemplate="%{y:,}",
        ),
        secondary_y=True,
    )
    fig1.update_layout(
        title=dict(
            text=f"营业收入与净利润{yr_label}{title_suffix}",
            font=dict(size=16, color="#1e293b"),
        ),
        height=360, margin=dict(t=50, b=20, l=40, r=40),
        hovermode="x unified", template="plotly_white",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    fig1.update_yaxes(showgrid=True, gridcolor="#e8f5e9", secondary_y=False)
    fig1.update_yaxes(showgrid=False, secondary_y=True)
    fig1.update_xaxes(dtick=1)

    # ------------------------------------------------------------------
    # 图2: 旅客运输量 + 客座率趋势（双轴面积/折线图）
    # ------------------------------------------------------------------
    if passenger_col and load_col:
        fig2 = make_subplots(specs=[[{"secondary_y": True}]])
        fig2.add_trace(
            go.Scatter(
                x=df[year_col], y=df[passenger_col],
                name="旅客运输量",
                mode="lines+markers",
                line=dict(color="#1B5E20", width=3),
                marker=dict(size=10),
                fill="tozeroy", fillcolor="rgba(46,125,50,0.08)",
                hovertemplate="%{y:,}",
            ),
            secondary_y=False,
        )
        fig2.add_trace(
            go.Scatter(
                x=df[year_col], y=df[load_col],
                name="客座率",
                mode="lines+markers",
                line=dict(color="#16a34a", width=3, dash="dot"),
                marker=dict(size=10, symbol="diamond"),
                hovertemplate="%{y}%",
            ),
            secondary_y=True,
        )
        fig2.update_layout(
            title=dict(
                text=f"旅客运输量与客座率趋势{yr_label}{title_suffix}",
                font=dict(size=16, color="#1e293b"),
            ),
            height=360, margin=dict(t=50, b=20, l=40, r=40),
            hovermode="x unified", template="plotly_white",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        )
        fig2.update_yaxes(showgrid=True, gridcolor="#e8f5e9", secondary_y=False)
        fig2.update_yaxes(showgrid=False, secondary_y=True, range=[65, 90])
        fig2.update_xaxes(dtick=1)
    else:
        fig2 = None

    # ------------------------------------------------------------------
    # 图3: 机队规模 + 研发投入（双轴柱线图）
    # ------------------------------------------------------------------
    if fleet_col and rd_col:
        fig3 = make_subplots(specs=[[{"secondary_y": True}]])
        fig3.add_trace(
            go.Bar(
                x=df[year_col], y=df[fleet_col],
                name="机队规模",
                marker_color="#1B5E20",
                text=df[fleet_col], textposition="inside",
                hovertemplate="%{y}",
            ),
            secondary_y=False,
        )
        fig3.add_trace(
            go.Scatter(
                x=df[year_col], y=df[rd_col],
                name="研发投入",
                mode="lines+markers",
                line=dict(color="#f59e0b", width=3),
                marker=dict(size=10, color="#f59e0b"),
                hovertemplate="%{y:,}",
            ),
            secondary_y=True,
        )
        fig3.update_layout(
            title=dict(
                text=f"机队规模与研发投入{yr_label}{title_suffix}",
                font=dict(size=16, color="#1e293b"),
            ),
            height=360, margin=dict(t=50, b=20, l=40, r=40),
            hovermode="x unified", template="plotly_white",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        )
        fig3.update_yaxes(showgrid=True, gridcolor="#e8f5e9", secondary_y=False)
        fig3.update_yaxes(showgrid=False, secondary_y=True)
        fig3.update_xaxes(dtick=1)
    else:
        fig3 = None

    return fig1, fig2, fig3


# ===========================================================================
# 内部工具函数
# ===========================================================================

def _find_column(df, candidates: list) -> str:
    """
    在 DataFrame 中查找第一个匹配的列名。

    用于兼容 AI 返回的不同字段名写法。

    Parameters
    ----------
    df : pd.DataFrame
        待搜索的 DataFrame。
    candidates : list of str
        候选列名列表，按优先级排序。

    Returns
    -------
    str
        匹配到的列名，找不到返回空字符串。
    """
    for col in candidates:
        if col in df.columns:
            return col
    return ""
