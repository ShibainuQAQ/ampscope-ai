import math
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.main import app
from app.schemas.analysis import ColumnMapping
from app.services.csv_parser import load_mapped_signals
from app.services.signal_metrics import compute_signal_metrics


def test_pure_sine_wave_metrics() -> None:
    fs = 100_000.0
    duration = 0.05
    t = np.arange(0.0, duration, 1.0 / fs)
    amp = 2.0
    ch1 = amp * np.sin(2.0 * np.pi * 1000.0 * t)

    result = compute_signal_metrics(t, ch1)

    assert abs(result.freq_fundamental - 1000.0) < 1.0
    assert abs(result.vpp - 4.0) < 0.01
    assert abs(result.vrms - amp / math.sqrt(2.0)) < 0.01
    assert result.thd_percent < 0.1
    assert result.gain_db is None


def test_sine_with_known_harmonics_and_gain() -> None:
    fs = 100_000.0
    duration = 0.05
    t = np.arange(0.0, duration, 1.0 / fs)

    a1 = 2.0
    a2 = 0.2
    a3 = 0.1
    ch1 = (
        a1 * np.sin(2.0 * np.pi * 1000.0 * t)
        + a2 * np.sin(2.0 * np.pi * 2000.0 * t)
        + a3 * np.sin(2.0 * np.pi * 3000.0 * t)
    )
    ch2 = 0.5 * np.sin(2.0 * np.pi * 1000.0 * t)

    expected_thd_percent = 100.0 * math.sqrt(a2**2 + a3**2) / a1
    result = compute_signal_metrics(t, ch1, ch2, t_start=0.005, t_end=0.045)

    assert abs(result.freq_fundamental - 1000.0) < 2.0
    assert abs(result.thd_percent - expected_thd_percent) < 0.5
    assert result.gain_db is not None
    expected_gain = 20 * math.log10(math.hypot(a1, a2, a3) / 0.5)
    assert result.gain_db == pytest.approx(expected_gain, abs=0.2)
    for harmonic, expected in zip(result.harmonics[:3], (a1, a2, a3), strict=True):
        assert harmonic.amplitude_v == pytest.approx(expected, rel=0.05)


def test_seed_waveforms_distinguish_output_distortion() -> None:
    seed = Path(__file__).resolve().parents[1] / "seed_data"
    mapping = ColumnMapping(time_col="time_s", ch1_col="ch1_v", ch2_col="ch2_v")
    results = {}
    for name in ("normal", "saturation_clip", "cutoff_clip", "crossover"):
        samples = load_mapped_signals(seed / f"{name}.csv", mapping)
        evidence = compute_signal_metrics(*samples).distortion
        assert evidence is not None and evidence.ch2 is not None
        results[name] = evidence

    normal = results["normal"]
    upper = results["saturation_clip"].ch2
    lower = results["cutoff_clip"].ch2
    crossover = results["crossover"].ch2
    assert all(result.ch1 == normal.ch1 for result in results.values())
    assert upper.upper_flatness_percent > normal.ch2.upper_flatness_percent
    assert upper.upper_flatness_percent > upper.lower_flatness_percent
    assert lower.lower_flatness_percent > normal.ch2.lower_flatness_percent
    assert lower.lower_flatness_percent > lower.upper_flatness_percent
    assert upper.half_wave_asymmetry_percent < 0 < lower.half_wave_asymmetry_percent
    assert crossover.zero_crossing_flatness_percent > normal.ch2.zero_crossing_flatness_percent


def test_slight_jitter_and_non_bin_centered_tone() -> None:
    index = np.arange(2048)
    time = (index + 0.025 * np.sin(index * 0.8)) / 64000
    angle = 2 * np.pi * 1037 * time
    signal = 2 * np.sin(angle) + 0.2 * np.sin(2 * angle)
    result = compute_signal_metrics(time, signal)
    assert result.freq_fundamental == pytest.approx(1037, rel=0.01)
    assert result.thd_percent == pytest.approx(10, abs=0.5)
    assert result.harmonics[1].amplitude_v == pytest.approx(0.2, rel=0.05)


def test_stronger_second_harmonic_does_not_replace_fundamental() -> None:
    time = np.arange(2048) / 64000
    angle = 2 * np.pi * 1037 * time
    signal = 0.25 * np.sin(angle) + np.sin(2 * angle) + 0.35 * np.sin(3 * angle)
    result = compute_signal_metrics(time, signal)
    assert result.freq_fundamental == pytest.approx(1037, rel=0.01)
    assert result.thd_percent == pytest.approx(100 * math.hypot(1, 0.35) / 0.25, abs=0.5)


def test_unrelated_strong_tones_are_ambiguous() -> None:
    time = np.arange(2048) / 64000
    signal = np.sin(2 * np.pi * 1000 * time) + np.sin(2 * np.pi * 1570 * time)
    result = compute_signal_metrics(time, signal)
    assert result.vpp > 0
    assert result.freq_fundamental is None and result.thd_percent is None
    assert result.spectrum_unavailable_reason == "ambiguous_fundamental"


@pytest.mark.parametrize("cycles", [4.5, 4.75, 7.5])
def test_short_window_keeps_frequency_without_thd(cycles: float) -> None:
    time = np.arange(1024) / 64000
    frequency = cycles * 64000 / len(time)
    result = compute_signal_metrics(time, np.sin(2 * np.pi * frequency * time))
    assert result.freq_fundamental == pytest.approx(frequency, rel=0.01)
    assert result.thd_percent is None
    assert result.spectrum_unavailable_reason == "too_few_cycles_for_thd"
    assert [harmonic.order for harmonic in result.harmonics] == [1]


