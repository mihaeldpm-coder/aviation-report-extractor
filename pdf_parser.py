# -*- coding: utf-8 -*-
'''
PDF 文本提取模块
----------------
负责从航空公司年报 PDF 的字节流中提取纯文本内容。
使用 pypdf 逐页读取，到达配置的字符上限后智能截断——
在段落、句子边界处截断，避免破坏语义完整性。
'''

import logging
from io import BytesIO
from pypdf import PdfReader

from config import get_config

logger = logging.getLogger("aviation_extractor.pdf")


def extract_pdf_text(file_bytes: bytes) -> str:
    '''
    从 PDF 字节流中提取纯文本。

    - 逐页读取，超出字符上限时停止
    - 在段落边界处智能截断，避免切断句子
    - 返回提取到的完整文本字符串

    Parameters
    ----------
    file_bytes : bytes
        PDF 文件的二进制内容。

    Returns
    -------
    str
        提取出的纯文本。

    Raises
    ------
    RuntimeError
        PDF 读取或文本提取失败时抛出。
    '''
    cfg = get_config()
    max_chars = cfg["max_pdf_chars"]

    try:
        reader = PdfReader(BytesIO(file_bytes))
        total_pages = len(reader.pages)
        pages_text: list[str] = []
        total_chars = 0

        # 逐页提取文本，直到达到字符上限
        for i, page in enumerate(reader.pages):
            text = page.extract_text()
            if text:
                pages_text.append(text)
                total_chars += len(text)
                if total_chars >= max_chars:
                    break

        full_text = "\n".join(pages_text)

        # 智能截断：在段落边界处截断，而不是在句子中间
        if len(full_text) > max_chars:
            truncated = full_text[:max_chars]
            # 按优先级寻找截断点：段落 > 换行 > 句号 > 英文句点
            last_break = max(
                truncated.rfind("\n\n"),
                truncated.rfind("\n"),
                truncated.rfind("。"),
                truncated.rfind(". "),
            )
            # 只在截断点位置合理时才使用（至少在原文字符量的 60% 处）
            if last_break > max_chars * 0.6:
                full_text = truncated[: last_break + 1]

        logger.info(
            "PDF 提取完成: %d/%d 页, %d 字符",
            min(i + 1, total_pages), total_pages, len(full_text)
        )
        return full_text

    except Exception as e:
        logger.exception("PDF 文本提取失败")
        raise RuntimeError(f"PDF 文本提取失败：{e}")


def get_pdf_meta(file_bytes: bytes) -> dict:
    '''
    提取 PDF 元信息（不提取正文内容）。

    Parameters
    ----------
    file_bytes : bytes
        PDF 文件的二进制内容。

    Returns
    -------
    dict
        包含 total_pages (页数) 和 file_size_mb (文件大小 MB) 的字典。
    '''
    reader = PdfReader(BytesIO(file_bytes))
    return {
        "total_pages": len(reader.pages),
        "file_size_mb": len(file_bytes) / (1024 * 1024),
    }
