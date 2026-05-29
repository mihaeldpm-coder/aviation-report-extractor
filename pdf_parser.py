# -*- coding: utf-8 -*-
"""PDF 文本提取 —— 从 PDF 字节流提取纯文本，支持智能分段截断。"""

import logging
from io import BytesIO
from pypdf import PdfReader

from config import get_config

logger = logging.getLogger("aviation_extractor.pdf")


def extract_pdf_text(file_bytes: bytes) -> str:
    """从 PDF 字节流提取纯文本，按段落边界截断至配置的字符上限。"""
    cfg = get_config()
    max_chars = cfg["max_pdf_chars"]

    try:
        reader = PdfReader(BytesIO(file_bytes))
        total_pages = len(reader.pages)
        pages_text = []
        total_chars = 0

        for i, page in enumerate(reader.pages):
            text = page.extract_text()
            if text:
                pages_text.append(text)
                total_chars += len(text)
                if total_chars >= max_chars:
                    break

        full_text = "\n".join(pages_text)

        # 智能截断：在段落边界处截断，避免截断在句子中间
        if len(full_text) > max_chars:
            truncated = full_text[:max_chars]
            last_break = max(
                truncated.rfind("\n\n"),
                truncated.rfind("\n"),
                truncated.rfind("。"),
                truncated.rfind(". "),
            )
            if last_break > max_chars * 0.6:
                full_text = truncated[: last_break + 1]

        logger.info(
            "PDF 提取完成: %d/%d 页, %d 字符", min(i + 1, total_pages), total_pages, len(full_text)
        )
        return full_text

    except Exception as e:
        logger.exception("PDF 文本提取失败")
        raise RuntimeError(f"PDF 文本提取失败：{e}")


def get_pdf_meta(file_bytes: bytes) -> dict:
    """提取 PDF 元信息（页数、文件大小）。"""
    reader = PdfReader(BytesIO(file_bytes))
    return {
        "total_pages": len(reader.pages),
        "file_size_mb": len(file_bytes) / (1024 * 1024),
    }
