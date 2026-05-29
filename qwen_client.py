# -*- coding: utf-8 -*-
"""通义千问 (DashScope) API 封装 —— 调用 Qwen 分析年报 PDF 文本。

核心改进: 要求 AI 返回结构化 JSON（含 metrics + trend + summary），
而不是纯文本报告，解决 KPI 卡片永远显示 "—" 的问题。
"""

import ctypes
import ctypes.wintypes
import json
import logging
import os
import re
import time

import requests

from config import get_config

# ── 彻底禁用所有代理 ──
for _k in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy",
           "ALL_PROXY", "all_proxy", "NO_PROXY", "no_proxy"):
    os.environ.pop(_k, None)

logger = logging.getLogger("aviation_extractor.qwen")

# ── 新的 System Prompt：要求 AI 返回结构化 JSON ──

QWEN_SYSTEM_PROMPT = """你是一位拥有20年航空业研究经验的资深首席分析师。请仔细阅读以下航空公司年度报告PDF文本内容，生成一份专业的深度诊断分析报告。

**你必须严格按照以下 JSON 格式返回，不要添加任何 JSON 之外的文字：**

```json
{
  "airline_name": "从年报中识别的航空公司全称",
  "report_year": 2024,
  "metrics": {
    "revenue": 营业收入数值（百万元）,
    "operating_cost": 营业成本数值（百万元）,
    "net_profit": 归母净利润数值（百万元）,
    "fuel_cost": 航油成本数值（百万元）,
    "rd_expense": 研发投入数值（百万元）,
    "fleet_size": 机队规模数值（架）,
    "passenger_volume": 旅客运输量数值（万人次）,
    "load_factor": 客座率数值（%，纯数字不含%号）,
    "ask": 可用座公里ASK数值（百万）,
    "rpk": 收入客公里RPK数值（百万）,
    "total_assets": 总资产数值（百万元）,
    "debt_ratio": 资产负债率数值（%，纯数字不含%号）
  },
  "trend": [
    {"年份": 2020, "营业收入（百万元）": 数值, "净利润（百万元）": 数值, "旅客运输量（万人次）": 数值, "客座率（%）": 数值, "机队规模（架）": 数值, "研发投入（百万元）": 数值},
    ...每年一条记录，至少覆盖2020-2024
  ],
  "summary": "完整的分析报告文本，包含以下四个章节：\\n\\n一、📊 核心运营与底层财务数据（定量穿透）\\n- 营业收入：XX 亿元（同比 ±XX%）\\n- 归母净利润：XX 亿元（同比 ±XX%）\\n- 营业成本：XX 亿元（其中航油成本 XX 亿元，占比 XX%）\\n- 运力投放(ASK)：XX 百万（同比 ±XX%）\\n- 旅客周转量(RPK)：XX 百万（同比 ±XX%）\\n- 实际客座率：XX%（同比 ±XXpp）\\n- 机队规模：XX 架（净增 XX 架）\\n- 资产负债率：XX%\\n- 研发投入：XX 亿元\\n\\n二、🔥 首席成本风险死穴排查\\n- 航油成本穿透：精确计算航油成本占总成本比例\\n- 套保比例分析：从衍生金融工具附注中查找套保名义金额，对比年航油消耗总量，计算真实套保比例\\n- 风险量化结论：对油价敞口、汇率敞口进行量化评估（高/中/低）\\n\\n三、🔍 经营深度剖析\\n3.1 盈利质量归因\\n3.2 运营效率诊断\\n3.3 成本结构拆解\\n\\n四、🎯 首席分析师硬核结论\\n4.1 营收天花板研判\\n4.2 可观测投资介入信号\\n4.3 核心风险矩阵（至少3个风险因子）"
}
```

**重要规则：**
1. 必须返回有效的 JSON，不要添加 ```json 代码块标记之外的文字
2. metrics 中的数值必须是纯数字（整数或小数），不要带单位或百分号
3. 报告中找不到的数据填 null
4. summary 中的分析必须有深度，至少 1000 字，每个结论都要有数据支撑
5. 投资信号必须具体可验证，给出明确的观测指标和阈值
"""


def call_qwen_extraction(file_bytes: bytes, filename: str, pdf_text: str, progress_callback=None) -> dict:
    """调用通义千问 API 分析年报，返回结构化数据。

    Args:
        file_bytes: PDF 文件字节流
        filename: 文件名
        pdf_text: 已提取的 PDF 文本
        progress_callback: 可选的进度回调 (message, percent)

    Returns:
        dict: {"airline_name": str, "year": int, "metrics": {...}, "trend": [...], "summary": str}
    """
    cfg = get_config()

    if not cfg["dashscope_api_key"]:
        raise RuntimeError("未设置 DASHSCOPE_API_KEY 环境变量，请在 .env 文件中配置")

    _report_progress("🤖 通义千问 AI 深度诊断中…", 50, progress_callback)

    headers = {
        "Authorization": f"Bearer {cfg['dashscope_api_key']}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": cfg["qwen_model"],
        "messages": [
            {"role": "system", "content": QWEN_SYSTEM_PROMPT},
            {"role": "user", "content": f"以下是航空公司年度报告的内容，请按要求的 JSON 格式生成深度分析报告：\n\n{pdf_text}"},
        ],
        "temperature": cfg["qwen_temperature"],
        "max_tokens": cfg["qwen_max_tokens"],
    }

    raw_content = _api_call_with_retry(headers, payload, cfg)
    result = _parse_qwen_response(raw_content)
    _report_progress("✅ 通义千问分析完成", 100, progress_callback)

    return result


