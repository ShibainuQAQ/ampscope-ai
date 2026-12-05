import httpx
import pytest
from fastapi.testclient import TestClient
from openai import APIStatusError, APITimeoutError

from app.core.config import settings
from app.main import app
from app.services import kimi_credentials, llm_client


def test_desktop_key_precedes_environment_and_clear_restores_it(monkeypatch):
    class Vault:
        key = None

        def get_password(self, _service, _account):
            return self.key

        def set_password(self, _service, _account, value):
            self.key = value

        def delete_password(self, _service, _account):
            self.key = None

    vault = Vault()
    monkeypatch.setattr(kimi_credentials, "_vault", lambda: vault)
    monkeypatch.setattr(kimi_credentials, "desktop_enabled", True)
    monkeypatch.setattr(kimi_credentials, "_verified", None)
    monkeypatch.setattr(settings, "moonshot_api_key", "dummy-environment-key")
    monkeypatch.setattr(settings, "kimi_base_url", "https://example.invalid/v1")

    assert kimi_credentials.status() == {"source": "environment", "verified": False}
    kimi_credentials.save("dummy-desktop-key")
    key, source, url = kimi_credentials.credential()
    assert (key, source, url) == ("dummy-desktop-key", "windows", kimi_credentials.OFFICIAL_URL)
    kimi_credentials.mark_verified(key, url)
    with TestClient(app) as client:
        response = client.get("/api/ai/status")
    assert response.json() == {"source": "windows", "verified": True}
    assert key not in response.text
    kimi_credentials.clear()
    assert kimi_credentials.status() == {"source": "environment", "verified": False}


@pytest.mark.parametrize("code, expected", [(401, "鉴权"), (402, "额度"), (429, "受限")])
def test_diagnosis_errors_never_return_upstream_secrets(monkeypatch, code, expected):
    from app.api.routes import diagnosis

    secret = "sentinel-dummy-key"
    response = httpx.Response(code, request=httpx.Request("POST", "https://example.invalid"))

    def reject(_request):
        raise APIStatusError(f"Provider echoed {secret}", response=response, body={})

    monkeypatch.setattr(diagnosis, "diagnose_amplifier", reject)
    with TestClient(app) as client:
        result = client.post("/api/diagnosis", json={"metrics": {
            "freq_fundamental": 1000, "vpp": 2, "vrms": 0.7,
            "thd_percent": 1, "harmonics": [], "sample_count": 2048,
        }})
    assert result.status_code == 502
    assert expected in result.json()["detail"]
    assert secret not in result.text


def test_verify_requests_only_model_list_and_marks_success(monkeypatch):
    key = "dummy-connection-check"
    url = kimi_credentials.OFFICIAL_URL
    monkeypatch.setattr(kimi_credentials, "credential", lambda: (key, "windows", url))
    monkeypatch.setattr(kimi_credentials, "_verified", None)
    requested = []

    class Client:
        def __init__(self, **options):
            assert options == dict(api_key=key, base_url=url, timeout=10, max_retries=0)
            self.models = self

        def __enter__(self):
            return self

        def __exit__(self, *_):
            pass

        def list(self):
            requested.append("models.list")

    monkeypatch.setattr(llm_client, "OpenAI", Client)
    assert kimi_credentials.status()["verified"] is False
    llm_client.test_kimi_connection()
    assert requested == ["models.list"]
    assert kimi_credentials.status()["verified"] is True
    request = httpx.Request("GET", url + "/models")
    assert "超时" in llm_client.public_kimi_error(APITimeoutError(request=request))
