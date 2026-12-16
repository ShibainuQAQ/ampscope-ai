from fastapi.testclient import TestClient

from app.core.config import settings
from app.main import app


def test_upload_rejects_csv_over_configured_limit(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "data_dir", tmp_path)
    monkeypatch.setattr(settings, "max_upload_mb", 1)
    oversized = b"time,ch1\n" + (b"0,0\n" * ((1024 * 1024 // 4) + 1))

    with TestClient(app) as client:
        response = client.post(
            "/api/upload",
            files={"file": ("oversized.csv", oversized, "text/csv")},
        )

    assert response.status_code == 413
    assert "1 MB" in response.json()["detail"]
    assert not (tmp_path / "uploads").exists()
