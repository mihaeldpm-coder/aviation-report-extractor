# -*- coding: utf-8 -*-
"""航空年报智能提取器 v3.0 —— Streamlit 入口与页面编排。

上传航空公司年报 PDF，通义千问 AI 深度诊断核心财务数据，
穿透航油套保风险，生成首席分析师级研判报告。
"""

import time
import logging
import streamlit as st

from config import get_config, setup_logging
from pdf_parser import extract_pdf_text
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

# ── 初始化 ──
logger = setup_logging()
cfg = get_config()

# ═══════════════════════════════════════════
# 页面基础配置
# ═══════════════════════════════════════════

st.set_page_config(
    page_title="航空年报智能提取器",
    page_icon="✈️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

inject_css()
inject_js()

# ═══════════════════════════════════════════
# Session State 初始化
# ═══════════════════════════════════════════

if "processed" not in st.session_state:
    st.session_state.processed = False
if "current_file_name" not in st.session_state:
    st.session_state.current_file_name = None
if "file_bytes" not in st.session_state:
    st.session_state.file_bytes = None
if "extracted_data" not in st.session_state:
    st.session_state.extracted_data = None
if "api_success" not in st.session_state:
    st.session_state.api_success = False
if "history" not in st.session_state:
    st.session_state.history = []
if "airline_name" not in st.session_state:
    st.session_state.airline_name = None

# ═══════════════════════════════════════════
# 页面顶部
# ═══════════════════════════════════════════

st.markdown('<div class="app-title">✈️ 航空年报智能提取器</div>', unsafe_allow_html=True)
st.caption("上传航空公司年报 PDF，AI 深度诊断核心财务数据，生成首席分析师级研判报告。")

uploaded_file = st.file_uploader(
    "拖拽或点击上传航空年报 PDF",
    type=["pdf"],
    help="支持中国国航、南方航空、东方航空等上市航司的年报 PDF 文件",
    key="pdf_uploader",
)

# ═══════════════════════════════════════════
# 处理流程触发
# ═══════════════════════════════════════════

if uploaded_file is not None:
    is_new_file = st.session_state.current_file_name != uploaded_file.name

    if is_new_file:
        st.session_state.processed = False
        st.session_state.current_file_name = uploaded_file.name
        st.session_state.file_bytes = uploaded_file.getvalue()
        st.session_state.extracted_data = None
        st.session_state.api_success = False
        st.session_state.airline_name = None

        # ── 用 st.status 展示处理进度 ──
        with st.status("🔍 正在处理年报…", expanded=True) as status:
            try:
                # 阶段 1: PDF 提取
                st.write("📄 解析 PDF 文本…")
                pdf_text = extract_pdf_text(st.session_state.file_bytes)
                logger.info("PDF 文本提取完成: %d 字符", len(pdf_text))

                if cfg["dashscope_api_key"]:
                    # 阶段 2: 调用 Qwen API
                    st.write("🤖 通义千问 AI 深度诊断中…")
                    result = call_qwen_extraction(
                        st.session_state.file_bytes,
                        uploaded_file.name,
                        pdf_text,
                    )
                    st.session_state.extracted_data = result
                    st.session_state.api_success = True

                    # 识别航司
                    qwen_airline = result.get("airline_name") if result else None
                    st.session_state.airline_name = identify_airline(pdf_text, qwen_airline)

                    status.update(label="✅ AI 诊断完成！", state="complete", expanded=False)
                    st.toast("✅ AI 提取完成！", icon="🎉")
                else:
                    raise RuntimeError("未配置 DASHSCOPE_API_KEY")

            except Exception as e:
                logger.exception("API 调用失败")
                status.update(label=f"❌ 处理失败: {e}", state="error")
                st.error(f"❌ 通义千问 API 调用失败: {e}")

                st.error("⚠️ 请检查 DASHSCOPE_API_KEY 是否正确配置，然后刷新页面重试。")
                st.info("需要在项目根目录的 .env 文件中设置有效的阿里云 DashScope API Key。")
                st.stop()

        st.session_state.processed = True

        # ── 保存到历史记录 ──
        if st.session_state.api_success:
            st.session_state.history.insert(0, {
                "filename": uploaded_file.name,
                "airline": st.session_state.airline_name,
                "extracted_data": st.session_state.extracted_data,
                "api_success": st.session_state.api_success,
                "timestamp": time.time(),
            })
            # 限制历史记录数量
            if len(st.session_state.history) > cfg["max_history"]:
                st.session_state.history = st.session_state.history[: cfg["max_history"]]

    elif not st.session_state.get("api_success", False) :
        st.error("❌ 上次 AI 提取失败，请刷新页面重试。")
        st.stop()

    # ── 渲染已处理结果 ──
    if st.session_state.processed or True:
        file_size_mb = len(st.session_state.file_bytes) / (1024 * 1024)
        render_file_status_bar(st.session_state.current_file_name, file_size_mb)

        # Tab 切换：主视图 + 历史对比
        tab_main, tab_history = st.tabs(["📊 分析报告", "📋 历史对比"])

        with tab_main:
            left_col, right_col = st.columns([22, 78], gap="small")

            with left_col:
                source = "通义千问 AI"
                st.caption(f"📋 {source}")

                # KPI 卡片
                render_kpi_cards(st.session_state.extracted_data)

                # 航司运营指标
                with st.expander("✈️ 航司运营指标", expanded=True):
                    render_ops_metrics(st.session_state.extracted_data)

                # 导出按钮
                st.markdown("---")
                c1, c2, c3 = st.columns(3)
                summary_text = get_ai_summary(st.session_state.extracted_data)
                fname = st.session_state.current_file_name or "report"
                base = fname.replace(".pdf", "")

                with c1:
                    st.download_button(
                        "📄 PDF", data=generate_pdf_report(summary_text, fname),
                        file_name=f"{base}_分析报告.pdf",
                        mime="application/pdf", key="dl_pdf", use_container_width=True,
                    )
                with c2:
                    st.download_button(
                        "📝 Word", data=generate_word_report(summary_text, fname),
                        file_name=f"{base}_分析报告.docx",
                        mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                        key="dl_docx", use_container_width=True,
                    )
                with c3:
                    metrics_df = get_core_metrics_df(st.session_state.extracted_data)
                    trend_df = get_trend_data(st.session_state.extracted_data)
                    st.download_button(
                        "📊 Excel", data=generate_excel_report(metrics_df, trend_df, summary_text),
                        file_name=f"{base}_数据汇总.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        key="dl_xlsx", use_container_width=True,
                    )

                # PDF 预览
                with st.expander("📎 PDF 原文预览", expanded=False):
                    try:
                        from streamlit_pdf_viewer import pdf_viewer
                        pdf_viewer(st.session_state.file_bytes, height=400)
                    except Exception:
                        logger.warning("PDF 预览不可用")
                        st.markdown('<div class="subtle-warning">⚠ PDF预览暂不可用，不影响分析结果</div>', unsafe_allow_html=True)

            with right_col:
                summary = get_ai_summary(st.session_state.extracted_data)
                clean = clean_report_text(summary)
                st.markdown(f'<div class="report-card">{clean}</div>', unsafe_allow_html=True)

                # 趋势图表
                with st.expander("📈 历史趋势图表", expanded=False):
                    trend_df = get_trend_data(st.session_state.extracted_data)
                    airline = st.session_state.airline_name or ""
                    fig1, fig2, fig3 = build_trend_charts(trend_df, airline)
                    if fig1:
                        st.plotly_chart(fig1, use_container_width=True)
                    if fig2:
                        st.plotly_chart(fig2, use_container_width=True)
                    if fig3:
                        st.plotly_chart(fig3, use_container_width=True)
                    if not any([fig1, fig2, fig3]):
                        st.info("暂无趋势数据")

        # ── 历史对比 Tab ──
        with tab_history:
            if len(st.session_state.history) < 2:
                st.info("📋 上传至少 2 份年报后，可在此对比分析结果。当前历史记录数: {}".format(len(st.session_state.history)))
            else:
                st.caption(f"共 {len(st.session_state.history)} 条历史记录，最多保留 {cfg['max_history']} 条")
                selected = []
                for i, entry in enumerate(st.session_state.history):
                    ts = time.strftime("%m-%d %H:%M", time.localtime(entry["timestamp"]))
                    label = f"{entry['filename']} ({entry['airline'] or '未知航司'} | {ts})"
                    if st.checkbox(label, key=f"hist_{i}", value=(i < 2)):
                        selected.append(entry)

                if len(selected) >= 2:
                    st.markdown("---")
                    # KPI 并排对比
                    cols = st.columns(len(selected))
                    for idx, entry in enumerate(selected):
                        with cols[idx]:
                            st.subheader(entry["airline"] or entry["filename"][:20], divider="green")
                            render_kpi_cards(entry.get("extracted_data"))

                    # 图表对比
                    st.markdown("### 📈 趋势对比")
                    trend_cols = st.columns(min(len(selected), 3))
                    for idx, entry in enumerate(selected[:3]):
                        with trend_cols[idx]:
                            st.caption(f"{entry['airline'] or entry['filename'][:15]}")
                            trend_df = get_trend_data(entry.get("extracted_data"))
                            fig1, _, _ = build_trend_charts(trend_df, entry.get("airline") or "")
                            if fig1:
                                st.plotly_chart(fig1, use_container_width=True)
                elif len(selected) == 1:
                    st.info("请至少勾选 2 条记录进行对比")

else:
    # 未上传文件 — 显示占位引导
    render_placeholder()
