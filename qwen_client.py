# -*- coding: utf-8 -*-
"""
通义千问 (DashScope) API 封装
-----------------------------
调用 Qwen 大模型分析航空公司年报 PDF 文本。
核心逻辑：将 PDF 文本发送给 AI，要求返回结构化 JSON
（包含 metrics 财务指标 + trend 趋势数据 + summary 分析报告），
解决了之前 KPI 卡片永远显示 "—" 的问题。

处理流程：
  1. 构造 System Prompt（要求 JSON 格式输出）
  2. 发送 HTTP 请求到 DashScope API
  3. 解析 AI 返回的 JSON（失败时降级为纯文本）
  4. 标准化为内部统一格式
"""

import ctypes
import ctypes.wintypes
import json
import logging
import os
import time

import requests

from config import get_config

# ---------------------------------------------------------------------------
# 模块加载时彻底禁用所有代理环境变量
# 避免 Windows IE 代理设置干扰 requests 库的直连请求
# ---------------------------------------------------------------------------
for _k in (
    "HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy",
    "ALL_PROXY", "all_proxy", "NO_PROXY", "no_proxy",
):
    os.environ.pop(_k, None)

logger = logging.getLogger("aviation_extractor.qwen")

# ===========================================================================
# System Prompt — 告诉 AI 以什么角色、什么格式返回数据
# ===========================================================================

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
  "summary": "完整的分析报告文本，包含以下四个章节：\n\\n一、📋 核心运营与底层财务数据（定量穿透）\\n- 营业收入：XX 亿元（同比±XX%）\\n- 归母净利润：XX 亿元（同比±XX%）\\n- 营业成本：XX 亿元（其中航油成本 XX 亿元，占比 XX%）\\n- 运力投放(ASK)：XX 百万（同比±XX%）\\n- 旅客周转量(RPK)：XX 百万（同比±XX%）\\n- 实际客座率：XX%（同比±XXpp）\\n- 机队规模：XX 架（净增 XX 架）\\n- 资产负债率：XX%\\n- 研发投入：XX 亿元\\n\\n二、📍 首席成本风险死穴排查\\n- 航油成本穿透：精确计算航油成本占总成本比例\\n- 套保比例分析：从衍生金融工具附注中查找套保名义金额，对比年航油消耗总量，计算真实套保比例\\n- 风险量化结论：对油价敞口、汇率敞口进行量化评估（高/中/低）\\n\\n三、📍 经营深度剖析\\n3.1 盈利质量归因\\n3.2 运营效率诊断\\n3.3 成本结构拆解\\n\\n四、📄 首席分析师硬核结论\\n4.1 营收天花板研判\\n4.2 可观测投资介入信号\\n4.3 核心风险矩阵（至少4个风险因子）"
