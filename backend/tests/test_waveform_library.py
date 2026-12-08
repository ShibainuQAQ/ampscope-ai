from fastapi.testclient import TestClient

from app.core.config import settings
from app.main import app


def test_waveform_library_persists_reopens_and_deletes_upload(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "data_dir", tmp_path)
    content = b"time_s,ch1_v,ch2_v\n0,0,0\n0.001,1,0.5\n0.002,0,0\n"

    with TestClient(app) as client:
        uploaded = client.post(
            "/api/upload",
            files={"file": ("现场测试.csv", content, "text/csv")},
        )
        assert uploaded.status_code == 200
        file_id = uploaded.json()["file_id"]

        listed = client.get("/api/uploads")
        assert listed.status_code == 200
        items = listed.json()
        assert len(items) == 1
        assert items[0]["file_id"] == file_id
        assert items[0]["filename"] == "现场测试.csv"
        assert items[0]["size_bytes"] == len(content)
        assert items[0]["uploaded_at"].endswith("+00:00")

        reopened = client.get(f"/api/upload/{file_id}")
        assert reopened.status_code == 200
        assert reopened.json()["filename"] == "现场测试.csv"
        assert reopened.json()["columns"] == ["time_s", "ch1_v", "ch2_v"]
        assert reopened.json()["total_rows"] == 3

        deleted = client.delete(f"/api/upload/{file_id}")
        assert deleted.status_code == 204
        assert client.get("/api/uploads").json() == []
        assert client.get(f"/api/upload/{file_id}").status_code == 404


def test_waveform_library_rejects_invalid_file_id(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "data_dir", tmp_path)

    with TestClient(app) as client:
        response = client.get("/api/upload/..%2Fhistory")

    assert response.status_code == 404
    assert not (tmp_path / "uploads").exists()
