import numpy as np

from app.schemas.analysis import HarmonicComponent, MetricsResult


def slice_time_window(
    time: np.ndarray,
    ch1: np.ndarray,
    ch2: np.ndarray | None = None,
    t_start: float | None = None,
    t_end: float | None = None,
) -> tuple[np.ndarray, np.ndarray, np.ndarray | None]:
    """Slice signal arrays to the requested [t_start, t_end] window."""
    mask = np.ones(len(time), dtype=bool)
    if t_start is not None:
        mask &= time >= t_start
    if t_end is not None:
        mask &= time <= t_end

    t_win = time[mask]
    c1_win = ch1[mask]
    c2_win = ch2[mask] if ch2 is not None else None
    if len(t_win) < 8:
        raise ValueError("Selected time window must contain at least 8 valid samples")
    return t_win, c1_win, c2_win


def _estimate_tone_amplitude(
    spectrum: np.ndarray,
    window_energy: float,
    n_samples: int,
    center_bin: int,
    half_width: int = 2,
) -> float:
    """Estimate tone peak amplitude from windowed FFT bins via Parseval energy."""
    lo = max(1, center_bin - half_width)
    hi = min(len(spectrum), center_bin + half_width + 1)
    power = float(np.sum(np.abs(spectrum[lo:hi]) ** 2))
    return float(np.sqrt((4.0 / (n_samples * window_energy)) * power))


def _parabolic_peak_bin(mags: np.ndarray, peak_idx: int) -> float:
    """Refine discrete FFT peak index using 3-point parabolic interpolation."""
    if peak_idx <= 1 or peak_idx >= len(mags) - 1:
        return float(peak_idx)
    alpha = float(mags[peak_idx - 1])
    beta = float(mags[peak_idx])
    gamma = float(mags[peak_idx + 1])
    denom = alpha - 2.0 * beta + gamma
    if abs(denom) < 1e-18:
        return float(peak_idx)
    delta = 0.5 * (alpha - gamma) / denom
    return float(peak_idx + np.clip(delta, -0.5, 0.5))


def compute_signal_metrics(
    time: np.ndarray,
    ch1: np.ndarray,
    ch2: np.ndarray | None = None,
    t_start: float | None = None,
    t_end: float | None = None,
    max_harmonics: int = 5,
) -> MetricsResult:
    """Compute fundamental frequency, Vpp, Vrms, harmonics, THD, and optional gain."""
    t_win, c1_win, c2_win = slice_time_window(time, ch1, ch2, t_start, t_end)

    diffs = np.diff(t_win)
    positive_diffs = diffs[diffs > 0]
    if len(positive_diffs) == 0:
        raise ValueError("Time column must be strictly increasing within the selected window")
    dt = float(np.median(positive_diffs))
    fs = 1.0 / dt

    vpp = float(np.max(c1_win) - np.min(c1_win))
    c1_ac = c1_win - np.mean(c1_win)
    vrms = float(np.sqrt(np.mean(c1_ac**2)))

    n_samples = len(c1_ac)
    window = np.hanning(n_samples)
    window_energy = float(np.sum(window**2))
    if window_energy <= 0:
        raise ValueError("Window energy must be positive")

    spectrum = np.fft.rfft(c1_ac * window)
    mags = np.abs(spectrum)
    df = fs / n_samples

    if len(mags) <= 2 or float(np.max(mags[1:])) < 1e-15:
        freq_fundamental = 0.0
        harmonics: list[HarmonicComponent] = []
        thd_percent = 0.0
    else:
        k1 = int(np.argmax(mags[1:]) + 1)
        refined_k1 = _parabolic_peak_bin(mags, k1)
        freq_fundamental = float(refined_k1 * df)
        v1 = _estimate_tone_amplitude(spectrum, window_energy, n_samples, k1)

        harmonics = [
            HarmonicComponent(
                order=1,
                frequency_hz=round(freq_fundamental, 4),
                amplitude_v=round(v1, 6),
            )
        ]

        harmonic_sq_sum = 0.0
        nyquist = fs / 2.0
        for order in range(2, max_harmonics + 1):
            target_freq = order * freq_fundamental
            if target_freq >= nyquist:
                break
            expected_bin = int(round(target_freq / df))
            search_radius = max(2, int(round(0.03 * expected_bin)))
            lo = max(k1 + 3, expected_bin - search_radius)
            hi = min(len(mags), expected_bin + search_radius + 1)
            if lo >= hi:
                continue
            local_peak = lo + int(np.argmax(mags[lo:hi]))
            amp_h = _estimate_tone_amplitude(spectrum, window_energy, n_samples, local_peak)
            harmonic_sq_sum += amp_h**2
            harmonics.append(
                HarmonicComponent(
                    order=order,
                    frequency_hz=round(float(local_peak * df), 4),
                    amplitude_v=round(amp_h, 6),
                )
            )

        thd_percent = float(100.0 * np.sqrt(harmonic_sq_sum) / v1) if v1 > 1e-15 else 0.0

    gain_db: float | None = None
    if c2_win is not None:
        c2_ac = c2_win - np.mean(c2_win)
        vrms_ch2 = float(np.sqrt(np.mean(c2_ac**2)))
        if vrms_ch2 > 1e-15 and vrms > 1e-15:
            gain_db = round(float(20.0 * np.log10(vrms / vrms_ch2)), 4)

    return MetricsResult(
        freq_fundamental=round(freq_fundamental, 4),
        vpp=round(vpp, 6),
        vrms=round(vrms, 6),
        thd_percent=round(thd_percent, 4),
        harmonics=harmonics,
        gain_db=gain_db,
        sample_count=n_samples,
    )
