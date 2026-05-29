# -*- coding: utf-8 -*-
"""UI 组件 —— 可复用的 Streamlit 渲染组件和自定义样式。"""

import re
import streamlit as st


# ═══════════════════════════════════════════
# 自定义 CSS 样式
# ═══════════════════════════════════════════

APP_CSS = """
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
    html, body, [class*="css"] { font-family: 'Inter', 'Microsoft YaHei', 'PingFang SC', -apple-system, sans-serif; }
    [data-testid="stAppViewContainer"] { background: #e8f0fe; }
    [data-testid="stHeader"] { background: transparent; }
    .main .block-container { padding: 0.5rem 1.4rem; max-width: 100%; }

    /* 标题 */
    .app-title { font-size: 1.3rem; font-weight: 700; text-align: left; margin: 0; color: #1a5c2a; }
    .app-subtitle { text-align: left; color: #1e293b; font-size: 0.80rem; margin: 0; }

    /* 文件上传区 */
    [data-testid="stFileUploader"] { background: #ffffff !important; border: 1px solid #bcc3cb !important; border-radius: 8px !important; padding: 0.35rem 0.8rem !important; margin-bottom: 0 !important; box-shadow: 0 2px 8px rgba(0,0,0,0.06) !important; }
    [data-testid="stFileUploader"] label,
    [data-testid="stFileUploader"] span,
    [data-testid="stFileUploader"] p { color: #0f172a !important; font-weight: 500 !important; }
    [data-testid="stFileUploader"]:hover { border-color: #4CAF50 !important; box-shadow: 0 2px 12px rgba(0,0,0,0.10) !important; }
    [data-testid="stFileUploaderDropzone"] { padding: 0.4rem !important; min-height: 52px !important; }
    [data-testid="stFileUploaderDropzone"] p { font-size: 0.88rem !important; color: #1e293b !important; font-weight: 500 !important; }

    .file-status-bar { display: flex; align-items: center; gap: 0.8rem; background: #ffffff; border: 1px solid #d0d5d9; border-radius: 6px; padding: 0.35rem 0.8rem; font-size: 0.82rem; color: #1e293b; margin-bottom: 0.4rem; }

    /* KPI 卡片 */
    .kpi-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(115px, 1fr)); gap: 0.4rem; margin: 0.3rem 0 0.5rem 0; }
    .kpi-scorecard { background: #ffffff; border: 1px solid #dde1e5; border-radius: 6px; padding: 0.45rem 0.65rem; box-shadow: 0 1px 3px rgba(0,0,0,0.04); }
    .kpi-scorecard .kpi-label { font-size: 0.68rem; color: #1e293b; font-weight: 600; text-transform: uppercase; letter-spacing: 0.03em; margin-bottom: 0.12rem; }
    .kpi-scorecard .kpi-value { font-size: 1.1rem; font-weight: 700; color: #0f172a; }

    /* 运营指标 */
    .ops-metric-row { display: flex; gap: 0.4rem; flex-wrap: wrap; margin: 0.2rem 0; }
    .ops-metric { background: #dbeafe; border-radius: 5px; padding: 0.35rem 0.45rem; text-align: center; flex: 1; min-width: 72px; }
    .ops-metric .val { font-size: 0.9rem; font-weight: 700; color: #1e40af; }
    .ops-metric .lbl { font-size: 0.62rem; color: #3b82f6; font-weight: 600; }

    /* 报告卡片 */
    .report-card { background: #ffffff; border: 1px solid #dde1e5; border-radius: 8px; padding: 1rem 1.2rem; box-shadow: 0 1px 4px rgba(0,0,0,0.04); line-height: 1.75; font-size: 0.88rem; color: #1e293b; }
    .report-card h2, .report-card h3 { color: #166534; font-weight: 700; margin: 0.8rem 0 0.4rem 0; border-left: 3px solid #3b8b3b; padding-left: 0.5rem; }
    .report-card h2 { font-size: 1.05rem; } .report-card h3 { font-size: 0.92rem; }
    .report-card hr { border: none; border-top: 1px solid #dde1e5; margin: 0.7rem 0; }
    .report-card strong { color: #0f172a; font-weight: 700; }
    .report-card table { width: 100%; border-collapse: collapse; margin: 0.5rem 0; font-size: 0.82rem; }
    .report-card th { background: #e8f0e8; font-weight: 600; text-align: left; padding: 0.3rem 0.45rem; border: 1px solid #d0d5d9; color: #1e293b; }
    .report-card td { padding: 0.25rem 0.45rem; border: 1px solid #e0e5e1; color: #1e293b; }

    .subtle-warning { background: #f1f5f9; border: 1px solid #cbd5e1; border-radius: 4px; padding: 0.25rem 0.5rem; font-size: 0.75rem; color: #1e293b; text-align: center; }

    /* Streamlit 原生元素 */
    [data-testid="stStatus"] p,
    [data-testid="stStatus"] span,
    [data-testid="stStatus"] div { color: #0f172a !important; font-size: 0.88rem !important; font-weight: 500 !important; }
    .stMarkdown p,
    .stMarkdown span { color: #0f172a !important; }
    .stAlert { border-radius: 6px !important; margin-bottom: 0.3rem !important; }
    .stAlert p, .stAlert div, .stAlert span { color: #1e293b !important; font-size: 0.84rem !important; }
    [data-baseweb="tab-highlight"] { background-color: #2E7D32 !important; }
    button[data-baseweb="tab"] { color: #0f172a !important; font-weight: 500 !important; }
    button[data-baseweb="tab"][aria-selected="true"] { color: #2E7D32 !important; font-weight: 700 !important; }
    .stProgress > div > div > div > div { background: linear-gradient(90deg, #2E7D32, #4CAF50) !important; border-radius: 4px !important; }

    /* 展开区域 */
    [data-testid="stExpander"] { margin-bottom: 0.3rem !important; }
    [data-testid="stExpander"] summary { padding: 0.35rem 0.6rem !important; font-size: 0.84rem !important; font-weight: 600 !important; color: #1e293b !important; }

    /* Caption */
    .stCaption { font-size: 0.82rem !important; margin-bottom: 0.2rem !important; color: #1e293b !important; }

    /* 分割线 */
    hr { margin: 0.4rem 0 !important; border-color: #dde1e5 !important; }

    /* 占位卡片 */
    .placeholder-card { display: flex; flex-direction: column; align-items: center; justify-content: center; height: 320px; background: #ffffff; border: 1px solid #dde1e5; border-radius: 10px; }
    .placeholder-card .icon { font-size: 2.4rem; margin-bottom: 0.4rem; opacity: 0.5; }
    .placeholder-card .title { font-size: 0.95rem; font-weight: 600; color: #1e293b; }
    .placeholder-card .subtitle { font-size: 0.82rem; color: #1e293b; }

    /* 按钮 */
    [data-testid="baseButton-secondary"] {
        padding: 0.35rem 1rem !important;
        font-size: 0.85rem !important;
        font-weight: 600 !important;
        border-radius: 8px !important;
        border: 1px solid #cbd5e1 !important;
        background: #ffffff !important;
        color: #1e293b !important;
        transition: all 0.2s ease !important;
    }
    [data-testid="baseButton-secondary"]:hover {
        border-color: #059669 !important;
        color: #059669 !important;
        background: #ecfdf5 !important;
        box-shadow: 0 2px 8px rgba(5,150,105,0.15) !important;
        transform: translateY(-1px);
    }
    .stDownloadButton button {
        padding: 0.4rem 0.8rem !important;
        font-size: 0.82rem !important;
        font-weight: 600 !important;
        border-radius: 8px !important;
        border: 1px solid #cbd5e1 !important;
        background: #ffffff !important;
        color: #1e293b !important;
        transition: all 0.2s ease !important;
    }
    .stDownloadButton button:hover {
        border-color: #059669 !important;
        color: #059669 !important;
        background: #ecfdf5 !important;
        box-shadow: 0 2px 8px rgba(5,150,105,0.15) !important;
        transform: translateY(-1px);
    }
    .stDownloadButton button p { font-size: 0.82rem !important; color: #1e293b !important; }
    .stDownloadButton button:hover p { color: #059669 !important; }

    /* 隐藏 Streamlit 默认元素 */
    footer { visibility: hidden; } #MainMenu { visibility: hidden; }
    [data-testid="stDecoration"] { display: none; }

    /* 移动端 */
    @media (max-width: 768px) {
        .main .block-container { padding: 0.3rem 0.6rem; }
        .kpi-grid { grid-template-columns: repeat(2, 1fr); }
        .report-card { padding: 0.7rem; font-size: 0.84rem; }
    }
</style>
"""


