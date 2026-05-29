# -*- coding: utf-8 -*-
"""文档导出 —— PDF（reportlab）、Word（python-docx）、Excel（openpyxl）。"""

import logging
from io import BytesIO

import pandas as pd

logger = logging.getLogger("aviation_extractor.export")


def generate_pdf_report(report_text: str, filename: str = "report") -> bytes:
    """生成 PDF 报告，使用 reportlab（纯 Python，跨平台无系统依赖）。"""
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.enums import TA_LEFT
    from reportlab.lib.colors import HexColor, black
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, TableStyle, Table as RLTable
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf, pagesize=A4,
        leftMargin=40, rightMargin=40,
        topMargin=30, bottomMargin=30,
    )
    styles = getSampleStyleSheet()

    # ── 注册中文字体 ──
    _font_name = "Helvetica"
    _font_file = "C:/Windows/Fonts/msyh.ttc"
    try:
        pdfmetrics.registerFont(TTFont("MSYH", _font_file))
        _font_name = "MSYH"
    except Exception:
        try:
            pdfmetrics.registerFont(TTFont("SIMSUN", "C:/Windows/Fonts/simsun.ttc"))
            _font_name = "SIMSUN"
        except Exception:
            pass  # fallback to Helvetica (no CJK support but won't crash)

    # ── 自定义段落样式 ──
    body_style = ParagraphStyle(
        "ChineseBody", parent=styles["Normal"],
        fontName=_font_name, fontSize=10, leading=18,
        textColor=black, spaceAfter=4,
    )
    title_style = ParagraphStyle(
        "ChineseTitle", parent=body_style,
        fontSize=16, leading=24, spaceAfter=12,
        textColor=HexColor("#1a5c2a"),
    )
    heading_style = ParagraphStyle(
        "ChineseHeading", parent=body_style,
        fontSize=13, leading=20, spaceBefore=14, spaceAfter=6,
        textColor=HexColor("#1a5c2a"),
    )

    # ── 解析报告文本逐行构建内容 ──
    story = []
    for line in report_text.split("\n"):
        stripped = line.strip()

        # 跳过分割线和空行
        if not stripped:
            story.append(Spacer(1, 6))
            continue
        if stripped.startswith("====") or stripped.startswith("---"):
            continue

        # 标题行
        if stripped.startswith("#### ") or stripped.startswith("### ") or stripped.startswith("## "):
            text = stripped.lstrip("# ").strip()
            s = title_style if stripped.startswith("## ") else heading_style
            story.append(Paragraph(_safe(text), s))
        # 带圆点的列表
        elif stripped.startswith("• ") or stripped.startswith("- "):
            story.append(Paragraph("  • " + _safe(stripped.lstrip("•- ")), body_style))
        # 表格行（跳过，PDF 中不渲染 markdown 表格）
        elif stripped.startswith("|"):
            continue
        # 粗体标记
        elif stripped.startswith("**") and stripped.endswith("**"):
            story.append(Paragraph(f"<b>{_safe(stripped.strip('*'))}</b>", body_style))
        # 普通段落
        else:
            story.append(Paragraph(_safe(stripped), body_style))

    try:
        doc.build(story)
    except Exception:
        # 兜底：最小化内容
        simple = [Paragraph(_safe(l), body_style) for l in report_text.split("\n") if l.strip()]
        doc.build(simple)

    buf.seek(0)
    return buf.getvalue()


def _safe(text: str) -> str:
    """转义 XML 特殊字符并处理基本格式。"""
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def generate_word_report(report_text: str, filename: str = "report") -> bytes:
    """生成 Word 报告（python-docx）。"""
    from docx import Document
    from docx.shared import Pt

    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Microsoft YaHei"
    style.font.size = Pt(11)
    # 设置中文字体回退
    style.element.rPr.rFonts.set('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}eastAsia', 'Microsoft YaHei')

    for line in report_text.split("\n"):
        line = line.strip()
        if not line:
            continue
        if line.startswith("====") or line.startswith("---"):
            continue
        if line.startswith("#### ") or line.startswith("### ") or line.startswith("## "):
            doc.add_heading(line.lstrip("# ").strip(), level=2)
        elif line.startswith("**") and line.endswith("**"):
            p = doc.add_paragraph()
            run = p.add_run(line.strip("*"))
            run.bold = True
        elif line.startswith("• ") or line.startswith("- "):
            doc.add_paragraph(line.lstrip("•- "), style="List Bullet")
        elif line.startswith("|"):
            continue
        else:
            doc.add_paragraph(line)

    buf = BytesIO()
    doc.save(buf)
    buf.seek(0)
    return buf.getvalue()


def generate_excel_report(metrics_df: pd.DataFrame, trend_df: pd.DataFrame, summary_text: str) -> bytes:
    """生成 Excel 工作簿（多 sheet：指标汇总、趋势数据、AI 摘要）。"""
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

    wb = Workbook()

    # ── Sheet 1: 指标汇总 ──
    ws1 = wb.active
    ws1.title = "指标汇总"
    if metrics_df is not None and not metrics_df.empty:
        _write_df_to_sheet(ws1, metrics_df)

    # ── Sheet 2: 趋势数据 ──
    ws2 = wb.create_sheet("趋势数据")
    if trend_df is not None and not trend_df.empty:
        _write_df_to_sheet(ws2, trend_df)

    # ── Sheet 3: AI 摘要 ──
    ws3 = wb.create_sheet("AI 摘要")
    header_font = Font(name="Microsoft YaHei", bold=True, size=14, color="1a5c2a")
    ws3.cell(row=1, column=1, value="AI 分析摘要").font = header_font
    ws3.merge_cells("A1:E1")
    for i, line in enumerate(summary_text.split("\n"), start=3):
        ws3.cell(row=i, column=1, value=line)
    ws3.column_dimensions["A"].width = 100

    buf = BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf.getvalue()


def _write_df_to_sheet(ws, df: pd.DataFrame):
    """将 DataFrame 写入 worksheet，带格式。"""
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    header_font = Font(name="Microsoft YaHei", bold=True, color="ffffff", size=11)
    header_fill = PatternFill(start_color="2E7D32", end_color="2E7D32", fill_type="solid")
    header_alignment = Alignment(horizontal="center", vertical="center")
    cell_alignment = Alignment(horizontal="center", vertical="center")
    thin_border = Border(
        left=Side(style="thin"), right=Side(style="thin"),
        top=Side(style="thin"), bottom=Side(style="thin"),
    )

    # 写表头
    for col_idx, col_name in enumerate(df.columns, 1):
        cell = ws.cell(row=1, column=col_idx, value=col_name)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = header_alignment
        cell.border = thin_border

    # 写数据
    for row_idx, (_, row) in enumerate(df.iterrows(), 2):
        for col_idx, value in enumerate(row, 1):
            cell = ws.cell(row=row_idx, column=col_idx, value=value if not pd.isna(value) else "")
            cell.alignment = cell_alignment
            cell.border = thin_border
            if isinstance(value, (int, float)):
                cell.number_format = "#,##0"

    # 自动列宽
    for col_idx, col_name in enumerate(df.columns, 1):
        max_width = max(len(str(col_name)) * 2, 10)
        for row_idx in range(2, len(df) + 2):
            val = ws.cell(row=row_idx, column=col_idx).value
            if val:
                max_width = max(max_width, len(str(val)) * 1.2)
        ws.column_dimensions[ws.cell(row=1, column=col_idx).column_letter].width = min(max_width + 4, 30)
