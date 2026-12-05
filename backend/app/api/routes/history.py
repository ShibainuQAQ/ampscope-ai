from fastapi import APIRouter, HTTPException

from app.core.config import settings
from app.schemas.analysis import HistoryRecord
from app.services.history_store import get_history_record, list_history_records

router = APIRouter(prefix="/history", tags=["history"])


@router.get("", response_model=list[HistoryRecord])
def list_history(limit: int = 50) -> list[HistoryRecord]:
    """List recent diagnosis sessions."""
    return list_history_records(settings.history_db_path, limit=limit)


@router.get("/{record_id}", response_model=HistoryRecord)
def get_history_detail(record_id: int) -> HistoryRecord:
    """Retrieve a specific diagnosis session by ID."""
    record = get_history_record(settings.history_db_path, record_id)
    if record is None:
        raise HTTPException(status_code=404, detail=f"History record {record_id} not found")
    return record