def inject_css():
    """注入全局自定义 CSS 样式。"""
    st.markdown(APP_CSS, unsafe_allow_html=True)


def inject_js():
    """注入 JS 将 Streamlit 英文 UI 文字替换为中文。"""
    st.markdown(
        """<script>(function(){function t(){var bs=document.querySelectorAll("button");bs.forEach(function(e){if(e.innerText.indexOf("Browse")>=0){e.childNodes.forEach(function(n){if(n.nodeType===3&&n.textContent.indexOf("Browse")>=0)n.textContent=n.textContent.replace("Browse files","上传文档").replace("Browse","浏览");});}});var ups=document.querySelectorAll("[data-testid=stFileUploader]");ups.forEach(function(e){e.innerHTML=e.innerHTML.replace(/Drag and drop file here/g,"拖拽文件到此处").replace(/Limit 200MB per file/g,"单文件限制200MB");});}new MutationObserver(t).observe(document.body,{childList:true,subtree:true});setTimeout(t,500);})();</script>""",
        unsafe_allow_html=True,
    )


def render_kpi_cards(extracted_data: dict):
    """渲染 4 个 KPI 关键指标卡片。"""
    from extraction import safe_get, format_metric_value

    ext = extracted_data or {}
    metrics = ext.get("metrics", {}) if isinstance(ext, dict) else {}

    kpi_items = [
        ("营业收入", safe_get(metrics, "revenue"), "百万元",
         lambda v: format_metric_value(v, "百万元")),
        ("归母净利润", safe_get(metrics, "net_profit"), "百万元",
         lambda v: format_metric_value(v, "百万元")),
        ("客座率", safe_get(metrics, "load_factor"), "%",
         lambda v: f"{v}%" if isinstance(v, (int, float)) else str(v) if v else "—"),
        ("机队规模", safe_get(metrics, "fleet_size"), "架",
         lambda v: f"{v:,}" if isinstance(v, (int, float)) else str(v) if v else "—"),
    ]

    st.markdown('<div class="kpi-grid">', unsafe_allow_html=True)
    for label, value, unit, fmt in kpi_items:
        display = fmt(value) if value is not None else "—"
        st.markdown(
            f'<div class="kpi-scorecard">'
            f'<div class="kpi-label">{label}</div>'
            f'<div class="kpi-value">{display} '
            f'<span style="font-size:0.6rem;font-weight:400;color:#1e293b;">{unit}</span></div>'
            f'</div>',
            unsafe_allow_html=True,
        )
    st.markdown('</div>', unsafe_allow_html=True)


