# -*- coding: utf-8 -*-
"""
Streamlit UI 组件模块 — 仪表盘风格的渲染组件和自定义 CSS。
"""

import re
import streamlit as st


# =============================================================================
# 全局 CSS — 仪表盘风格
# =============================================================================

APP_CSS = """
<style>
    /* ---- 导入字体 ---- */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

    /* ---- 全局 ---- */
    html, body, [class*="css"] {
        font-family: 'Inter', 'Microsoft YaHei', 'PingFang SC', sans-serif;
    }
    [data-testid="stAppViewContainer"] { background: #f1f5f9; }
    [data-testid="stHeader"] { background: transparent; }
    section[data-testid="stSidebar"] { background: #ffffff; border-right: 1px solid #e2e8f0; }
    .main .block-container { padding: 1rem 2rem; max-width: 100%; }

    /* ---- 文件上传区 ---- */
    [data-testid="stFileUploader"] {
        background: #ffffff !important;
        border: 2px dashed #cbd5e1 !important;
        border-radius: 8px !important;
        padding: 0.5rem 1rem !important;
        transition: border-color 0.2s !important;
    }
    [data-testid="stFileUploader"]:hover { border-color: #22c55e !important; }
    [data-testid="stFileUploaderDropzone"] { min-height: 48px !important; }

    /* ---- KPI 卡片 ---- */
    .kpi-grid {
        display: grid;
        grid-template-columns: repeat(4, 1fr);
        gap: 0.6rem;
        margin-bottom: 1rem;
    }
    @media (max-width: 900px) { .kpi-grid { grid-template-columns: repeat(3, 1fr); } }
    @media (max-width: 600px) { .kpi-grid { grid-template-columns: repeat(2, 1fr); } }

    .kpi-scorecard {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 8px;
        padding: 0.7rem 0.9rem;
        box-shadow: 0 1px 2px rgba(0,0,0,0.04);
        transition: box-shadow 0.15s;
    }
    .kpi-scorecard:hover { box-shadow: 0 4px 12px rgba(0,0,0,0.08); }
    .kpi-scorecard .kpi-label {
        font-size: 0.7rem; color: #64748b; font-weight: 600;
        text-transform: uppercase; letter-spacing: 0.04em; margin-bottom: 0.2rem;
    }
    .kpi-scorecard .kpi-value { font-size: 1.2rem; font-weight: 700; color: #0f172a; }

    /* ---- 运营指标 ---- */
    .ops-metric-row { display: flex; gap: 0.5rem; flex-wrap: wrap; margin: 0.3rem 0; }
    .ops-metric {
        background: #eff6ff; border: 1px solid #dbeafe; border-radius: 6px;
        padding: 0.4rem 0.6rem; text-align: center; flex: 1; min-width: 80px;
    }
    .ops-metric .val { font-size: 0.95rem; font-weight: 700; color: #1e40af; }
    .ops-metric .lbl { font-size: 0.62rem; color: #3b82f6; font-weight: 600; }

    /* ---- 分析报告卡片 ---- */
    .report-card {
        background: #ffffff; border: 1px solid #e2e8f0; border-radius: 10px;
        padding: 1.2rem 1.4rem; box-shadow: 0 1px 3px rgba(0,0,0,0.04);
        line-height: 1.8; font-size: 0.85rem; color: #334155;
        max-height: 70vh; overflow-y: auto;
    }
    .report-card h2, .report-card h3 {
        color: #166534; font-weight: 700; margin: 1rem 0 0.5rem 0;
        border-left: 3px solid #22c55e; padding-left: 0.6rem;
    }
    .report-card h2 { font-size: 1rem; }
    .report-card h3 { font-size: 0.9rem; }
    .report-card hr { border: none; border-top: 1px solid #e2e8f0; margin: 0.8rem 0; }
    .report-card strong { color: #0f172a; }
    .report-card table { width: 100%; border-collapse: collapse; margin: 0.5rem 0; font-size: 0.8rem; }
    .report-card th {
        background: #f0fdf4; font-weight: 600; text-align: left;
        padding: 0.35rem 0.5rem; border: 1px solid #d1d5db; color: #166534;
    }
    .report-card td { padding: 0.3rem 0.5rem; border: 1px solid #e5e7eb; }

    /* ---- 占位引导页 ---- */
    .placeholder-card {
        background: #ffffff; border: 1px solid #e2e8f0; border-radius: 12px;
        padding: 3rem 2rem; text-align: center;
    }
    .placeholder-card .icon { font-size: 3rem; margin-bottom: 1rem; }
    .placeholder-card .title { font-size: 1.1rem; font-weight: 700; color: #1e293b; }
    .placeholder-card .subtitle { font-size: 0.85rem; color: #64748b; margin-top: 0.4rem; }

    /* ---- 侧边栏 ---- */
    section[data-testid="stSidebar"] .stMarkdown { font-size: 0.85rem; }
    section[data-testid="stSidebar"] button { font-size: 0.8rem !important; }

    /* ---- Streamlit 原生覆盖 ---- */
    .stDivider { margin: 0.8rem 0 !important; }
    [data-testid="stStatus"] p { color: #0f172a !important; font-weight: 500 !important; }
</style>
"""

