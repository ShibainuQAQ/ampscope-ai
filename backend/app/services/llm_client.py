import json

from openai import APIConnectionError, APIStatusError, APITimeoutError, OpenAI

from app.core.config import settings
from app.schemas.analysis import DiagnosisRequest
from app.services import kimi_credentials


def public_kimi_error(error: Exception) -> str:
    if isinstance(error, APITimeoutError):
        return "Kimi 请求超时，请稍后重试。"
    if isinstance(error, APIConnectionError):
        return "无法连接 Kimi，请检查网络。"
    if isinstance(error, APIStatusError):
        if error.status_code in (401, 403):
            return "Kimi 鉴权失败，请检查 API Key 及权限。"
        if error.status_code == 402:
            return "Kimi 余额或额度不足。"
        if error.status_code == 429:
            return "Kimi 请求受限，请检查额度或稍后重试。"
        if error.status_code in (400, 404):
            return "Kimi 拒绝了请求，请检查模型和服务地址。"
    return "Kimi 服务暂不可用，请稍后重试。"


def test_kimi_connection() -> None:
    key, _, url = kimi_credentials.credential()
    if not key:
        raise ValueError("请先保存 API Key。")
    with OpenAI(api_key=key, base_url=url, timeout=10, max_retries=0) as client:
        client.models.list()
    kimi_credentials.mark_verified(key, url)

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


def diagnose_amplifier(request: DiagnosisRequest) -> tuple[str, str, bool]:
    """Run fact-anchored AI diagnosis via Kimi (OpenAI-compatible API) or return mock notice."""
    metrics_json = json.dumps(request.metrics.model_dump(), ensure_ascii=False, indent=2)

    api_key, _, base_url = kimi_credentials.credential()
    if not api_key:
        frequency = request.metrics.freq_fundamental
        thd = request.metrics.thd_percent
        frequency_text = f"{frequency} Hz" if frequency is not None else "不可用"
        thd_text = f"{thd}%" if thd is not None else "不可用"
        if thd is not None:
            orders = [str(h.order) for h in request.metrics.harmonics if h.order >= 2]
            scope = f"第 {'、'.join(orders)} 阶" if orders else "阶次未知"
            thd_text = f"{thd_text}（{scope}）"
        gain_text = (
            f"、双通道增益 {request.metrics.gain_db} dB"
            if request.metrics.gain_db is not None
            else ""
        )
        mock_summary = (
            "【未配置 MOONSHOT_API_KEY，当前返回本地事实锚定占位诊断】\n\n"
            f"- 实测摘要：基频 {frequency_text}，"
            f"Vpp {request.metrics.vpp} V，Vrms {request.metrics.vrms} V，"
            f"THD {thd_text}{gain_text}"
            f"（采样点数 {request.metrics.sample_count}）。\n"
            "- 下一步：请打开工具栏的「AI 配置」或配置 `MOONSHOT_API_KEY`，"
            "系统将调用 Kimi 模型结合上述实测指标生成完整故障归因。"
        )
        return mock_summary, "mock-local", True

    user_prompt = (
        f"波形文件：{request.filename}\n"
        f"电路背景补充：{request.circuit_context or '未提供额外电路背景'}\n\n"
        f"实测物理指标 JSON：\n```json\n{metrics_json}\n```\n\n"
        "请严格依据以上实测数值给出放大电路波形诊断报告。"
    )

    with OpenAI(api_key=api_key, base_url=base_url, timeout=40, max_retries=0) as client:
        response = client.chat.completions.create(
            model=settings.kimi_model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt.replace(api_key, "[已隐藏]")},
            ],
            temperature=0.2,
        )
    content = response.choices[0].message.content or "模型未返回有效诊断内容。"
    return content.replace(api_key, "[已隐藏]"), settings.kimi_model, False
