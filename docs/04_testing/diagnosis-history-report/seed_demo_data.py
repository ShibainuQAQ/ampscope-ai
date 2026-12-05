"""生成任务 04 验收所需的演示数据（写入运行中的后端历史库）。

用法（先在仓库根目录启动后端）：

    backend\\.venv\\Scripts\\python -m uvicorn app.main:app --app-dir backend --port 8000
    backend\\.venv\\Scripts\\python docs/04_testing/diagnosis-history-report/seed_demo_data.py

脚本会通过公开接口完成两次真实诊断（未配置 API Key 时后端返回占位结果），
并直接在 SQLite 中补写一条“旧版本”记录（缺少列映射与大部分指标字段），
用于验证历史详情对旧记录的兼容展示。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import httpx

REPO_ROOT = Path(__file__).resolve().parents[3]
SAMPLES = REPO_ROOT / "docs" / "04_testing" / "oscilloscope" / "samples"
DEFAULT_BASE = "http://127.0.0.1:8000"


def upload(client: httpx.Client, path: Path) -> dict:
    with path.open("rb") as handle:
        response = client.post("/api/upload", files={"file": (path.name, handle, "text/csv")})
    response.raise_for_status()
    return response.json()


def metrics(client: httpx.Client, file_id: str, mapping: dict) -> dict:
    response = client.post("/api/analysis/metrics", json={"file_id": file_id, "mapping": mapping})
    response.raise_for_status()
    return response.json()


def diagnose(client: httpx.Client, payload: dict) -> dict:
    response = client.post("/api/diagnosis", json=payload)
    response.raise_for_status()
    return response.json()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default=DEFAULT_BASE, help="后端地址")
    parser.add_argument(
        "--data-dir",
        default=str(REPO_ROOT / "data"),
        help="后端 DATA_DIR（默认仓库根目录下 data/）",
    )
    args = parser.parse_args()

    with httpx.Client(base_url=args.base, timeout=120) as client:
        # 1) 双通道样本：可测到 26.02 dB 增益，用于报告指标展示。
        dual = upload(client, SAMPLES / "dual_s_V.csv")
        dual_mapping = {
            "time_col": "time_s",
            "ch1_col": "vout_V",
            "ch2_col": "vin_V",
            "time_scale": 1.0,
            "ch1_scale": 1.0,
            "ch2_scale": 1.0,
        }
        dual_metrics = metrics(client, dual["file_id"], dual_mapping)
        dual_result = diagnose(
            client,
            {
                "file_id": dual["file_id"],
                "filename": dual["filename"],
                "mapping": dual_mapping,
                "metrics": dual_metrics,
                "circuit_context": "共射放大电路，Vcc = 12V，输入 1kHz 100mV 正弦波，输出疑似削波失真。",
            },
        )

        # 2) 单通道样本：验证 ms / mV 单位换算后的指标与报告单位。
        single = upload(client, SAMPLES / "single_ms_mV.csv")
        single_mapping = {
            "time_col": "Time(ms)",
            "ch1_col": "CH1(mV)",
            "ch2_col": None,
            "time_scale": 0.001,
            "ch1_scale": 0.001,
            "ch2_scale": 1.0,
        }
        single_metrics = metrics(client, single["file_id"], single_mapping)
        single_result = diagnose(
            client,
            {
                "file_id": single["file_id"],
                "filename": single["filename"],
                "mapping": single_mapping,
                "metrics": single_metrics,
                "circuit_context": "单级电压跟随器，输入 1kHz 500mV，输出幅度基本一致。",
            },
        )

    # 3) 旧版本记录：缺少 mapping，仅保留部分指标字段。
    sys.path.insert(0, str(REPO_ROOT / "backend"))
    from app.services.history_store import save_history_record  # noqa: E402

    legacy_id = save_history_record(
        db_path=Path(args.data_dir) / "history.db",
        filename="legacy_2025.csv",
        mapping=None,
        metrics={"vpp": 1.52, "vrms": 0.531},
        diagnosis="旧版本占位诊断文本：记录写入较早，未保存列映射与完整指标。",
        model="mock-local",
    )

    print(
        json.dumps(
            {
                "dual_record": dual_result["history_id"],
                "single_record": single_result["history_id"],
                "legacy_record": legacy_id,
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
