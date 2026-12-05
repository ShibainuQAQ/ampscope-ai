from pathlib import Path

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.routes import analysis, diagnosis, health, history, report, upload
from app.core.config import settings


def create_app() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    app = FastAPI(
        title="AmpScope AI",
        description="放大电路波形交互式诊断工作台后端服务",
        version="0.1.0",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    api_router = APIRouter(prefix="/api")
    api_router.include_router(health.router)
    api_router.include_router(upload.router)
    api_router.include_router(analysis.router)
    api_router.include_router(diagnosis.router)
    api_router.include_router(history.router)
    api_router.include_router(report.router)
    app.include_router(api_router)

    static_dir = Path(__file__).resolve().parent / "static"
    if (static_dir / "index.html").is_file():
        app.mount("/", StaticFiles(directory=static_dir, html=True), name="static")

    return app


app = create_app()
