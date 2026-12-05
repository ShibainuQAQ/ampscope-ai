"""Markdown report generation for stored diagnosis records.

The builder only relies on fields that are actually persisted in the SQLite
history store.  Records written by older versions of the app may miss mapping
data or some metric keys, so every accessor below is defensive and renders
"不可用" instead of raising.
"""

from datetime import UTC, datetime
from typing import Any

from app.schemas.analysis import HistoryRecord

MOCK_MODEL_NAMES = {"mock-local"}


def _as_float(value: Any) -> float | None:
    """Best-effort conversion of a persisted metric value to float."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, int | float):
        return float(value)
    if isinstance(value, str):
        try:
            return float(value.strip())
        except ValueError:
            return None
    return None


def _fmt_number(
    value: Any,
    digits: int = 2,
    unit: str = "",
    *,
    unavailable: str = "不可用",
) -> str:
    number = _as_float(value)
    if number is None:
        return unavailable
    if unit:
        return f"{number:.{digits}f} {unit}"
    return f"{number:.{digits}f}"


def _fmt_scale(value: Any) -> str:
    number = _as_float(value)
    if number is None:
        return "不可用"
    if number == int(number):
        return str(int(number))
    return f"{number:g}"


def _fmt_text(value: Any, fallback: str = "不可用") -> str:
    if value is None:
        return fallback
    text = str(value).strip()
    return text if text else fallback


def _format_thd(metrics: dict[str, Any]) -> str:
    thd = _as_float(metrics.get("thd_percent"))
    if thd is None:
        reason = metrics.get("spectrum_unavailable_reason")
        if reason:
            return f"不可用（{_THD_UNAVAILABLE_REASONS.get(str(reason), str(reason))}）"
        return "不可用"

    harmonics = metrics.get("harmonics")
    orders: list[int] = []
    if isinstance(harmonics, list):
        for harmonic in harmonics:
            if isinstance(harmonic, dict):
                order = _as_float(harmonic.get("order"))
                if order is not None and order >= 2:
                    orders.append(int(order))

    value = f"{thd:.3f}%"
    if not orders:
        return f"{value}（阶次未知）"
    first, last = min(orders), max(orders)
    if first == last:
        return f"{value}（仅第 {first} 阶）"
    return f"{value}（第 {first}–{last} 阶）"


_THD_UNAVAILABLE_REASONS = {
    "ambiguous_fundamental": "基频不唯一，无法确定谐波阶次",
    "too_few_samples": "采样点不足",
    "too_few_cycles_for_thd": "窗口内完整周期不足",
    "near_dc": "信号接近直流",
}


def _format_harmonics_table(metrics: dict[str, Any]) -> list[str]:
    harmonics = metrics.get("harmonics")
    if not isinstance(harmonics, list) or not harmonics:
        return ["", "谐波分量：不可用（该记录未保存谐波数据）"]

    rows = ["", "### 谐波分量", "", "| 阶次 | 频率 (Hz) | 幅值 (V) |", "| --- | --- | --- |"]
    for harmonic in harmonics:
        if not isinstance(harmonic, dict):
            continue
        order = _as_float(harmonic.get("order"))
        frequency = _as_float(harmonic.get("frequency_hz"))
        amplitude = _as_float(harmonic.get("amplitude_v"))
        order_text = str(int(order)) if order is not None else "不可用"
        rows.append(
            f"| {order_text} | "
            f"{_fmt_number(frequency, 2, unavailable='不可用')} | "
            f"{_fmt_number(amplitude, 4, unavailable='不可用')} |"
        )
    return rows


def _format_distortion_evidence(metrics: dict[str, Any]) -> list[str]:
    distortion = metrics.get("distortion")
    if not isinstance(distortion, dict):
        return []

    ch1 = distortion.get("ch1")
    ch2 = distortion.get("ch2")
    if not isinstance(ch1, dict):
        return []

    channels: list[tuple[str, dict[str, Any]]] = [("CH1", ch1)]
    if isinstance(ch2, dict):
        channels.append(("CH2", ch2))

    rows = [
        "",
        "### 波形失真证据（时间域）",
        "",
        "| 通道 | 正峰值 (V) | 负峰值 (V) | 半波不对称 (%) | "
        "顶部平坦度 (%) | 底部平坦度 (%) | 过零平坦度 (%) |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for name, evidence in channels:
        rows.append(
            f"| {name} | "
            f"{_fmt_number(evidence.get('positive_peak_v'), 4)} | "
            f"{_fmt_number(evidence.get('negative_peak_v'), 4)} | "
            f"{_fmt_number(evidence.get('half_wave_asymmetry_percent'), 2)} | "
            f"{_fmt_number(evidence.get('upper_flatness_percent'), 2)} | "
            f"{_fmt_number(evidence.get('lower_flatness_percent'), 2)} | "
            f"{_fmt_number(evidence.get('zero_crossing_flatness_percent'), 2)} |"
        )
    return rows


def _format_mapping(mapping: Any) -> list[str]:
    rows = [
        "## 二、列映射（可追溯）",
        "",
    ]
    if not isinstance(mapping, dict) or not mapping:
        rows.append("该记录未保存列映射信息（可能由旧版本写入）。")
        return rows

    rows += [
        "| 项目 | 内容 |",
        "| --- | --- |",
        f"| 时间列 | {_fmt_text(mapping.get('time_col'))} |",
        f"| 时间倍率（→ 秒） | ×{_fmt_scale(mapping.get('time_scale'))} |",
        f"| CH1 列 | {_fmt_text(mapping.get('ch1_col'))} |",
        f"| CH1 倍率（→ 伏特） | ×{_fmt_scale(mapping.get('ch1_scale'))} |",
    ]
    ch2_col = mapping.get("ch2_col")
    if ch2_col:
        rows.append(f"| CH2 列 | {_fmt_text(ch2_col)} |")
        rows.append(f"| CH2 倍率（→ 伏特） | ×{_fmt_scale(mapping.get('ch2_scale'))} |")
    else:
        rows.append("| CH2 列 | 未使用 |")
    return rows


def _format_metrics(metrics: Any) -> list[str]:
    rows = [
        "## 三、实测物理指标",
        "",
    ]
    if not isinstance(metrics, dict) or not metrics:
        rows.append("该记录未保存实测物理指标。")
        return rows

    gain_db = metrics.get("gain_db")
    rows += [
        "| 指标 | 数值 |",
        "| --- | --- |",
        f"| 基频 | {_fmt_number(metrics.get('freq_fundamental'), 2, 'Hz')} |",
        f"| 峰峰值 Vpp | {_fmt_number(metrics.get('vpp'), 4, 'V')} |",
        f"| 有效值 Vrms | {_fmt_number(metrics.get('vrms'), 4, 'V')} |",
        f"| 总谐波失真 THD | {_format_thd(metrics)} |",
        f"| 双通道增益（CH1/CH2） | {_fmt_number(gain_db, 2, 'dB')} |",
        f"| 采样点数 | {_fmt_number(metrics.get('sample_count'), 0)} |",
    ]

    reason = metrics.get("spectrum_unavailable_reason")
    if reason:
        readable = _THD_UNAVAILABLE_REASONS.get(str(reason), str(reason))
        rows += ["", f"> 频谱指标说明：{readable}（`{reason}`）。"]

    rows += _format_harmonics_table(metrics)
    rows += _format_distortion_evidence(metrics)
    return rows


def _is_mock_model(model: str) -> bool:
    return model.strip().lower() in MOCK_MODEL_NAMES


def build_report_markdown(record: HistoryRecord) -> str:
    """Build a complete, self-contained Markdown report for one history record."""
    created_at = _fmt_text(record.created_at)
    model = _fmt_text(record.model)
    is_mock = _is_mock_model(model)
    metric_type = "占位结果（未调用真实模型）" if is_mock else "真实模型输出"

    lines: list[str] = [
        "# AmpScope AI 放大电路诊断报告",
        "",
        "> 本报告由 AmpScope AI 依据后端实测物理指标与 AI 故障归因自动生成，",
        f"> 全部内容可追溯至诊断记录 #{record.id}。",
        "",
        "## 一、基本信息",
        "",
        "| 项目 | 内容 |",
        "| --- | --- |",
        f"| 诊断记录编号 | #{record.id} |",
        f"| 记录创建时间 | {created_at} |",
        f"| 数据文件 | {_fmt_text(record.filename)} |",
        f"| 诊断模型 | {model} |",
        f"| 结果类型 | {metric_type} |",
        f"| 报告生成时间 | {datetime.now(UTC).isoformat(timespec='seconds')} |",
        "",
    ]

    lines += _format_mapping(record.mapping)
    lines.append("")
    lines += _format_metrics(record.metrics)
    lines.append("")

    lines += [
        "## 四、AI 故障归因结论",
        "",
        "> 以下内容为模型原始输出，未做修改；“事实锚定”提示词要求模型仅引用上表实测数值。",
        "",
    ]
    diagnosis = _fmt_text(record.diagnosis, fallback="该记录未保存诊断结论。")
    lines.append(diagnosis)
    lines.append("")

    lines += [
        "## 五、可追溯性与限制说明",
        "",
        f"- 数据来源：本地 SQLite 诊断历史库中的记录 #{record.id}。",
        "- 历史库当前未保存波形快照与选区范围，因此本报告不包含波形截图与选区窗口。",
    ]
    if is_mock:
        lines.append(
            "- 该记录为未配置 API Key 时的本地占位结果，不构成真实模型诊断结论。"
        )
    lines += [
        "- 报告中所有指标均来自后端实测计算，未经人工修改；"
        "标记为“不可用”的项表示该项未参与本次测量。",
        "",
    ]

    return "\n".join(lines)
