from fastapi import APIRouter, File, HTTPException, Response, UploadFile

from app.core.config import settings
from app.schemas.analysis import UploadedFileInfo, UploadPreviewResponse
from app.services import demo
from app.services.csv_parser import (
    inspect_csv,
    list_uploaded_csv,
    resolve_uploaded_csv,
    save_uploaded_csv,
)

router = APIRouter(tags=["upload"])


@router.get("/uploads", response_model=list[UploadedFileInfo])
def list_waveform_library() -> list[UploadedFileInfo]:
    """List CSV files shared by every visitor to this protected demo site."""
    with demo.storage_lock:
        return list_uploaded_csv(settings.uploads_dir)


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

    with demo.storage_lock:
        demo.check_capacity(len(content))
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


@router.get("/upload/{file_id}", response_model=UploadPreviewResponse)
def get_uploaded_csv(file_id: str) -> UploadPreviewResponse:
    """Reopen a persisted CSV without uploading its bytes again."""
    try:
        target_path = resolve_uploaded_csv(settings.uploads_dir, file_id)
        columns, preview_rows, total_rows = inspect_csv(target_path)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Uploaded file not found") from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Failed to parse CSV: {exc}") from exc

    filename = target_path.name.split("__", 1)[1]
    return UploadPreviewResponse(
        file_id=file_id,
        filename=filename,
        columns=columns,
        preview_rows=preview_rows,
        total_rows=total_rows,
    )


@router.delete("/upload/{file_id}", status_code=204)
def delete_uploaded_csv(file_id: str) -> Response:
    """Remove a CSV from the shared waveform library."""
    if settings.cloud_demo:
        raise HTTPException(403, "共享波形由管理员统一清理。")
    try:
        resolve_uploaded_csv(settings.uploads_dir, file_id).unlink()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Uploaded file not found") from exc
    return Response(status_code=204)
