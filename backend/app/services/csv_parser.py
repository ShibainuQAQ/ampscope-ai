from pathlib import Path
from typing import Any
from uuid import uuid4

import numpy as np
import pandas as pd

from app.schemas.analysis import ColumnMapping


def save_uploaded_csv(uploads_dir: Path, filename: str, content: bytes) -> tuple[str, Path]:
    """Persist uploaded CSV bytes with a generated file ID."""
    uploads_dir.mkdir(parents=True, exist_ok=True)
    file_id = uuid4().hex
    safe_name = Path(filename).name or "waveform.csv"
    target = uploads_dir / f"{file_id}__{safe_name}"
    target.write_bytes(content)
    return file_id, target


def resolve_uploaded_csv(uploads_dir: Path, file_id: str) -> Path:
    """Locate a previously uploaded CSV file by its file ID."""
    if not uploads_dir.exists():
        raise FileNotFoundError(f"Uploads directory not found for file_id={file_id}")
    matches = list(uploads_dir.glob(f"{file_id}__*"))
    if not matches:
        raise FileNotFoundError(f"Uploaded file not found: {file_id}")
    return matches[0]


def inspect_csv(
    csv_path: Path,
    preview_limit: int = 10,
) -> tuple[list[str], list[dict[str, Any]], int]:
    """Read CSV columns and top preview rows for column mapping UI."""
    df = pd.read_csv(csv_path)
    columns = [str(col) for col in df.columns]
    preview_df = df.head(preview_limit).where(pd.notna(df.head(preview_limit)), None)
    preview_rows = preview_df.to_dict(orient="records")
    return columns, preview_rows, int(len(df))


def load_mapped_signals(
    csv_path: Path,
    mapping: ColumnMapping,
) -> tuple[np.ndarray, np.ndarray, np.ndarray | None]:
    """Load and scale time, CH1, and optional CH2 numpy arrays from a CSV file."""
    df = pd.read_csv(csv_path)
    required = [mapping.time_col, mapping.ch1_col]
    if mapping.ch2_col:
        required.append(mapping.ch2_col)

    missing = [col for col in required if col not in df.columns]
    if missing:
        raise ValueError(f"Missing mapped columns in CSV: {', '.join(missing)}")

    subset = df[required].apply(pd.to_numeric, errors="coerce").dropna()
    if subset.empty:
        raise ValueError("No valid numeric samples remain after column mapping")

    time = subset[mapping.time_col].to_numpy(dtype=np.float64) * mapping.time_scale
    ch1 = subset[mapping.ch1_col].to_numpy(dtype=np.float64) * mapping.ch1_scale
    ch2 = (
        subset[mapping.ch2_col].to_numpy(dtype=np.float64) * mapping.ch2_scale
        if mapping.ch2_col
        else None
    )

    signals = (time, ch1) if ch2 is None else (time, ch1, ch2)
    if not all(np.isfinite(signal).all() for signal in signals):
        raise ValueError("Mapped CSV samples must contain finite values")
    if np.any(np.diff(time) <= 0):
        raise ValueError("CSV timestamps must increase strictly; found duplicates or reversed rows")

    return time, ch1, ch2
