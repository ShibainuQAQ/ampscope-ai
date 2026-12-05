import numpy as np

from app.schemas.analysis import (
    ChannelDistortion,
    DistortionEvidence,
    HarmonicComponent,
    MetricsResult,
)

MAX_STEP_DEVIATION = 0.10
MIN_FFT_SAMPLES = 16
MIN_CYCLES = 4
MIN_AC_VPP = 1e-6


def _distortion(signal: np.ndarray) -> DistortionEvidence:
    ac = signal - np.mean(signal)
    high, low = float(np.max(ac)), float(np.min(ac))
    span = high - low
    asymmetry = upper = lower = crossing = None
    if len(ac) >= MIN_FFT_SAMPLES and span >= MIN_AC_VPP:
        asymmetry = 100 * (high + low) / span
        upper = float(100 * np.mean(ac >= high - 0.01 * span))
        lower = float(100 * np.mean(ac <= low + 0.01 * span))
        steps = np.abs(np.diff(ac))
        midpoints = (ac[:-1] + ac[1:]) / 2
        slow = steps <= 0.1 * np.percentile(steps, 90)
        crossing = float(100 * np.mean((np.abs(midpoints) <= 0.02 * span) & slow))
    return DistortionEvidence(
        positive_peak_v=high,
        negative_peak_v=low,
        half_wave_asymmetry_percent=asymmetry,
        upper_flatness_percent=upper,
        lower_flatness_percent=lower,
        zero_crossing_flatness_percent=crossing,
    )


def _spectrum(
    signal: np.ndarray, dt: float, max_harmonics: int
) -> tuple[float | None, float | None, list[HarmonicComponent], str | None]:
    count = len(signal)
    if count < MIN_FFT_SAMPLES:
        return None, None, [], "too_few_samples"
    if float(np.ptp(signal)) < MIN_AC_VPP:
        return None, None, [], "near_dc"

    window = np.hanning(count)
    mags = np.abs(np.fft.rfft((signal - np.mean(signal)) * window))
    peak = int(np.argmax(mags[1:])) + 1
    if peak < MIN_CYCLES:
        return None, None, [], "too_few_cycles"
    if peak >= len(mags) - 1:
        return None, None, [], "fundamental_near_nyquist"

    left, center, right = np.log(np.maximum(mags[peak - 1 : peak + 2], 1e-300))
    curvature = left - 2 * center + right
    offset = 0.5 * (left - right) / curvature if curvature < 0 else 0.0
    peak_bin = peak + float(np.clip(offset, -0.5, 0.5))
    fundamental = peak_bin / (count * dt)
    energy_scale = 4 / (count * float(np.sum(window**2)))
    harmonics = []
    amplitudes = []
    for order in range(1, max_harmonics + 1):
        target = order * peak_bin
        center_bin = round(target)
        if target >= count / 2 or center_bin + 2 >= (count + 1) // 2:
            break
        bins = mags[max(1, center_bin - 2) : center_bin + 3]
        amplitude = float(np.sqrt(energy_scale * np.sum(bins**2)))
        amplitudes.append(amplitude)
        harmonics.append(HarmonicComponent(
            order=order, frequency_hz=order * fundamental, amplitude_v=amplitude
        ))

    if len(amplitudes) < 2 or amplitudes[0] <= 1e-15:
        return fundamental, None, harmonics, "harmonics_near_nyquist"
    thd = 100 * float(np.linalg.norm(amplitudes[1:])) / amplitudes[0]
    return fundamental, thd, harmonics, None


def compute_signal_metrics(
    time: np.ndarray,
    ch1: np.ndarray,
    ch2: np.ndarray | None = None,
    t_start: float | None = None,
    t_end: float | None = None,
    max_harmonics: int = 5,
) -> MetricsResult:
    """Measure the selected waveform and retain time-domain results without a spectrum."""
    channels = (ch1,) if ch2 is None else (ch1, ch2)
    if any(len(signal) != len(time) for signal in channels):
        raise ValueError("Time and channel sample counts must match")
    if not all(np.isfinite(signal).all() for signal in (time, *channels)):
        raise ValueError("Waveform samples must be finite")
    if np.any(np.diff(time) <= 0):
        raise ValueError("Timestamps must increase strictly; found duplicates or reversed rows")
    if max_harmonics < 2:
        raise ValueError("At least two harmonic orders are required")

    selected = np.ones(len(time), dtype=bool)
    if t_start is not None:
        selected &= time >= t_start
    if t_end is not None:
        selected &= time <= t_end
    time, ch1 = time[selected], ch1[selected]
    ch2 = ch2[selected] if ch2 is not None else None
    if not len(time):
        raise ValueError("No waveform points in requested range")

    frequency = thd = None
    harmonics = []
    reason = "too_few_samples"
    uniform_ch1, uniform_ch2 = ch1, ch2
    if len(time) >= 2:
        steps = np.diff(time)
        median_step = float(np.median(steps))
        deviation = float(np.max(np.abs(steps / median_step - 1)))
        if deviation > MAX_STEP_DEVIATION:
            raise ValueError("Selected timestamps contain a gap or excessive sampling irregularity")
        dt = float((time[-1] - time[0]) / (len(time) - 1))
        if deviation > 1e-6:
            grid = np.linspace(time[0], time[-1], len(time))
            uniform_ch1 = np.interp(grid, time, ch1)
            if ch2 is not None:
                uniform_ch2 = np.interp(grid, time, ch2)
        frequency, thd, harmonics, reason = _spectrum(uniform_ch1, dt, max_harmonics)

    vrms = float(np.std(ch1))
    gain = None
    if ch2 is not None:
        vrms_ch2 = float(np.std(ch2))
        if vrms > 1e-15 and vrms_ch2 > 1e-15:
            gain = round(float(20 * (np.log10(vrms) - np.log10(vrms_ch2))), 4)

    return MetricsResult(
        freq_fundamental=round(frequency, 4) if frequency is not None else None,
        vpp=round(float(np.ptp(ch1)), 6),
        vrms=round(vrms, 6),
        thd_percent=round(thd, 4) if thd is not None else None,
        harmonics=harmonics,
        gain_db=gain,
        sample_count=len(ch1),
        distortion=ChannelDistortion(
            ch1=_distortion(uniform_ch1),
            ch2=_distortion(uniform_ch2) if uniform_ch2 is not None else None,
        ),
        spectrum_unavailable_reason=reason,
    )
