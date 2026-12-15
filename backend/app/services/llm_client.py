import json
import re

import httpx

from app.schemas.analysis import DiagnosisRequest
from app.services import ai_credentials
from app.services.ai_credentials import ConfigurationError, Connection


class ProviderError(RuntimeError):
    def __init__(self, status_code: int, code: str = "") -> None:
        self.status_code = status_code
        self.code = code
        super().__init__("AI provider returned an error")


def public_ai_error(error: Exception) -> str:
    if isinstance(error, ConfigurationError):
        return str(error)
    if isinstance(error, httpx.TimeoutException):
        return "模型请求超时，请稍后重试。"
    if isinstance(error, httpx.RequestError):
        return "无法连接模型服务，请检查网络。"
    if isinstance(error, ProviderError):
        if error.status_code == 402 or error.code in {"insufficient_quota", "1008"}:
            return "模型账户额度或余额不足。"
        if error.status_code in {401, 403} or error.code == "1004":
            return "模型鉴权失败，请检查当前套餐、密钥和模型权限。"
        if error.status_code == 429 or error.code == "1002":
            return "模型请求受限，请检查套餐额度或稍后重试。"
        if error.status_code in {400, 404, 422}:
            return "模型服务拒绝请求，请核对套餐和模型 ID。"
    return "模型服务暂不可用，请稍后重试。"


def _extract_responses_text(data: dict) -> str:
    direct = data.get("output_text")
    if isinstance(direct, str) and direct.strip():
        return direct
    parts: list[str] = []
    for item in data.get("output") or ():
        if not isinstance(item, dict):
            continue
        for block in item.get("content") or ():
            if isinstance(block, dict) and block.get("type") in {"output_text", "text"}:
                text = block.get("text")
                if isinstance(text, str):
                    parts.append(text)
    if parts:
        return "\n".join(parts)
    raise ProviderError(502)


def _extract_google_text(data: dict) -> str:
    candidates = data.get("candidates")
    if not isinstance(candidates, list) or not candidates:
        raise ProviderError(502)
    parts = ((candidates[0] or {}).get("content") or {}).get("parts")
    if not isinstance(parts, list):
        raise ProviderError(502)
    texts = [
        part["text"]
        for part in parts
        if isinstance(part, dict) and isinstance(part.get("text"), str) and not part.get("thought")
    ]
    return "\n".join(texts)


def _anthropic_endpoint(url: str) -> str:
    return f"{url}/messages" if url.endswith(("/v1", "/inference/anthropic")) else f"{url}/v1/messages"


def _complete(conn: Connection, system: str, prompt: str, *, verify: bool = False) -> str:
    url = conn.base_url.rstrip("/")
    protocol = conn.effective_protocol
    headers = {"User-Agent": "AmpScopeAI/0.1"}
    clean_prompt = prompt.replace(conn.key, "[已隐藏]") if conn.key else prompt

    if protocol == "anthropic":
        endpoint = _anthropic_endpoint(url)
        if conn.key:
            headers["x-api-key"] = conn.key
        headers["anthropic-version"] = "2023-06-01"
        payload: dict[str, object] = {
            "model": conn.model,
            "messages": [{"role": "user", "content": clean_prompt}],
            "system": system,
            "max_tokens": 256 if verify else 4096,
        }
    elif protocol == "google-generative-ai":
        endpoint = f"{url}/models/{conn.model}:generateContent"
        if conn.key:
            headers["x-goog-api-key"] = conn.key
        payload = {
            "contents": [{"role": "user", "parts": [{"text": clean_prompt}]}],
        }
        if system:
            payload["systemInstruction"] = {"parts": [{"text": system}]}
        if verify:
            payload["generationConfig"] = {"maxOutputTokens": 256}
    elif protocol == "openai-responses":
        endpoint = f"{url}/responses"
        if conn.key:
            headers["Authorization"] = f"Bearer {conn.key}"
        payload = {"model": conn.model, "input": clean_prompt}
        if system:
            payload["instructions"] = system
        if verify:
            payload["max_output_tokens"] = 256
    else:
        endpoint = f"{url}/chat/completions"
        if conn.key:
            headers["Authorization"] = f"Bearer {conn.key}"
        messages = [{"role": "user", "content": clean_prompt}]
        if system:
            messages.insert(0, {"role": "system", "content": system})
        payload = {"model": conn.model, "messages": messages}
        if verify:
            token_parameter = (
                "max_completion_tokens" if conn.profile.id == "openai" else "max_tokens"
            )
            payload[token_parameter] = 256

    with httpx.Client(timeout=15 if verify else 90, follow_redirects=False) as client:
        result = client.post(endpoint, headers=headers, json=payload)
    try:
        data = result.json()
    except ValueError:
        raise ProviderError(result.status_code) from None
    if not isinstance(data, dict):
        raise ProviderError(result.status_code)
    error = data.get("error")
    if isinstance(error, dict):
        raise ProviderError(result.status_code, str(error.get("code", "")))
    if not result.is_success:
        raise ProviderError(result.status_code)
    minimax_status = data.get("base_resp") or {}
    if minimax_status.get("status_code", 0) != 0:
        raise ProviderError(502, str(minimax_status["status_code"]))
    try:
        if protocol == "anthropic":
            content = "\n".join(
                block["text"] for block in data["content"] if block["type"] == "text"
            )
        elif protocol == "google-generative-ai":
            content = _extract_google_text(data)
        elif protocol == "openai-responses":
            content = _extract_responses_text(data)
        else:
            content = data["choices"][0]["message"].get("content") or ""
    except (IndexError, KeyError, TypeError):
        raise ProviderError(502) from None
    if not isinstance(content, str):
        raise ProviderError(502)
    content = re.sub(r"<think>.*?(?:</think>|\Z)", "", content, flags=re.DOTALL | re.IGNORECASE)
    if conn.key:
        content = content.replace(conn.key, "[已隐藏]")
    return content.strip()


