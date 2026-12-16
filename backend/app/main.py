import logging
import sqlite3
from threading import Event, Thread
from contextlib import asynccontextmanager

from app.services import demo
from pathlib import Path

from fastapi import APIRouter, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api.routes import analysis, diagnosis, health, history, report, upload
from app.core.config import settings

logger = logging.getLogger(__name__)


async def storage_error(_request: Request, exc: Exception) -> JSONResponse:
    logger.error("Local data access failed", exc_info=exc)
    detail = f"无法访问本地数据目录：{settings.data_dir}。请检查目录权限和磁盘空间。"
    return JSONResponse(
        status_code=503,
        content={"detail": detail},
    )


def _mount_frontend(app: FastAPI, static_dir: Path) -> None:
    """Serve the built frontend with an SPA fallback for client-side routes.

    Static hosting (including the PyInstaller EXE) needs to answer deep links
    such as ``/history/3`` or ``/report/3`` with ``index.html`` so that the Vue
    router, not the file server, resolves the route.
    """

    assets_dir = static_dir / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    index_file = static_dir / "index.html"

    @app.get("/", include_in_schema=False)
    def serve_index() -> FileResponse:
        return FileResponse(index_file)

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_spa(full_path: str) -> FileResponse:
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="Not Found")
        candidate = (static_dir / full_path).resolve()
        if full_path and candidate.is_relative_to(static_dir.resolve()) and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(index_file)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    if not settings.cloud_demo or not settings.demo_retention_hours:
        yield
        return
    stop = Event()
    worker = Thread(target=demo.cleanup_periodically, args=(stop,), daemon=True)
    worker.start()
    try:
        yield
    finally:
        stop.set()
        worker.join(timeout=5)


def create_app() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    app = FastAPI(
        lifespan=lifespan,
        title="AmpScope AI",
        description="放大电路波形交互式诊断工作台后端服务",
        version="0.1.0",
    )
    app.add_exception_handler(OSError, storage_error)
    app.add_exception_handler(sqlite3.Error, storage_error)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    api_router = APIRouter(prefix="/api")
    @api_router.get("/runtime")
    def runtime():
        return {"cloud": settings.cloud_demo, "hours": settings.demo_retention_hours}

    api_router.include_router(health.router)
    api_router.include_router(upload.router)
    api_router.include_router(analysis.router)
    api_router.include_router(diagnosis.router)
    api_router.include_router(history.router)
    api_router.include_router(report.router)
    app.include_router(api_router)

    if settings.seed_data_dir.is_dir():
        app.mount("/samples", StaticFiles(directory=settings.seed_data_dir), name="samples")

    static_dir = settings.static_dir
    if (static_dir / "index.html").is_file():
        _mount_frontend(app, static_dir)

    return app


app = create_app()
