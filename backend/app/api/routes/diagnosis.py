from fastapi import APIRouter, HTTPException

from app.core.config import settings
from app.schemas.analysis import DiagnosisRequest, DiagnosisResponse
from app.services import kimi_credentials
from app.services.history_store import save_history_record
from app.services.llm_client import diagnose_amplifier, public_kimi_error

router = APIRouter(tags=["diagnosis"])


@router.get("/ai/status")
def get_ai_status() -> dict[str, str | bool]:
    try:
        return kimi_credentials.status()
    except Exception:
        raise HTTPException(status_code=503, detail="无法读取 Windows 凭据。") from None


@router.post("/diagnosis", response_model=DiagnosisResponse)
def run_diagnosis(request: DiagnosisRequest) -> DiagnosisResponse:
    """Run fact-anchored AI amplifier diagnosis and persist result to history."""
    try:
        summary, model, is_mock = diagnose_amplifier(request)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=public_kimi_error(exc)) from None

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