def _api_call_with_retry(headers: dict, payload: dict, cfg: dict) -> str:
    """调用 DashScope API，支持最多 2 次重试。每次调用前确保系统代理已关闭。"""
    last_error = None
    for attempt in range(3):
        try:
            # 每次请求前强制禁用系统代理
            _disable_windows_proxy()

            resp = requests.post(
                cfg["dashscope_base_url"], headers=headers, json=payload,
                timeout=cfg["qwen_timeout"],
                proxies={"http": None, "https": None},
            )

            if resp.status_code == 200:
                data = resp.json()
                choices = data.get("choices", [])
                if not choices:
                    raise RuntimeError("通义千问返回空结果")
                return choices[0].get("message", {}).get("content", "")

            error_detail = resp.text[:500]
            logger.warning("API 请求失败 (attempt=%d, status=%d): %s", attempt + 1, resp.status_code, error_detail)

            if resp.status_code == 429:
                wait = 2 ** attempt * 5
                logger.info("触发限流，等待 %d 秒后重试", wait)
                time.sleep(wait)
                continue

            if resp.status_code >= 500:
                if attempt < 2:
                    time.sleep(2 ** attempt * 3)
                    continue
            raise RuntimeError(f"通义千问 API 返回错误 (HTTP {resp.status_code})：{error_detail}")

        except requests.exceptions.Timeout:
            last_error = RuntimeError(f"API 请求超时 ({cfg['qwen_timeout']}s)")
            logger.warning("请求超时 (attempt=%d)", attempt + 1)
            if attempt < 2:
                time.sleep(3)
                continue
        except requests.exceptions.ConnectionError as e:
            last_error = RuntimeError(f"网络连接失败: {e}")
            logger.warning("连接失败 (attempt=%d): %s", attempt + 1, e)
            if attempt < 2:
                time.sleep(3)
                continue
        except requests.exceptions.ProxyError as e:
            last_error = RuntimeError(f"代理连接失败: {e}")
            logger.warning("代理错误 (attempt=%d)，尝试禁用代理后重试: %s", attempt + 1, e)
            # 强制禁用系统代理后重试
            _disable_windows_proxy()
            if attempt < 2:
                time.sleep(3)
                continue

    raise last_error or RuntimeError("API 调用失败，已达最大重试次数")


def _parse_qwen_response(raw_text: str) -> dict:
    """解析 Qwen 返回的 JSON，失败时回退到纯文本模式。

    Returns:
        dict: {"airline_name": str, "year": int, "metrics": dict, "trend": list, "summary": str}
    """
    # 去除可能的 markdown 代码块标记
    text = raw_text.strip()
    json_start = text.find("{")
    json_end = text.rfind("}")

    if json_start != -1 and json_end != -1 and json_start < json_end:
        json_str = text[json_start : json_end + 1]
        try:
            data = json.loads(json_str)
            # 验证是否有有效数据 —— 只要解析成功就使用
            if isinstance(data, dict) and (data.get("metrics") or data.get("summary") or data.get("airline_name")):
                logger.info("成功解析 Qwen JSON 响应: airline=%s, year=%s", data.get("airline_name"), data.get("report_year"))
                return _normalize_qwen_output(data)
        except json.JSONDecodeError as e:
            logger.warning("JSON 解析失败，回退到纯文本模式: %s", e)

    # 回退：将整个响应当作 summary 文本
    logger.info("Qwen 返回非 JSON 格式，作为纯文本报告处理")
    # 清理 markdown 代码块标记
    clean = text
    if clean.startswith("```"):
        lines = clean.split("\n")
        if lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        clean = "\n".join(lines)

    return {
        "airline_name": None,
        "year": None,
        "metrics": {},
        "trend": [],
        "summary": clean,
    }


def _normalize_qwen_output(data: dict) -> dict:
    """将 Qwen 返回的 JSON 标准化为统一的内部格式。"""
    metrics = data.get("metrics") or {}

    return {
        "airline_name": data.get("airline_name"),
        "year": data.get("report_year"),
        "metrics": {
            "revenue": metrics.get("revenue"),
            "operating_cost": metrics.get("operating_cost"),
            "net_profit": metrics.get("net_profit"),
            "fuel_cost": metrics.get("fuel_cost"),
            "rd_expense": metrics.get("rd_expense"),
            "fleet_size": metrics.get("fleet_size"),
            "passenger_volume": metrics.get("passenger_volume"),
            "load_factor": metrics.get("load_factor"),
            "ask": metrics.get("ask"),
            "rpk": metrics.get("rpk"),
            "total_assets": metrics.get("total_assets"),
            "debt_ratio": metrics.get("debt_ratio"),
        } if metrics else {},
        "trend": data.get("trend", []),
        "summary": data.get("summary", ""),
    }


def _disable_windows_proxy():
    """通过 WinHTTP API 禁用 Windows 系统代理设置。

    这是解决 Windows IE 代理干扰 requests/urllib3 请求的关键。
    在 API 调用前调用，确保请求直连不走代理。
    """
    try:
        winhttp = ctypes.windll.winhttp

        class WINHTTP_PROXY_INFO(ctypes.Structure):
            _fields_ = [
                ("dwAccessType", ctypes.wintypes.DWORD),
                ("lpszProxy", ctypes.c_wintypes.LPWSTR),
                ("lpszProxyBypass", ctypes.c_wintypes.LPWSTR),
            ]

        info = WINHTTP_PROXY_INFO(1, None, None)  # 1 = WINHTTP_ACCESS_TYPE_NO_PROXY
        ok = winhttp.WinHttpSetDefaultProxyConfiguration(ctypes.byref(info))
        if not ok:
            logger.warning("WinHttpSetDefaultProxyConfiguration 返回 False")
    except Exception:
        pass  # 静默失败，不影响主流程


def _report_progress(message: str, percent: int, callback=None):
    """通过回调报告进度。"""
    if callback:
        callback(message, percent)