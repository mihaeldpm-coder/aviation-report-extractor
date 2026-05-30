# -*- coding: utf-8 -*-
"""
航空年报智能提取器 v4.0
======================
仪表盘风格布局：顶栏上传 → KPI 卡片墙 → 双栏（图表+报告）→ 导出和历史
"""

import time, logging
import streamlit as st

from config import get_config, setup_logging
from pdf_parser import extract_pdf_text, get_pdf_meta
from qwen_client import call_qwen_extraction
from extraction import (
    identify_airline, extract_structured_metrics,
    get_core_metrics_df, get_trend_data, get_ai_summary,
    safe_get, format_metric_value,
)
from charts import build_trend_charts
from export import generate_pdf_report, generate_word_report, generate_excel_report
from ui_components import (
    inject_css, inject_js,
    render_kpi_cards, render_ops_metrics,
    render_placeholder, render_file_status_bar,
    clean_report_text,
)

# =============================================================================
# 初始化
# =============================================================================

logger = setup_logging()
cfg = get_config()

# ---- 页面配置 ----
st.set_page_config(
    page_title="航空年报智能提取器",
    page_icon="✈️",
    layout="wide",
    initial_sidebar_state="auto",
)

inject_css()

# ---- Session State ----
_defaults = {
    "processed": False,
    "current_file_name": None,
    "file_bytes": None,
    "extracted_data": None,
    "api_success": False,
    "history": [],
    "airline_name": None,
}
for k, v in _defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v


# =============================================================================
# 函数定义
# =============================================================================

def _run_pipeline(uploaded_file):
    """四步处理管道"""
    with st.status("🔄 正在处理年报…", expanded=True) as status:
        try:
            st.write("📊 解析 PDF 文本…")
            pdf_text = extract_pdf_text(st.session_state.file_bytes)
            logger.info("PDF 提取完成: %d 字符", len(pdf_text))

            st.write("🤖 调用 AI 深度分析…")
            raw_data = call_qwen_extraction(
                file_bytes=st.session_state.file_bytes,
                pdf_text=pdf_text,
                file_name=uploaded_file.name,
            )

            st.write("📋 提取结构化数据…")
            structured = extract_structured_metrics(raw_data)
            airline = identify_airline(pdf_text, structured.get("airline") if structured else None)

            st.session_state.extracted_data = raw_data
            st.session_state.api_success = True
            st.session_state.airline_name = airline
            st.session_state.processed = True

            st.write("💾 保存分析记录…")
            _add_to_history(uploaded_file.name, airline, raw_data)

            status.update(label=f"✅ 分析完成 — {airline}", state="complete")
        except Exception as e:
            logger.exception("处理失败")
            status.update(label=f"❌ 处理失败: {e}", state="error")
            st.error(f"处理过程中发生错误: {e}")


def _add_to_history(filename, airline, data):
    st.session_state.history.insert(0, {
        "timestamp": time.time(),
        "filename": filename,
        "airline": airline,
        "extracted_data": data,
    })
    if len(st.session_state.history) > cfg["max_history"]:
        st.session_state.history = st.session_state.history[:cfg["max_history"]]


