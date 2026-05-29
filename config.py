# -*- coding: utf-8 -*-
"""配置管理 —— 从 .env 文件加载所有配置项。"""

import os
import logging
from dotenv import load_dotenv

# 加载 .env 文件
_env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
load_dotenv(_env_path)


def get_config():
    """返回所有配置项的字典。"""
    return {
        # ── 通义千问 (DashScope) API ──
        "dashscope_api_key": os.getenv("DASHSCOPE_API_KEY", ""),
        "qwen_model": os.getenv("QWEN_MODEL", "qwen-plus"),
        "dashscope_base_url": os.getenv(
            "DASHSCOPE_BASE_URL",
            "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions",
        ),
        "qwen_timeout": int(os.getenv("QWEN_TIMEOUT", "180")),
        "qwen_max_tokens": int(os.getenv("QWEN_MAX_TOKENS", "4096")),
        "qwen_temperature": float(os.getenv("QWEN_TEMPERATURE", "0.3")),
        # ── PDF 处理 ──
        "max_pdf_chars": int(os.getenv("MAX_PDF_CHARS", "15000")),
        # ── 应用行为 ──
        "max_history": int(os.getenv("MAX_HISTORY", "5")),
    }


def setup_logging():
    """配置日志系统，输出到 app.log 文件和控制台。"""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[
            logging.FileHandler("app.log", encoding="utf-8"),
            logging.StreamHandler(),
        ],
    )
    return logging.getLogger("aviation_extractor")