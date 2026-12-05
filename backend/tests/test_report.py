from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.main import app
from app.services.history_store import save_history_record

FULL_MAPPING = {
    "time_col": "time_s",
    "ch1_col": "vout_V",
    "ch2_col": "vin_V",
    "time_scale": 1.0,
    "ch1_scale": 1.0,
    "ch2_scale": 1.0,
}

FULL_METRICS = {
    "freq_fundamental": 1000.0,
    "vpp": 4.0,
    "vrms": 1.4142,
    "thd_percent": 10.0,
    "harmonics": [
        {"order": 1, "frequency_hz": 1000.0, "amplitude_v": 2.0},
        {"order": 2, "frequency_hz": 2000.0, "amplitude_v": 0.2},
        {"order": 3, "frequency_hz": 3000.0, "amplitude_v": 0.1},
    ],
    "gain_db": 26.02,
    "sample_count": 2000,
    "distortion": {
        "ch1": {
            "positive_peak_v": 2.0,
            "negative_peak_v": -2.0,
            "half_wave_asymmetry_percent": 0.5,
            "upper_flatness_percent": 1.2,
            "lower_flatness_percent": 1.1,
            "zero_crossing_flatness_percent": 0.8,
        },
        "ch2": None,
    },
    "spectrum_unavailable_reason": None,
}


def _seed_record(tmp_path: Path, **overrides: object) -> int:
    payload = {
        "filename": "放大电路_双通道.csv",
        "mapping": FULL_MAPPING,
        "metrics": FULL_METRICS,
        "diagnosis": "核心结论：输出存在偶次谐波失真。实测 THD 为 10.000%。",
        "model": "kimi-k2-turbo-preview",
    }
    payload.update(overrides)
    return save_history_record(
        db_path=tmp_path / "history.db",
        filename=str(payload["filename"]),
        mapping=payload["mapping"],  # type: ignore[arg-type]
        metrics=payload["metrics"],  # type: ignore[arg-type]
        diagnosis=str(payload["diagnosis"]),
        model=str(payload["model"]),
    )


def test_report_post_returns_markdown_attachment(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "data_dir", tmp_path)
    record_id = _seed_record(tmp_path)

    with TestClient(app) as client:
        response = client.post("/api/report", json={"record_id": record_id})

    assert response.status_code == 200
    content_type = response.headers["content-type"]
    assert content_type.startswith("text/markdown")
    assert "charset=utf-8" in content_type
    assert response.headers["content-disposition"] == (
        f'attachment; filename="ampscope-report-{record_id}.md"'
    )

    body = response.text
    assert body.startswith("# AmpScope AI 放大电路诊断报告")
    assert f"诊断记录编号 | #{record_id}" in body
    assert "放大电路_双通道.csv" in body
    assert "| 时间列 | time_s |" in body
    assert "| CH1 列 | vout_V |" in body
    assert "| CH2 列 | vin_V |" in body
    assert "1000.00 Hz" in body
    assert "4.0000 V" in body
    assert "10.000%（第 2–3 阶）" in body
    assert "26.02 dB" in body
    assert "| 2 | 2000.00 | 0.2000 |" in body
    assert "波形失真证据（时间域）" in body
    assert "核心结论：输出存在偶次谐波失真。" in body
    assert "kimi-k2-turbo-preview" in body
    assert "真实模型输出" in body


def test_report_get_variant_matches_post(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "data_dir", tmp_path)
    record_id = _seed_record(tmp_path)

    with TestClient(app) as client:
        post = client.post("/api/report", json={"record_id": record_id})
        get = client.get(f"/api/report/{record_id}")

    assert get.status_code == 200

    def _strip_generated_at(text: str) -> str:
        return "\n".join(
            line for line in text.splitlines() if not line.startswith("| 报告生成时间 |")
        )

    assert _strip_generated_at(get.text) == _strip_generated_at(post.text)
    assert get.headers["content-disposition"] == (
        f'attachment; filename="ampscope-report-{record_id}.md"'
    )


@pytest.mark.parametrize("method", ["post", "get"])
def test_report_missing_record_returns_404(
    method: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "data_dir", tmp_path)
    with TestClient(app) as client:
        if method == "post":
            response = client.post("/api/report", json={"record_id": 999})
        else:
            response = client.get("/api/report/999")
    assert response.status_code == 404
    assert "not found" in response.json()["detail"]


def test_report_rejects_invalid_record_id(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "data_dir", tmp_path)
    with TestClient(app) as client:
        response = client.post("/api/report", json={"record_id": 0})
    assert response.status_code == 422


def test_report_tolerates_legacy_partial_record(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Old records may miss mapping, harmonics, gain and most metric keys."""
    monkeypatch.setattr(settings, "data_dir", tmp_path)
    record_id = _seed_record(
        tmp_path,
        filename="legacy.csv",
        mapping=None,
        metrics={"vpp": 1.5, "vrms": 0.53},
        diagnosis="旧版本占位诊断文本",
        model="mock-local",
    )

    with TestClient(app) as client:
        response = client.post("/api/report", json={"record_id": record_id})

    assert response.status_code == 200
    body = response.text
    assert "该记录未保存列映射信息" in body
    assert "1.5000 V" in body
    assert "基频 | 不可用" in body
    assert "谐波分量：不可用" in body
    assert "占位结果（未调用真实模型）" in body
    assert "旧版本占位诊断文本" in body
