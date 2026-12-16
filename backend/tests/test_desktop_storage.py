import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.config import load_settings, settings
from app.main import app
from app.services.history_store import list_history_records


def test_checkout_desktop_keeps_history_when_launched_elsewhere(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = tmp_path / "checkout"
    executable = root / "backend" / "dist" / "ampscope-ai.exe"
    executable.parent.mkdir(parents=True)
    (root / "backend" / "launcher.py").touch()
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(executable))
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("DATA_DIR", raising=False)
    assert load_settings().history_db_path == root / "data" / "history.db"

    (root / ".env").write_text("DATA_DIR=records\n", encoding="utf-8")
    assert load_settings().history_db_path == root / "records" / "history.db"


def test_standalone_desktop_keeps_existing_portable_history(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    executable = tmp_path / "portable" / "ampscope-ai.exe"
    legacy = executable.parent / "data"
    legacy.mkdir(parents=True)
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(executable))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "profile"))
    monkeypatch.delenv("DATA_DIR", raising=False)
    monkeypatch.chdir(tmp_path)
    (legacy / "history.db").touch()
    assert load_settings().history_db_path == legacy / "history.db"


def test_invalid_data_path_is_reported_for_upload_and_history(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    data_path = tmp_path / "not-a-directory"
    data_path.touch()
    monkeypatch.setattr(settings, "data_dir", data_path)
    with TestClient(app) as client:
        upload = client.post("/api/upload", files={"file": ("scope.csv", "time,ch1\n0,0\n1,1\n")})
        history = client.get("/api/history")
    for response in (upload, history):
        assert response.status_code == 503
        assert str(data_path) in response.json()["detail"]


def test_history_reader_releases_database_file(tmp_path: Path) -> None:
    history = tmp_path / "history.db"
    assert list_history_records(history) == []
    history.rename(tmp_path / "moved-history.db")


def test_mac_bundle_uses_application_support(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    executable = tmp_path / "AmpScope AI.app/Contents/MacOS/AmpScope AI"
    monkeypatch.setattr(sys, "platform", "darwin")
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(executable))
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    monkeypatch.delenv("DATA_DIR", raising=False)
    monkeypatch.chdir(tmp_path)
    home = tmp_path / "Library/Application Support/AmpScope AI"
    assert load_settings().history_db_path == home / "data/history.db"
    monkeypatch.setenv("DATA_DIR", str(tmp_path / "custom"))
    assert load_settings().history_db_path == tmp_path / "custom/history.db"
