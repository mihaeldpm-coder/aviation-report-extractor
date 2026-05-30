# -*- coding: utf-8 -*-
"""
配置管理模块 — 从项目根目录的 .env 文件加载所有配置项。
"""

import os
import logging
from pathlib import Path
from dotenv import load_dotenv

# ---------------------------------------------------------------------------
# 加载 .env（自动处理 UTF-8 BOM）
# ---------------------------------------------------------------------------
_env_dir = Path(__file__).resolve().parent
_env_path = _env_dir / ".env"

# 先用 utf-8-sig 读取（自动去掉 BOM），再用 python-dotenv 解析
if _env_path.exists():
    _raw = _env_path.read_text(encoding="utf-8-sig")
    _env_path.write_text(_raw, encoding="utf-8")  # 写回无 BOM 版本

load_dotenv(dotenv_path=str(_env_path))


def get_config() -> dict:
    """返回所有配置项的字典。"""
    return {
        "dashscope_api_key": os.getenv("DASHSCOPE_API_KEY", ""),
        "qwen_model": os.getenv("QWEN_MODEL", "qwen-plus"),
        "dashscope_base_url": os.getenv(
            "DASHSCOPE_BASE_URL",
            "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions",
        ),
        "qwen_timeout": int(os.getenv("QWEN_TIMEOUT", "180")),
        "qwen_max_tokens": int(os.getenv("QWEN_MAX_TOKENS", "4096")),
        "qwen_temperature": float(os.getenv("QWEN_TEMPERATURE", "0.3")),
        "max_pdf_chars": int(os.getenv("MAX_PDF_CHARS", "15000")),
        "max_history": int(os.getenv("MAX_HISTORY", "5")),
    }


def setup_logging() -> logging.Logger:
    """配置日志系统。"""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[
            logging.FileHandler("app.log", encoding="utf-8"),
            logging.StreamHandler(),
        ],
    )
    return logging.getLogger("aviation_extractor")
