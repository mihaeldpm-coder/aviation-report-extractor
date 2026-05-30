# -*- coding: utf-8 -*-
"""
文档导出模块
------------
支持将分析结果导出为三种格式：
  - PDF:  使用 reportlab（纯 Python，跨平台无系统依赖）
  - Word: 使用 python-docx
  - Excel: 使用 openpyxl（多 sheet：指标汇总、趋势数据、AI 摘要）
"""

import logging
from io import BytesIO

import pandas as pd

logger = logging.getLogger("aviation_extractor.export")


# ===========================================================================
# PDF 报告导出
# ===========================================================================

def generate_pdf_report(report_text: str, filename: str = "report") -> bytes:
    """
    使用 reportlab 生成 PDF 报告。

    支持中文：自动尝试加载微软雅黑或宋体字体。
    将 markdown 风格的报告文本逐行解析为 PDF 段落。

    Parameters
    ----------
    report_text : str
        AI 生成的分析报告文本（markdown 风格）。
    filename : str
        报告文件名（不含扩展名），用于日志。

    Returns
    -------
    bytes
        PDF 文件的二进制内容。
    """
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.colors import HexColor, black
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf, pagesize=A4,
        leftMargin=40, rightMargin=40,
        topMargin=30, bottomMargin=30,
    )
    styles = getSampleStyleSheet()

    # 注册中文字体
    font_name = _register_cjk_font(pdfmetrics)

    # 自定义段落样式
    body_style = ParagraphStyle(
        "ChineseBody", parent=styles["Normal"],
        fontName=font_name, fontSize=10, leading=18,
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

    # 逐行解析报告文本，构建 PDF 内容
    story = []
    for line in report_text.split("\n"):
        stripped = line.strip()

        # 空行 → 间距
        if not stripped:
            story.append(Spacer(1, 6))
            continue

        # 分隔线 → 跳过
        if stripped.startswith("====") or stripped.startswith("---"):
            continue

        # 标题行
        if stripped.startswith("#### ") or stripped.startswith("### ") or stripped.startswith("## "):
            text = stripped.lstrip("# ").strip()
            s = title_style if stripped.startswith("## ") else heading_style
            story.append(Paragraph(_xml_escape(text), s))

        # 列表项
        elif stripped.startswith("• ") or stripped.startswith("- "):
            story.append(Paragraph(
                "  • " + _xml_escape(stripped.lstrip("•- ")),
                body_style,
            ))

        # Markdown 表格行 → 跳过（PDF 中不渲染表格）
        elif stripped.startswith("|"):
            continue

        # 粗体标记
        elif stripped.startswith("**") and stripped.endswith("**"):
            story.append(Paragraph(
                f"<b>{_xml_escape(stripped.strip('*'))}</b>",
                body_style,
            ))

        # 普通段落
        else:
            story.append(Paragraph(_xml_escape(stripped), body_style))

    try:
        doc.build(story)
    except Exception:
        # 兜底：最小化内容构建
        simple = [
            Paragraph(_xml_escape(line), body_style)
            for line in report_text.split("\n") if line.strip()
        ]
        doc.build(simple)

    buf.seek(0)
    return buf.getvalue()


def _register_cjk_font(pdfmetrics) -> str:
    """
    注册中文字体，返回字体名称。

    优先尝试微软雅黑，其次宋体，都失败则回退到 Helvetica
    （回退后无中文渲染能力，但不会崩溃）。
    """
    font_paths = [
        ("MSYH",   "C:/Windows/Fonts/msyh.ttc"),
        ("SIMSUN", "C:/Windows/Fonts/simsun.ttc"),
    ]
    for name, path in font_paths:
        try:
            pdfmetrics.registerFont(TTFont(name, path))
            return name
        except Exception:
            continue
    return "Helvetica"


def _xml_escape(text: str) -> str:
    """转义 XML 特殊字符（& < > \"）。"""
    return (
        text.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace('"', "&quot;")
    )


# ===========================================================================
# Word 报告导出
# ===========================================================================

def generate_word_report(report_text: str, filename: str = "report") -> bytes:
    """
    使用 python-docx 生成 Word 报告。

    自动将 markdown 风格的标题、列表、粗体转换为 Word 格式。

    Parameters
    ----------
    report_text : str
        AI 分析报告文本。
    filename : str
        报告文件名（不含扩展名）。

    Returns
    -------
    bytes
        .docx 文件的二进制内容。
    """
    from docx import Document
    from docx.shared import Pt

    doc = Document()

    # 设置默认字体为微软雅黑
    style = doc.styles["Normal"]
    style.font.name = "Microsoft YaHei"
    style.font.size = Pt(11)
    # 设置东亚字体回退
    style.element.rPr.rFonts.set(
        '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}eastAsia',
        'Microsoft YaHei',
    )

    for line in report_text.split("\n"):
        line = line.strip()
        if not line:
            continue
        if line.startswith("====") or line.startswith("---"):
            continue

        # 标题
        if line.startswith("#### ") or line.startswith("### ") or line.startswith("## "):
            doc.add_heading(line.lstrip("# ").strip(), level=2)

        # 粗体标记
        elif line.startswith("**") and line.endswith("**"):
            p = doc.add_paragraph()
            run = p.add_run(line.strip("*"))
            run.bold = True

        # 列表
        elif line.startswith("• ") or line.startswith("- "):
            doc.add_paragraph(line.lstrip("•- "), style="List Bullet")

        # Markdown 表格 → 跳过
        elif line.startswith("|"):
            continue

        # 普通段落
        else:
            doc.add_paragraph(line)

    buf = BytesIO()
    doc.save(buf)
    buf.seek(0)
    return buf.getvalue()


# ===========================================================================
# Excel 报告导出
# ===========================================================================

def generate_excel_report(
    metrics_df: pd.DataFrame,
    trend_df: pd.DataFrame,
    summary_text: str,
) -> bytes:
    """
    生成 Excel 工作簿，包含三个 sheet：
      - 指标汇总：核心财务指标表
      - 趋势数据：多年趋势数据
      - AI 摘要：AI 分析报告文本

    Parameters
    ----------
    metrics_df : pd.DataFrame
        核心财务指标 DataFrame。
    trend_df : pd.DataFrame
        多年趋势数据 DataFrame。
    summary_text : str
        AI 分析报告文本。

    Returns
    -------
    bytes
        .xlsx 文件的二进制内容。
    """
    from openpyxl import Workbook
    from openpyxl.styles import Font

    wb = Workbook()

    # Sheet 1: 指标汇总
    ws1 = wb.active
    ws1.title = "指标汇总"
    if metrics_df is not None and not metrics_df.empty:
        _write_df_to_sheet(ws1, metrics_df)

    # Sheet 2: 趋势数据
    ws2 = wb.create_sheet("趋势数据")
    if trend_df is not None and not trend_df.empty:
        _write_df_to_sheet(ws2, trend_df)

    # Sheet 3: AI 摘要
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
    """
    将 DataFrame 写入 worksheet，带格式化样式。

    包括：绿色表头、边框、居中对齐、数字千分位格式。
    """
    from openpyxl.styles import (
        Font, PatternFill, Alignment, Border, Side,
    )

    # 样式定义
    header_font      = Font(name="Microsoft YaHei", bold=True, color="ffffff", size=11)
    header_fill      = PatternFill(start_color="2E7D32", end_color="2E7D32", fill_type="solid")
    header_alignment = Alignment(horizontal="center", vertical="center")
    cell_alignment   = Alignment(horizontal="center", vertical="center")
    thin_border      = Border(
        left=Side(style="thin"), right=Side(style="thin"),
        top=Side(style="thin"),  bottom=Side(style="thin"),
    )

    # 写入表头
    for col_idx, col_name in enumerate(df.columns, 1):
        cell = ws.cell(row=1, column=col_idx, value=col_name)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = header_alignment
        cell.border = thin_border

    # 写入数据行
    for row_idx, (_, row) in enumerate(df.iterrows(), 2):
        for col_idx, value in enumerate(row, 1):
            cell = ws.cell(
                row=row_idx, column=col_idx,
                value=value if not pd.isna(value) else "",
            )
            cell.alignment = cell_alignment
            cell.border = thin_border
            if isinstance(value, (int, float)):
                cell.number_format = "#,##0"

    # 自动列宽
    for col_idx, col_name in enumerate(df.columns, 1):
        col_letter = ws.cell(row=1, column=col_idx).column_letter
        max_width = max(len(str(col_name)) * 2, 10)
        for row_idx in range(2, len(df) + 2):
            val = ws.cell(row=row_idx, column=col_idx).value
            if val:
                max_width = max(max_width, len(str(val)) * 1.2)
        ws.column_dimensions[col_letter].width = min(max_width + 4, 30)