def _render_dashboard():
    """渲染分析结果仪表盘"""
    d = st.session_state.extracted_data
    airline = st.session_state.airline_name or "未知航司"
    fname = st.session_state.current_file_name
    year = (d or {}).get("year", "—")

    # ── 信息条 ──
    st.markdown(
        f'<div style="display:flex;align-items:center;gap:1rem;background:#ffffff;'
        f'border:1px solid #dde1e5;border-radius:8px;padding:0.7rem 1.2rem;margin-bottom:0.8rem;">'
        f'<span style="font-size:1.5rem;">✈️</span>'
        f'<span style="font-size:1.05rem;font-weight:700;color:#1a5c2a;">{airline}</span>'
        f'<span style="color:#64748b;font-size:0.85rem;">{year} 年报</span>'
        f'<span style="margin-left:auto;color:#94a3b8;font-size:0.8rem;">{fname}</span>'
        f'</div>',
        unsafe_allow_html=True,
    )

    # ── KPI 卡片墙 ──
    st.markdown('<div style="font-weight:600;color:#1e293b;margin-bottom:0.3rem;">📊 核心财务指标</div>', unsafe_allow_html=True)
    render_kpi_cards(d)

    # ── 双栏：左侧图表 + 右侧报告 ──
    left, right = st.columns([55, 45], gap="medium")

    with left:
        trend_df = get_trend_data(d)
        fig1, fig2, fig3 = build_trend_charts(trend_df, airline)
        for fig in [fig1, fig2, fig3]:
            if fig:
                st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
        if not any([fig1, fig2, fig3]):
            st.info("暂无趋势数据")

    with right:
        # 导出按钮
        st.markdown('<div style="font-weight:600;color:#1e293b;margin-bottom:0.5rem;">📥 导出报告</div>', unsafe_allow_html=True)
        c1, c2, c3 = st.columns(3)
        summary_text = get_ai_summary(d)
        base = (fname or "report").rsplit(".", 1)[0][:30]
        with c1:
            st.download_button("📄 PDF", data=generate_pdf_report(summary_text, fname),
                file_name=f"{base}_分析报告.pdf", mime="application/pdf", key="dl_pdf", use_container_width=True)
        with c2:
            st.download_button("📑 Word", data=generate_word_report(summary_text, fname),
                file_name=f"{base}_分析报告.docx",
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                key="dl_docx", use_container_width=True)
        with c3:
            m_df = get_core_metrics_df(d)
            t_df = get_trend_data(d)
            st.download_button("📊 Excel", data=generate_excel_report(m_df, t_df, summary_text),
                file_name=f"{base}_数据汇总.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                key="dl_xlsx", use_container_width=True)

        st.divider()

        # AI 分析报告
        st.markdown('<div style="font-weight:600;color:#1e293b;margin-bottom:0.5rem;">🤖 AI 深度分析报告</div>', unsafe_allow_html=True)
        clean = clean_report_text(summary_text)
        st.markdown(f'<div class="report-card">{clean}</div>', unsafe_allow_html=True)

    # ── 底部：历史对比（如果有 ≥ 2 条记录） ──
    if len(st.session_state.history) >= 2:
        st.divider()
        _render_history_comparison()


def _render_history_comparison():
    """渲染历史对比区域"""
    st.markdown("### 📊 历史对比")
    st.caption(f"共 {len(st.session_state.history)} 条记录，勾选 2 条以上开始对比")

    selected = []
    cols_check = st.columns(min(len(st.session_state.history), 5))
    for i, entry in enumerate(st.session_state.history):
        with cols_check[i % len(cols_check)]:
            ts = time.strftime("%m-%d %H:%M", time.localtime(entry["timestamp"]))
            label = f"{entry['airline'] or entry['filename'][:12]} | {ts}"
            if st.checkbox(label, key=f"hc_{i}", value=(i < 2)):
                selected.append(entry)

    if len(selected) < 2:
        return

    # KPI 并排
    kpi_cols = st.columns(len(selected))
    for idx, entry in enumerate(selected):
        with kpi_cols[idx]:
            st.caption(f"**{entry['airline'] or entry['filename'][:15]}**")
            render_kpi_cards(entry.get("extracted_data"))

    # 趋势图对比
    st.markdown("#### 营业收入 & 净利润对比")
    chart_cols = st.columns(min(len(selected), 3))
    for idx, entry in enumerate(selected[:3]):
        with chart_cols[idx]:
            td = get_trend_data(entry.get("extracted_data"))
            fig, _, _ = build_trend_charts(td, entry.get("airline") or "")
            if fig:
                st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})


def _render_sidebar():
    """渲染侧边栏：历史记录列表和 PDF 预览"""
    with st.sidebar:
        st.markdown("### 📚 分析历史")
        if not st.session_state.history:
            st.caption("暂无记录，上传 PDF 后自动保存")
        else:
            for i, entry in enumerate(st.session_state.history):
                ts = time.strftime("%m-%d %H:%M", time.localtime(entry["timestamp"]))
                with st.expander(f"{entry['airline'] or '未知航司'} — {ts}", expanded=(i == 0)):
                    st.caption(f"文件: {entry['filename']}")
                    if st.button("🔄 重新加载", key=f"reload_{i}"):
                        st.session_state.extracted_data = entry["extracted_data"]
                        st.session_state.airline_name = entry["airline"]
                        st.session_state.processed = True
                        st.rerun()
            if st.button("🗑️ 清空历史", use_container_width=True):
                st.session_state.history = []
                st.rerun()

        st.divider()

        # PDF 预览
        if st.session_state.processed and st.session_state.file_bytes:
            with st.expander("📸 PDF 预览", expanded=False):
                try:
                    from streamlit_pdf_viewer import pdf_viewer
                    pdf_viewer(st.session_state.file_bytes, height=300)
                except Exception:
                    st.caption("预览暂不可用")


# =============================================================================
# 页面渲染
# =============================================================================

# ---- 顶栏 ----
col_title, col_upload = st.columns([35, 65], gap="medium")
with col_title:
    st.markdown(
        '<div style="display:flex;align-items:center;gap:0.5rem;padding-top:0.5rem;">'
        '<span style="font-size:1.6rem;">✈️</span>'
        '<div>'
        '<div style="font-size:1.15rem;font-weight:700;color:#1a5c2a;">航空年报智能提取器</div>'
        '<div style="font-size:0.75rem;color:#64748b;">AI 深度诊断 · 首席分析师级研判报告</div>'
        '</div></div>',
        unsafe_allow_html=True,
    )
with col_upload:
    uploaded_file = st.file_uploader(
        "上传航空公司年报 PDF",
        type=["pdf"],
        help="支持中国国航、南方航空、东方航空等上市航司的年报 PDF 文件",
        key="pdf_uploader",
        label_visibility="collapsed",
    )

# ---- 侧边栏 ----
_render_sidebar()

# ---- 主流程 ----
if uploaded_file is not None:
    is_new = st.session_state.current_file_name != uploaded_file.name
    if is_new:
        st.session_state.processed = False
        st.session_state.current_file_name = uploaded_file.name
        st.session_state.file_bytes = uploaded_file.getvalue()
        st.session_state.extracted_data = None
        st.session_state.api_success = False
        st.session_state.airline_name = None
        _run_pipeline(uploaded_file)

    if st.session_state.processed:
        st.divider()
        _render_dashboard()
else:
    render_placeholder()
