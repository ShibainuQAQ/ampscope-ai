from dataclasses import asdict

from fastapi import APIRouter, HTTPException

from app.core.config import settings
from app.schemas.analysis import DiagnosisRequest, DiagnosisResponse
from app.services import ai_credentials, demo
from app.services.ai_providers import PROFILES
from app.services.history_store import save_history_record
from app.services.llm_client import diagnose_amplifier, public_ai_error

router = APIRouter(tags=["diagnosis"])


@router.get("/ai/status")
def get_ai_status(profile: str | None = None) -> dict[str, str | bool]:
    try:
        return ai_credentials.status(profile)
    except ai_credentials.ConfigurationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from None
    except Exception:
        raise HTTPException(status_code=503, detail="无法读取 系统凭据。") from None


@router.get("/ai/catalog")
def get_ai_catalog() -> list[dict]:
    return [asdict(profile) for profile in PROFILES.values()]


@router.post("/diagnosis", response_model=DiagnosisResponse)
def run_diagnosis(request: DiagnosisRequest) -> DiagnosisResponse:
    """Run fact-anchored AI amplifier diagnosis and persist result to history."""
    with demo.diagnosis_slot():
        try:
            summary, model, is_mock = diagnose_amplifier(request)
        except Exception as exc:
            raise HTTPException(status_code=502, detail=public_ai_error(exc)) from None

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
