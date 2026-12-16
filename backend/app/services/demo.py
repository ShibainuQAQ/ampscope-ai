"""Shared demo policy for the single-worker Compose deployment."""
import logging
import sqlite3
from contextlib import closing, contextmanager
from datetime import UTC, datetime, timedelta
from threading import Lock

from fastapi import HTTPException

from app.core.config import settings
from app.services.csv_parser import list_uploaded_csv, resolve_uploaded_csv

storage_lock = Lock()
_ai_lock = Lock()
_busy = 0


def check_capacity(size: int) -> None:
    if settings.cloud_demo:
        used = sum(item.size_bytes for item in list_uploaded_csv(settings.uploads_dir))
        if used + size > settings.demo_storage_mb * 1024**2:
            raise HTTPException(413, "共享波形库容量已满，请联系管理员。")


def cleanup() -> None:
    if not settings.cloud_demo or not settings.demo_retention_hours:
        return
    cutoff = datetime.now(UTC) - timedelta(hours=settings.demo_retention_hours)
    with storage_lock:
        for item in list_uploaded_csv(settings.uploads_dir):
            if datetime.fromisoformat(item.uploaded_at) < cutoff:
                resolve_uploaded_csv(settings.uploads_dir, item.file_id).unlink(missing_ok=True)
    if settings.history_db_path.exists():
        with closing(sqlite3.connect(settings.history_db_path)) as db, db:
            if db.execute("SELECT 1 FROM sqlite_master WHERE name='diagnosis_history'").fetchone():
                db.execute("DELETE FROM diagnosis_history WHERE created_at < ?", (cutoff.isoformat(),))


def cleanup_periodically(stop):
    while not stop.is_set():
        try:
            cleanup()
        except (OSError, sqlite3.Error):
            logging.exception("Demo cleanup failed")
        stop.wait(300)


def _reserve():
    if not settings.demo_ai_daily:
        raise HTTPException(503, "演示诊断已暂停，仍可分析波形。")
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    now = datetime.now(UTC)
    with closing(sqlite3.connect(settings.data_dir / "demo_usage.db")) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS calls (ts REAL NOT NULL)")
        db.execute("DELETE FROM calls WHERE ts < ?", (now.timestamp() - 86400,))
        midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
        daily, recent = db.execute(
            "SELECT count(*) FILTER (WHERE ts >= ?), count(*) FILTER (WHERE ts >= ?) FROM calls",
            (midnight.timestamp(), now.timestamp() - 60),
        ).fetchone()
        if daily >= settings.demo_ai_daily:
            raise HTTPException(429, "今日共享诊断次数已用完，仍可分析波形。")
        if recent >= settings.demo_ai_per_minute:
            raise HTTPException(429, "共享诊断请求过多，请稍后重试。")
        db.execute("INSERT INTO calls VALUES (?)", (now.timestamp(),))


@contextmanager
def diagnosis_slot():
    global _busy
    if not settings.cloud_demo:
        yield
        return
    with _ai_lock:
        if _busy >= settings.demo_ai_concurrency:
            raise HTTPException(429, "诊断服务繁忙，请稍后重试。")
        _reserve()
        _busy += 1
    try:
        yield
    finally:
        with _ai_lock:
            _busy -= 1