```

**重要规则：**
1. 必须返回有效的 JSON，不要添加 ```json 代码块标记之外的文字
2. metrics 中的数值必须是纯数字（整数或小数），不要带单位或百分号
3. 报告中找不到的数据填 null
4. summary 中的分析必须有深度，至少 1000 字，每个结论都要有数据支撑
5. 投资信号必须具体可验证，给出明确的观测指标和阈值"""


# ===========================================================================
# 公开 API
# ===========================================================================

def call_qwen_extraction(
    file_bytes: bytes,
    pdf_text: str,
    file_name: str = "",
    progress_callback=None,
) -> dict:
    """
    将 PDF 文本发送给通义千问 AI 进行分析提取。

    这是整个项目的核心函数，分为两步：
      1. 调用 DashScope API（最多重试 3 次）
      2. 解析 AI 返回的 JSON（失败则降级为纯文本）

    Parameters
    ----------
    file_bytes : bytes
        PDF 文件的原始字节（备用，当前未使用）。
    pdf_text : str
        从 PDF 中提取的纯文本内容。
    file_name : str
        上传的文件名，用于日志。
    progress_callback : callable or None
        可选的进度回调函数，签名: callback(message: str, percent: int)。

    Returns
    -------
    dict
        标准化后的分析结果，结构为：
        {
            "airline_name": str or None,
            "year": int or None,
            "metrics": {...},
            "trend": [...],
            "summary": str,
        }
    """
    cfg = get_config()

    # 构造 API 请求
    payload = _build_api_payload(cfg, pdf_text)

    # 调用 API（带重试）
    raw_response = _call_api_with_retry(cfg, payload, progress_callback)

    # 解析响应
    result = _parse_qwen_response(raw_response)

    logger.info("Qwen 提取完成: airline=%s", result.get("airline_name"))
    return result


# ===========================================================================
# 内部函数 — API 请求构造与调用
# ===========================================================================

def _build_api_payload(cfg: dict, pdf_text: str) -> dict:
    """
    构造发送给 DashScope API 的 JSON payload。

    包括：
    - system prompt: 告诉 AI 角色定位和输出格式
    - user content: PDF 文本内容（限制为 max_pdf_chars 字符）
    """
    return {
        "model": cfg["qwen_model"],
        "messages": [
            {"role": "system", "content": QWEN_SYSTEM_PROMPT},
            {
                "role": "user",
                "content": f"以下是航空公司年报PDF文本内容，请分析：\n\n{pdf_text[:cfg['max_pdf_chars']]}",
            },
        ],
        "temperature": cfg["qwen_temperature"],
        "max_tokens": cfg["qwen_max_tokens"],
    }


def _call_api_with_retry(
    cfg: dict,
    payload: dict,
    progress_callback=None,
) -> str:
    """
    调用 DashScope API，失败时最多重试 3 次。

    重试策略：
    - 超时 (Timeout): 等待 3 秒后重试
    - 连接错误 (ConnectionError): 等待 3 秒后重试
    - 代理错误 (ProxyError): 强制禁用 Windows 代理后重试

    Raises
    ------
    RuntimeError
        当 3 次重试全部失败时抛出。
    """
    max_retries = 3
    last_error = None

    for attempt in range(max_retries):
        try:
            if progress_callback:
                progress_callback("正在调用 AI 分析...", 40)

            resp = requests.post(
                url=cfg["dashscope_base_url"],
                headers={
                    "Authorization": f"Bearer {cfg['dashscope_api_key']}",
                    "Content-Type": "application/json",
                },
                json=payload,
                timeout=cfg["qwen_timeout"],
            )
            resp.raise_for_status()

            body = resp.json()
            content = body["choices"][0]["message"]["content"]
            logger.info(
                "API 调用成功: model=%s, tokens_used=%s",
                body.get("model", "unknown"),
                body.get("usage", {}).get("total_tokens", "?"),
            )
            return content

        except requests.exceptions.Timeout:
            last_error = RuntimeError(
                f"请求超时 ({cfg['qwen_timeout']}s)"
            )
            logger.warning("请求超时 (attempt=%d)", attempt + 1)
            if attempt < max_retries - 1:
                time.sleep(3)

        except requests.exceptions.ConnectionError as e:
            last_error = RuntimeError(f"网络连接失败: {e}")
            logger.warning("连接失败 (attempt=%d): %s", attempt + 1, e)
            if attempt < max_retries - 1:
                time.sleep(3)

        except requests.exceptions.ProxyError as e:
            last_error = RuntimeError(f"代理连接失败: {e}")
            logger.warning(
                "代理错误 (attempt=%d)，尝试禁用代理后重试: %s",
                attempt + 1, e,
            )
            # 强制禁用 Windows 系统代理后重试
            _disable_windows_proxy()
            if attempt < max_retries - 1:
                time.sleep(3)

    raise last_error or RuntimeError("API 调用失败，已达最大重试次数")


# ===========================================================================
# 内部函数 — 响应解析与标准化
# ===========================================================================

def _parse_qwen_response(raw_text: str) -> dict:
    """
    解析 Qwen 返回的文本，提取 JSON 结构。

    策略：
      1. 尝试从文本中提取 JSON 对象
      2. 解析成功 → 标准化输出
      3. 解析失败 → 降级为纯文本，整体作为 summary

    Returns
    -------
    dict
        {"airline_name": str|None, "year": int|None,
         "metrics": dict, "trend": list, "summary": str}
    """
    text = raw_text.strip()

    # 尝试定位 JSON 对象的起止位置
    json_start = text.find("{")
    json_end = text.rfind("}")

    if json_start != -1 and json_end != -1 and json_start < json_end:
        json_str = text[json_start: json_end + 1]
        try:
            data = json.loads(json_str)
            # 只要解析出有效数据就使用
            if isinstance(data, dict) and (
                data.get("metrics")
                or data.get("summary")
                or data.get("airline_name")
            ):
                logger.info(
                    "成功解析 Qwen JSON 响应: airline=%s, year=%s",
                    data.get("airline_name"),
                    data.get("report_year"),
                )
                return _normalize_qwen_output(data)
        except json.JSONDecodeError as e:
            logger.warning("JSON 解析失败，回退到纯文本模式: %s", e)

    # 降级：将整个响应当作 summary 文本
    logger.info("Qwen 返回非 JSON 格式，作为纯文本报告处理")
    clean = _strip_markdown_fences(text)
    return {
        "airline_name": None,
        "year": None,
        "metrics": {},
        "trend": [],
        "summary": clean,
    }


def _strip_markdown_fences(text: str) -> str:
    """
    去除 Markdown 代码块标记（```...```）。
    用于处理 AI 返回的文本被包裹在代码块中的情况。
    """
    if not text.startswith("```"):
        return text

    lines = text.split("\n")
    # 去除开头的 ```json 或 ```
    if lines and lines[0].startswith("```"):
        lines = lines[1:]
    # 去除结尾的 ```
    if lines and lines[-1].strip() == "```":
        lines = lines[:-1]
    return "\n".join(lines)


def _normalize_qwen_output(data: dict) -> dict:
    """
    将 Qwen 返回的原始 JSON 标准化为统一的内部格式。

    目的是屏蔽 AI 输出格式的微小变化，让下游代码处理一致的结构。

    Parameters
    ----------
    data : dict
        AI 返回的原始 JSON 字典。

    Returns
    -------
    dict
        标准化后的字典，固定包含 airline_name, year, metrics, trend, summary 五个字段。
    """
    raw_metrics = data.get("metrics") or {}

    # 只提取我们关心的 12 个指标，忽略 AI 可能多返回的字段
    metrics = {
        "revenue":           raw_metrics.get("revenue"),
        "operating_cost":    raw_metrics.get("operating_cost"),
        "net_profit":        raw_metrics.get("net_profit"),
        "fuel_cost":         raw_metrics.get("fuel_cost"),
        "rd_expense":        raw_metrics.get("rd_expense"),
        "fleet_size":        raw_metrics.get("fleet_size"),
        "passenger_volume":  raw_metrics.get("passenger_volume"),
        "load_factor":       raw_metrics.get("load_factor"),
        "ask":               raw_metrics.get("ask"),
        "rpk":               raw_metrics.get("rpk"),
        "total_assets":      raw_metrics.get("total_assets"),
        "debt_ratio":        raw_metrics.get("debt_ratio"),
    } if raw_metrics else {}

    return {
        "airline_name": data.get("airline_name"),
        "year":          data.get("report_year"),
        "metrics":       metrics,
        "trend":         data.get("trend", []),
        "summary":       data.get("summary", ""),
    }


# ===========================================================================
# 内部函数 — Windows 代理处理
# ===========================================================================

def _disable_windows_proxy():
    """
    通过 WinHTTP API 禁用 Windows 系统代理设置。

    这是解决 Windows IE 代理干扰 requests/urllib3 请求的关键——
    在遇到 ProxyError 时调用，确保后续请求直连不走代理。
    """
    try:
        winhttp = ctypes.windll.winhttp

        class WINHTTP_PROXY_INFO(ctypes.Structure):
            _fields_ = [
                ("dwAccessType", ctypes.wintypes.DWORD),
                ("lpszProxy", ctypes.c_wintypes.LPWSTR),
                ("lpszProxyBypass", ctypes.c_wintypes.LPWSTR),
            ]

        # 1 = WINHTTP_ACCESS_TYPE_NO_PROXY（直连模式）
        info = WINHTTP_PROXY_INFO(1, None, None)
        ok = winhttp.WinHttpSetDefaultProxyConfiguration(ctypes.byref(info))
        if not ok:
            logger.warning("WinHttpSetDefaultProxyConfiguration 返回 False")
    except Exception:
        # 静默失败，不影响主流程
        pass