def render_ops_metrics(extracted_data: dict):
    """渲染航司运营指标（ASK、RPK、客运量、资产负债率）。"""
    from extraction import safe_get

    ext = extracted_data or {}
    metrics = ext.get("metrics", {}) if isinstance(ext, dict) else {}

    ops = [
        ("ASK", safe_get(metrics, "ask"), "百万座公里"),
        ("RPK", safe_get(metrics, "rpk"), "百万客公里"),
        ("客运量", safe_get(metrics, "passenger_volume"), "万人次"),
        ("资产负债率", safe_get(metrics, "debt_ratio"), "%"),
    ]

    st.markdown('<div class="ops-metric-row">', unsafe_allow_html=True)
    for nm, val, un in ops:
        if isinstance(val, (int, float)):
            dv = f"{val:,.0f}"
        elif val and val != "N/A":
            dv = str(val)
        else:
            dv = "—"
        st.markdown(
            f'<div class="ops-metric"><div class="val">{dv}</div>'
            f'<div class="lbl">{nm} ({un})</div></div>',
            unsafe_allow_html=True,
        )
    st.markdown('</div>', unsafe_allow_html=True)


def render_placeholder():
    """渲染未上传文件时的占位引导界面。"""
    left_col, right_col = st.columns([40, 60], gap="small")

    with left_col:
        st.markdown(
            """
            <div class="placeholder-card">
                <div class="icon">📄</div>
                <div class="title">请在上方上传航空年报 PDF</div>
                <div class="subtitle">以启动 AI 自动提取...</div>
                <div style="margin-top:1rem;font-size:0.75rem;color:#1e293b;">
                    支持格式：PDF &nbsp;|&nbsp; 文件大小限制：200MB<br>
                    适用于上市航司年度报告
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with right_col:
        st.markdown("""
        <div style="background:#ffffff;border:1px solid #dde1e5;border-radius:10px;padding:1.2rem 1.5rem;box-shadow:0 1px 4px rgba(0,0,0,0.03);">
            <div style="font-size:0.88rem;font-weight:600;color:#1e293b;margin-bottom:0.8rem;">📋 操作指引</div>
            <div style="display:flex;gap:0.8rem;margin-bottom:0.6rem;">
                <div style="background:#166534;color:#ffffff;width:24px;height:24px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-weight:700;font-size:0.75rem;flex-shrink:0;">1</div>
                <div><strong style="color:#0f172a;">上传年报</strong><br><span style="color:#1e293b;font-size:0.78rem;">将航空公司年度报告 PDF 拖拽至上方上传区域</span></div>
            </div>
            <div style="display:flex;gap:0.8rem;margin-bottom:0.6rem;">
                <div style="background:#166534;color:#ffffff;width:24px;height:24px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-weight:700;font-size:0.75rem;flex-shrink:0;">2</div>
                <div><strong style="color:#0f172a;">AI 深度提取</strong><br><span style="color:#1e293b;font-size:0.78rem;">通义千问大模型自动识别并提取核心财务数据与经营分析</span></div>
            </div>
            <div style="display:flex;gap:0.8rem;margin-bottom:0.6rem;">
                <div style="background:#166534;color:#ffffff;width:24px;height:24px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-weight:700;font-size:0.75rem;flex-shrink:0;">3</div>
                <div><strong style="color:#0f172a;">校验修正</strong><br><span style="color:#1e293b;font-size:0.78rem;">在 KPI 卡片中查看自动提取的数值</span></div>
            </div>
            <div style="display:flex;gap:0.8rem;">
                <div style="background:#166534;color:#ffffff;width:24px;height:24px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-weight:700;font-size:0.75rem;flex-shrink:0;">4</div>
                <div><strong style="color:#0f172a;">导出报告</strong><br><span style="color:#1e293b;font-size:0.78rem;">支持导出 PDF / Word / Excel 三种格式</span></div>
            </div>
        </div>
        """, unsafe_allow_html=True)


def render_file_status_bar(filename: str, file_size_mb: float):
    """渲染文件状态条。"""
    st.markdown(
        f'<div class="file-status-bar">'
        f'<span style="font-size:1.1rem;">📄</span>'
        f'<span style="flex:1;font-weight:500;color:#0f172a;">{filename}</span>'
        f'<span style="color:#0f172a;font-size:0.78rem;font-weight:500;">{file_size_mb:.1f} MB</span>'
        f'</div>',
        unsafe_allow_html=True,
    )


def clean_report_text(text: str) -> str:
    """清理报告文本格式，转换为可渲染的 Markdown。"""
    clean = re.sub(r'={3,}', '', text)
    clean = re.sub(r'-{4,}', '', clean)
    clean = re.sub(r'(?m)^(一、|二、|三、|四、|五、)(.+)', r'## \1\2', clean)
    clean = re.sub(r'(?m)^(\d+\.\d+) (.+)', r'### \1 \2', clean)
    clean = re.sub(r'(?m)^[•·] ', '- ', clean)
    return clean
