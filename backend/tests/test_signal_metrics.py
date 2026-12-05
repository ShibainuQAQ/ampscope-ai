import math

import numpy as np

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
    assert result.gain_db > 11.5