@pytest.mark.parametrize("cycles", [8, 8.25, 8.5, 8.75])
def test_thd_below_error_limit_near_minimum_window(cycles: float) -> None:
    phase = 2 * np.pi * cycles * np.arange(1024) / 1024
    for offset in (0, 0.35, 1.4):
        result = compute_signal_metrics(np.arange(1024) / 64000, np.sin(phase + offset))
        assert result.thd_percent == pytest.approx(0, abs=0.5)


def test_sixth_harmonic_can_support_frequency_without_entering_thd() -> None:
    time = np.arange(2048) / 64000
    angle = 2 * np.pi * 1037 * time
    signal = np.sin(angle) + 0.10 * np.sin(2 * angle) + 0.25 * np.sin(6 * angle)
    result = compute_signal_metrics(time, signal)
    assert result.freq_fundamental == pytest.approx(1037, rel=0.01)
    assert result.thd_percent == pytest.approx(10, abs=0.5)
    assert [harmonic.order for harmonic in result.harmonics] == [1, 2, 3, 4, 5]


@pytest.mark.parametrize(("frequency", "last_order"), [(1000, 5), (12000, 2)])
def test_thd_coverage_matches_available_harmonics(frequency: int, last_order: int) -> None:
    time = np.arange(2048) / 64000
    angle = 2 * np.pi * frequency * time
    result = compute_signal_metrics(time, np.sin(angle) + 0.1 * np.sin(2 * angle))
    assert result.thd_percent == pytest.approx(10, abs=0.5)
    assert [harmonic.order for harmonic in result.harmonics] == list(range(1, last_order + 1))


def test_two_sample_selection_still_detects_a_recording_gap() -> None:
    time = np.arange(128) / 64000
    time[64:] += 0.01
    with pytest.raises(ValueError, match="gap"):
        compute_signal_metrics(time, np.sin(time), t_start=time[63], t_end=time[64])


@pytest.mark.parametrize("sample_rate", [32000, 64000, 96000])
def test_peak_dwell_is_stable_across_phase_and_distinguishes_clipping(sample_rate: int) -> None:
    time = np.arange(sample_rate // 25) / sample_rate
    clean, clipped = [], []
    for phase in (0.0, 0.09, 0.37):
        signal = np.sin(2 * np.pi * 1000 * time + phase)
        clean.append(compute_signal_metrics(time, signal).distortion.ch1.upper_flatness_percent)
        limited = np.minimum(signal, 0.95) + 0.001 * np.sin(2 * np.pi * 7300 * time)
        clipped.append(compute_signal_metrics(time, limited).distortion.ch1.upper_flatness_percent)
    assert max(clean) - min(clean) < 1.0
    assert min(clipped) > max(clean) + 2.0


@pytest.mark.parametrize("time", [[0, 1, 1, 2], [0, 2, 1, 3], [0, 1, 2, 4]])
def test_invalid_sampling_is_rejected(time: list[int]) -> None:
    with pytest.raises(ValueError, match="[Tt]imestamp"):
        compute_signal_metrics(np.array(time), np.ones(len(time)))


def test_short_and_dc_windows_retain_time_domain_values() -> None:
    short = compute_signal_metrics(np.arange(4), np.array([0, 1, 0, -1]))
    assert short.vpp == 2 and short.vrms == pytest.approx(math.sqrt(0.5), abs=1e-6)
    assert short.freq_fundamental is None and short.thd_percent is None
    assert short.spectrum_unavailable_reason == "too_few_samples"
    dc = compute_signal_metrics(np.arange(100), np.full(100, 3.0))
    assert dc.vpp == dc.vrms == 0
    assert dc.freq_fundamental is None and dc.spectrum_unavailable_reason == "near_dc"


def test_csv_units_and_timestamp_order(tmp_path: Path) -> None:
    csv = tmp_path / "units.csv"
    mapping = ColumnMapping(time_col="ms", ch1_col="mv", time_scale=0.001, ch1_scale=0.001)
    csv.write_text("ms,mv\n0,0\n1,1000\n2,-1000\n", encoding="utf-8")
    time, ch1, ch2 = load_mapped_signals(csv, mapping)
    assert time == pytest.approx([0, 0.001, 0.002])
    assert ch1 == pytest.approx([0, 1, -1])
    assert ch2 is None
    csv.write_text("ms,mv\n0,0\n2,1000\n1,-1000\n", encoding="utf-8")
    with pytest.raises(ValueError, match="timestamps"):
        load_mapped_signals(csv, mapping)


def test_metrics_api_serializes_partial_single_channel_measurement(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "data_dir", tmp_path)
    with TestClient(app) as client:
        upload = client.post(
            "/api/upload", files={"file": ("short.csv", "ms,mv\n0,0\n1,1000\n2,-1000\n")}
        )
        assert upload.status_code == 200
        response = client.post("/api/analysis/metrics", json={
            "file_id": upload.json()["file_id"],
            "mapping": {"time_col": "ms", "ch1_col": "mv", "time_scale": 0.001, "ch1_scale": 0.001},
        })
    assert response.status_code == 200
    data = response.json()
    assert data["vpp"] == 2
    assert data["freq_fundamental"] is None and data["thd_percent"] is None
    assert data["distortion"]["ch2"] is None