def verify_connection(profile_id: str) -> None:
    conn = ai_credentials.credential(profile_id)
    if not conn.key and conn.source != "local":
        raise ConfigurationError("请先保存该套餐的 API Key。")
    _complete(conn, "", "Reply with OK.", verify=True)
    ai_credentials.mark_verified(conn)


SYSTEM_PROMPT = """你是一位资深的模拟电路与放大器故障诊断专家。
你必须严格遵守【事实锚定（Fact-Grounding）】原则：
1. 你只能基于用户提供的实测物理指标 JSON（基频、Vpp、Vrms、THD、谐波幅值、双通道增益 dB 等）
   和电路背景信息进行推理。
2. 结论中必须显式引用具体实测数值作为证据（例如：“实测 THD 为 X%，且 2/3 次谐波分别为 …”）。
3. 严禁编造未提供的元器件型号、测试条件、电源电压或未测量的波形参数；
   若信息不足以确定单一根因，请明确列出假设条件及下一步建议测量项。
4. 输出结构保持清晰：核心结论、实测数据依据、可能电路故障原因
   （如削波失真、交越失真、静态工作点偏移、电源纹波或自激振荡等）、排查建议。
5. null 表示该项不可用，不能以零代替。当提供分通道证据时，注明所引用的通道。
6. 引用 THD 时，从 harmonics 中读取 2 阶及以上的实际统计阶次并一起注明。
   阶次缺失时注明统计范围未知。只有统计阶次相同的 THD 才直接比较。"""


def _mock_summary(request: DiagnosisRequest) -> str:
    metrics = request.metrics
    frequency = (
        f"{metrics.freq_fundamental} Hz" if metrics.freq_fundamental is not None else "不可用"
    )
    thd = "不可用"
    if metrics.thd_percent is not None:
        orders = [str(h.order) for h in metrics.harmonics if h.order >= 2]
        scope = f"第 {'、'.join(orders)} 阶" if orders else "阶次未知"
        thd = f"{metrics.thd_percent}%（{scope}）"
    gain = f"、双通道增益 {metrics.gain_db} dB" if metrics.gain_db is not None else ""
    return (
        "【当前 API 通道未配置密钥，以下为本地占位诊断】\n\n"
        f"- 实测摘要：基频 {frequency}，Vpp {metrics.vpp} V，Vrms {metrics.vrms} V，"
        f"THD {thd}{gain}（采样点数 {metrics.sample_count}）。\n"
        "- 通过工具栏的「AI 配置」选择模型并保存对应套餐的 API Key。"
    )


def diagnose_amplifier(request: DiagnosisRequest) -> tuple[str, str, bool]:
    conn = ai_credentials.credential()
    if not conn.key and conn.source != "local":
        return _mock_summary(request), "mock-local", True

    metrics_json = json.dumps(request.metrics.model_dump(), ensure_ascii=False, indent=2)
    user_prompt = (
        f"波形文件：{request.filename}\n"
        f"电路背景补充：{request.circuit_context or '未提供额外电路背景'}\n\n"
        f"实测物理指标 JSON：\n```json\n{metrics_json}\n```\n\n"
        "请严格依据以上实测数值给出放大电路波形诊断报告。"
    )
    content = _complete(conn, SYSTEM_PROMPT, user_prompt)
    return content or "模型未返回有效诊断内容。", conn.model, False
