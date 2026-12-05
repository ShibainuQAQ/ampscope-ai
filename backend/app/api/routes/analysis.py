import numpy as np
from fastapi import APIRouter, HTTPException

from app.core.config import settings
from app.schemas.analysis import AnalysisRequest, MetricsResult, WaveformResponse
from app.services.csv_parser import load_mapped_signals, resolve_uploaded_csv
from app.services.signal_metrics import compute_signal_metrics

router = APIRouter(prefix="/analysis", tags=["analysis"])


@router.post("/waveform", response_model=WaveformResponse)
def get_waveform(request: AnalysisRequest) -> WaveformResponse:
    """Return mapped and downsampled waveform series for oscilloscope rendering."""
    try:
        csv_path = resolve_uploaded_csv(settings.uploads_dir, request.file_id)
        time, ch1, ch2 = load_mapped_signals(csv_path, request.mapping)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if request.selection is not None:
        mask = np.ones(len(time), dtype=bool)
        if request.selection.t_start is not None:
            mask &= time >= request.selection.t_start
        if request.selection.t_end is not None:
            mask &= time <= request.selection.t_end
        time = time[mask]
        ch1 = ch1[mask]
        if ch2 is not None:
            ch2 = ch2[mask]

    total_points = int(len(time))
    if total_points == 0:
        raise HTTPException(status_code=400, detail="No waveform points in requested range")

    if total_points > request.max_points:
        indices = np.linspace(0, total_points - 1, request.max_points, dtype=int)
        time = time[indices]
        ch1 = ch1[indices]
        if ch2 is not None:
            ch2 = ch2[indices]

    return WaveformResponse(
        time=time.tolist(),
        ch1=ch1.tolist(),
        ch2=ch2.tolist() if ch2 is not None else None,
        total_points=total_points,
        returned_points=int(len(time)),
    )


@router.post("/metrics", response_model=MetricsResult)
def get_metrics(request: AnalysisRequest) -> MetricsResult:
    """Compute FFT, THD, Vpp, Vrms, and gain metrics on the selected time range."""
    try:
        csv_path = resolve_uploaded_csv(settings.uploads_dir, request.file_id)
        time, ch1, ch2 = load_mapped_signals(csv_path, request.mapping)
        t_start = request.selection.t_start if request.selection else None
        t_end = request.selection.t_end if request.selection else None
        return compute_signal_metrics(time, ch1, ch2, t_start=t_start, t_end=t_end)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