# =============================================================================
# 注入函数
# =============================================================================

def inject_css():
    """注入自定义 CSS。"""
    st.markdown(APP_CSS, unsafe_allow_html=True)


def inject_js():
    """注入自定义 JS（当前为空，保留扩展点）。"""
    pass


# =============================================================================
# KPI 卡片
# =============================================================================

_KPI_ITEMS = [
    ("营业收入",   "revenue",          "百万元"),
    ("净利润",     "net_profit",       "百万元"),
    ("营业成本",   "operating_cost",   "百万元"),
    ("航油成本",   "fuel_cost",        "百万元"),
    ("机队规模",   "fleet_size",       "架"),
    ("客座率",     "load_factor",      "%"),
    ("旅客运输量", "passenger_volume", "万人次"),
    ("总资产",     "total_assets",     "百万元"),
    ("资产负债率", "debt_ratio",       "%"),
    ("研发投入",   "rd_expense",       "百万元"),
    ("ASK",        "ask",              "百万座公里"),
    ("RPK",        "rpk",              "百万客公里"),
]


def render_kpi_cards(extracted_data: dict = None):
    """渲染 4 列 KPI 卡片网格。"""
    metrics = (extracted_data or {}).get("metrics", {})

    html = '<div class="kpi-grid">'
    for label, key, unit in _KPI_ITEMS:
        value = metrics.get(key) if metrics else None
        if value is None:
            display = "—"
        elif isinstance(value, (int, float)):
            if unit == "百万元" and abs(value) >= 1000:
                display = f"{value/100:,.2f} 亿"
            elif unit in ("%",):
                display = f"{value:.1f}%"
            else:
                display = f"{value:,.0f}"
        else:
            display = str(value)

        html += (
            f'<div class="kpi-scorecard">'
            f'<div class="kpi-label">{label}</div>'
            f'<div class="kpi-value">{display}</div>'
            f'</div>'
        )
    html += '</div>'
    st.markdown(html, unsafe_allow_html=True)


# =============================================================================
# 运营指标
# =============================================================================

def render_ops_metrics(extracted_data: dict = None):
    """渲染运营效率指标行。"""
    from extraction import safe_get

    metrics = (extracted_data or {}).get("metrics", {})
    if not metrics:
        return

    ops = [
        ("可用座公里", safe_get(metrics, "ask"), "百万座公里"),
        ("收入客公里", safe_get(metrics, "rpk"), "百万客公里"),
        ("客运量",     safe_get(metrics, "passenger_volume"), "万人次"),
        ("资产负债率", safe_get(metrics, "debt_ratio"), "%"),
    ]

    st.markdown('<div class="ops-metric-row">', unsafe_allow_html=True)
    for name, val, unit in ops:
        if isinstance(val, (int, float)):
            dv = f"{val:,.0f}"
        elif val and val != "N/A":
            dv = str(val)
        else:
            dv = "—"
        st.markdown(
            f'<div class="ops-metric"><div class="val">{dv}</div>'
            f'<div class="lbl">{name} ({unit})</div></div>',
            unsafe_allow_html=True,
        )
    st.markdown('</div>', unsafe_allow_html=True)


# =============================================================================
# 占位引导页
# =============================================================================

def render_placeholder():
    """未上传文件时的引导页面。"""
    st.markdown("""
    <div class="placeholder-card">
        <div class="icon">📊</div>
        <div class="title">上传航空公司年报 PDF 开始分析</div>
        <div class="subtitle">通义千问 AI 将自动提取核心财务数据、生成深度分析报告</div>
        <div style="margin-top:1.5rem;display:flex;justify-content:center;gap:2rem;font-size:0.8rem;color:#64748b;">
            <div>✅ 支持 PDF</div>
            <div>✅ 12 项财务指标</div>
            <div>✅ PDF/Word/Excel 导出</div>
            <div>✅ 历史对比</div>
        </div>
    </div>
    """, unsafe_allow_html=True)


# =============================================================================
# 文件状态条
# =============================================================================

def render_file_status_bar(filename: str, file_size_mb: float):
    """渲染文件状态条。"""
    st.markdown(
        f'<div class="file-status-bar">'
        f'<span>📊</span>'
        f'<span style="flex:1;font-weight:500;">{filename}</span>'
        f'<span style="color:#64748b;font-size:0.78rem;">{file_size_mb:.1f} MB</span>'
        f'</div>',
        unsafe_allow_html=True,
    )


# =============================================================================
# 报告文本清洗
# =============================================================================

def clean_report_text(text: str) -> str:
    """清洗 AI 报告文本，转换 Markdown 格式。"""
    clean = re.sub(r'={3,}', '', text)
    clean = re.sub(r'-{4,}', '', clean)
    clean = re.sub(r'(?m)^(一、|二、|三、|四、|五、)(.+)', r'## \1\2', clean)
    clean = re.sub(r'(?m)^(\d+\.\d+) (.+)', r'### \1 \2', clean)
    clean = re.sub(r'(?m)^[•◦▪▸] ', '- ', clean)
    return clean
