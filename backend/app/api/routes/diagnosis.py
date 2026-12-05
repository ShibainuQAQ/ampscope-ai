from fastapi import APIRouter, HTTPException

from app.core.config import settings
from app.schemas.analysis import DiagnosisRequest, DiagnosisResponse
from app.services.history_store import save_history_record
from app.services.llm_client import diagnose_amplifier

router = APIRouter(tags=["diagnosis"])


@router.post("/diagnosis", response_model=DiagnosisResponse)
def run_diagnosis(request: DiagnosisRequest) -> DiagnosisResponse:
    """Run fact-anchored AI amplifier diagnosis and persist result to history."""
    try:
        summary, model, is_mock = diagnose_amplifier(request)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"LLM diagnosis failed: {exc}") from exc

    history_id = save_history_record(
        db_path=settings.history_db_path,
        filename=request.filename,
        mapping=request.mapping.model_dump() if request.mapping else None,
        metrics=request.metrics.model_dump(),
        diagnosis=summary,
        model=model,
    )

    return DiagnosisResponse(
        summary=summary,
        model=model,
        is_mock=is_mock,
        history_id=history_id,
    )
