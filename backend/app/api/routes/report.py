from fastapi import APIRouter
from fastapi.responses import JSONResponse

router = APIRouter(tags=["report"])


@router.post("/report")
def export_report() -> JSONResponse:
    """Placeholder endpoint for diagnostic report export (Markdown / PDF)."""
    # TODO: Implement report generation using diagnosis history and waveform snapshots.
    return JSONResponse(
        status_code=501,
        content={"detail": "TODO: 诊断报告导出功能尚未实现"},
    )
