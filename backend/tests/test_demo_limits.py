import os
import sqlite3
from contextlib import closing

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.core.config import settings
from app.main import app
from app.services import demo
from app.services.history_store import save_history_record, list_history_records


@pytest.fixture
def cloud(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "data_dir", tmp_path)
    monkeypatch.setattr(settings, "cloud_demo", True)
    monkeypatch.setattr(settings, "demo_retention_hours", 0)


def test_cloud_upload_and_delete_policy(cloud, monkeypatch):
    with TestClient(app) as client:
        assert client.get("/api/runtime").json() == {"cloud": True, "hours": 0}
        files = {"file": ("scope.csv", b"time,ch1\n0,0\n1,1\n")}
        first = client.post("/api/upload", files=files).json()["file_id"]
        assert client.delete(f"/api/upload/{first}").status_code == 403
        assert client.get(f"/api/upload/{first}").status_code == 200
        monkeypatch.setattr(settings, "demo_storage_mb", 1)
        next(settings.uploads_dir.iterdir()).write_bytes(b"x" * 1024**2)
        assert client.post("/api/upload", files=files).status_code == 413


def test_shared_quota(cloud, monkeypatch):
    monkeypatch.setattr(settings, "demo_ai_concurrency", 1)
    monkeypatch.setattr(settings, "demo_ai_per_minute", 1)
    monkeypatch.setattr(settings, "demo_ai_daily", 2)
    with demo.diagnosis_slot():
        with pytest.raises(HTTPException, match="繁忙"):
            with demo.diagnosis_slot():
                pass
    with pytest.raises(HTTPException, match="请求过多"):
        demo._reserve()
    monkeypatch.setattr(settings, "demo_ai_per_minute", 6)
    demo._reserve()
    with pytest.raises(HTTPException, match="今日"):
        demo._reserve()
    monkeypatch.setattr(settings, "demo_ai_daily", 0)
    with pytest.raises(HTTPException, match="暂停"):
        demo._reserve()


def test_expiry_is_opt_in_and_cloud_only(cloud, monkeypatch):
    settings.uploads_dir.mkdir(parents=True)
    old = settings.uploads_dir / ("a"*32 + "__old.csv")
    old.touch()
    os.utime(old, (0, 0))
    fresh = settings.uploads_dir / ("b"*32 + "__fresh.csv")
    fresh.touch()
    save_history_record(settings.history_db_path, "old.csv", None, {}, "test", "test")
    with closing(sqlite3.connect(settings.history_db_path)) as db, db:
        db.execute("UPDATE diagnosis_history SET created_at='2000-01-01'")
    demo.cleanup()
    assert old.exists()
    monkeypatch.setattr(settings, "demo_retention_hours", 24)
    monkeypatch.setattr(settings, "cloud_demo", False)
    demo.cleanup()
    assert old.exists()
    monkeypatch.setattr(settings, "cloud_demo", True)
    demo.cleanup()
    assert fresh.exists() and not old.exists()
    assert not list_history_records(settings.history_db_path)
