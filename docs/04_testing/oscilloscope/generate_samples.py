from pathlib import Path

import numpy as np

SAMPLES_DIR = Path(__file__).resolve().parent / "samples"


def main() -> None:
    SAMPLES_DIR.mkdir(parents=True, exist_ok=True)

    fs = 100_000.0
    n_samples = 2000
    t_sec = np.arange(n_samples, dtype=np.float64) / fs

    # 1. single_ms_mV.csv: Time(ms), CH1(mV), 1 kHz, 500 mV amplitude
    t_ms = t_sec * 1000.0
    ch1_mv = 500.0 * np.sin(2.0 * np.pi * 1000.0 * t_sec)
    single_data = np.column_stack([t_ms, ch1_mv])
    np.savetxt(
        SAMPLES_DIR / "single_ms_mV.csv",
        single_data,
        delimiter=",",
        header="Time(ms),CH1(mV)",
        comments="",
        fmt="%.6f",
    )

    # 2. dual_s_V.csv: time_s, vout_V, vin_V (inverting 20x, 0.1 V -> -2.0 V)
    vin = 0.1 * np.sin(2.0 * np.pi * 1000.0 * t_sec)
    vout = -2.0 * np.sin(2.0 * np.pi * 1000.0 * t_sec)
    dual_data = np.column_stack([t_sec, vout, vin])
    np.savetxt(
        SAMPLES_DIR / "dual_s_V.csv",
        dual_data,
        delimiter=",",
        header="time_s,vout_V,vin_V",
        comments="",
        fmt="%.6f",
    )

    # 3. invalid_text_column.csv: time_s, note, ch1_V
    lines_invalid = ["time_s,note,ch1_V"]
    for idx in range(200):
        t_val = idx / fs
        v_val = np.sin(2.0 * np.pi * 1000.0 * t_val)
        lines_invalid.append(f"{t_val:.6f},invalid_text_{idx},{v_val:.6f}")
    (SAMPLES_DIR / "invalid_text_column.csv").write_text(
        "\n".join(lines_invalid) + "\n",
        encoding="utf-8",
    )

    # 4. single_column.csv: single column only
    lines_single_col = ["value"] + [f"{np.sin(idx * 0.1):.6f}" for idx in range(50)]
    (SAMPLES_DIR / "single_column.csv").write_text(
        "\n".join(lines_single_col) + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
