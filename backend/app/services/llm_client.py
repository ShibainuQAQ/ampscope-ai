import json

from openai import OpenAI

from app.core.config import settings
from app.schemas.analysis import DiagnosisRequest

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

    if not settings.moonshot_api_key.strip():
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
            "- 下一步：请在 `.env` 中配置 `MOONSHOT_API_KEY` 后重试，"
            "系统将调用 Kimi 模型结合上述实测指标生成完整故障归因。"
        )
        return mock_summary, "mock-local", True

    client = OpenAI(
        api_key=settings.moonshot_api_key,
        base_url=settings.kimi_base_url,
    )

    user_prompt = (
        f"波形文件：{request.filename}\n"
        f"电路背景补充：{request.circuit_context or '未提供额外电路背景'}\n\n"
        f"实测物理指标 JSON：\n```json\n{metrics_json}\n```\n\n"
        "请严格依据以上实测数值给出放大电路波形诊断报告。"
    )

    response = client.chat.completions.create(
        model=settings.kimi_model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.2,
    )
    content = response.choices[0].message.content or "模型未返回有效诊断内容。"
    return content, settings.kimi_model, False
