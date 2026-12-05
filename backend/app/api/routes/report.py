from fastapi import APIRouter, HTTPException
from fastapi.responses import Response

from app.core.config import settings
from app.schemas.analysis import HistoryRecord, ReportRequest
from app.services.history_store import get_history_record
from app.services.report_builder import build_report_markdown

router = APIRouter(tags=["report"])


def _build_report_response(record: HistoryRecord) -> Response:
    """Render one history record as a downloadable UTF-8 Markdown attachment."""
    markdown = build_report_markdown(record)
    filename = f"ampscope-report-{record.id}.md"
    return Response(
        content=markdown,
        media_type="text/markdown",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "X-Report-Record-Id": str(record.id),
        },
    )


def _load_record(record_id: int) -> HistoryRecord:
    record = get_history_record(settings.history_db_path, record_id)
    if record is None:
        raise HTTPException(status_code=404, detail=f"History record {record_id} not found")
    return record


@router.post("/report", response_class=Response)
def export_report(request: ReportRequest) -> Response:
    """Export a Markdown diagnosis report for a stored history record."""
    return _build_report_response(_load_record(request.record_id))


@router.get("/report/{record_id}", response_class=Response)
def download_report(record_id: int) -> Response:
    """Convenience GET variant used for direct browser downloads."""
    return _build_report_response(_load_record(record_id))
