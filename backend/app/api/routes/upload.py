from fastapi import APIRouter, File, HTTPException, UploadFile

from app.core.config import settings
from app.schemas.analysis import UploadPreviewResponse
from app.services.csv_parser import inspect_csv, save_uploaded_csv

router = APIRouter(tags=["upload"])


@router.post("/upload", response_model=UploadPreviewResponse)
async def upload_csv(file: UploadFile = File(...)) -> UploadPreviewResponse:
    """Upload a waveform CSV file and return column headers plus preview rows."""
    filename = file.filename or "waveform.csv"
    if not filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only .csv files are supported")

    max_upload_bytes = settings.max_upload_mb * 1024 * 1024
    content = await file.read(max_upload_bytes + 1)
    if len(content) > max_upload_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"CSV file exceeds the {settings.max_upload_mb} MB upload limit",
        )
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded CSV file is empty")

    file_id, target_path = save_uploaded_csv(settings.uploads_dir, filename, content)
    try:
        columns, preview_rows, total_rows = inspect_csv(target_path)
    except Exception as exc:
        target_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=f"Failed to parse CSV: {exc}") from exc

    return UploadPreviewResponse(
        file_id=file_id,
        filename=filename,
        columns=columns,
        preview_rows=preview_rows,
        total_rows=total_rows,
    )
