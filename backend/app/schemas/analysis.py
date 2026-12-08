from typing import Any

from pydantic import BaseModel, Field


class ColumnMapping(BaseModel):
    """Mapping between CSV columns and oscilloscope channels with optional unit scales."""

    time_col: str
    ch1_col: str
    ch2_col: str | None = None
    time_scale: float = Field(
        default=1.0,
        gt=0,
        description="Multiplier to convert time to seconds",
    )
    ch1_scale: float = Field(default=1.0, gt=0, description="Multiplier to convert CH1 to Volts")
    ch2_scale: float = Field(default=1.0, gt=0, description="Multiplier to convert CH2 to Volts")


class SelectionRange(BaseModel):
    """Time window selection in seconds."""

    t_start: float | None = None
    t_end: float | None = None


class HarmonicComponent(BaseModel):
    """Single harmonic component extracted from FFT spectrum."""

    order: int
    frequency_hz: float
    amplitude_v: float


class DistortionEvidence(BaseModel):
    positive_peak_v: float
    negative_peak_v: float
    half_wave_asymmetry_percent: float | None
    upper_flatness_percent: float | None
    lower_flatness_percent: float | None
    zero_crossing_flatness_percent: float | None


class ChannelDistortion(BaseModel):
    ch1: DistortionEvidence
    ch2: DistortionEvidence | None = None


class MetricsResult(BaseModel):
    """Measured physical waveform metrics for the selected window."""

    freq_fundamental: float | None
    vpp: float
    vrms: float
    thd_percent: float | None
    harmonics: list[HarmonicComponent]
    gain_db: float | None = None
    sample_count: int
    distortion: ChannelDistortion | None = None
    spectrum_unavailable_reason: str | None = None


class UploadPreviewResponse(BaseModel):
    """Response returned after uploading a CSV file."""

    file_id: str
    filename: str
    columns: list[str]
    preview_rows: list[dict[str, Any]]
    total_rows: int


class UploadedFileInfo(BaseModel):
    """Metadata for one CSV persisted in the shared waveform library."""

    file_id: str
    filename: str
    size_bytes: int
    uploaded_at: str


class AnalysisRequest(BaseModel):
    """Request payload for waveform extraction or metrics calculation."""

    file_id: str
    mapping: ColumnMapping
    selection: SelectionRange | None = None
    max_points: int = Field(default=2000, ge=100, le=20000)


class WaveformResponse(BaseModel):
    """Downsampled waveform series for frontend ECharts rendering."""

    time: list[float]
    ch1: list[float]
    ch2: list[float] | None = None
    total_points: int
    returned_points: int


class DiagnosisRequest(BaseModel):
    """Request payload for fact-anchored AI amplifier fault diagnosis."""

    file_id: str | None = None
    filename: str = "unnamed.csv"
    mapping: ColumnMapping | None = None
    selection: SelectionRange | None = None
    metrics: MetricsResult
    circuit_context: str = Field(
        default="",
        description="Optional user notes such as amplifier topology, supply voltage, or symptoms",
    )


class DiagnosisResponse(BaseModel):
    """AI diagnosis result with optional history record ID."""

    summary: str
    model: str
    is_mock: bool
    history_id: int | None = None


class HistoryRecord(BaseModel):
    """Stored diagnosis session record."""

    id: int
    created_at: str
    filename: str
    mapping: dict[str, Any] | None
    metrics: dict[str, Any]
    diagnosis: str
    model: str


class ReportRequest(BaseModel):
    """Request payload for exporting a Markdown diagnosis report."""

    record_id: int = Field(ge=1, description="诊断历史记录 ID")
