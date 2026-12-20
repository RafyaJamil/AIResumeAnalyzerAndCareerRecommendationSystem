"""Foundation smoke tests verifying FastAPI app creation and NLP normalization."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app
from app.modules.nlp_processing.pipeline import ResumeTextPreprocessor


def test_health_live_and_openapi_routes(test_settings: Settings) -> None:
    app = create_app(test_settings)
    client = TestClient(app)

    live_resp = client.get("/api/v1/health/live")
    assert live_resp.status_code == 200
    assert live_resp.json() == {"status": "ok"}

    openapi_resp = client.get("/api/v1/openapi.json")
    assert openapi_resp.status_code == 200
    paths = openapi_resp.json()["paths"]
    assert "/api/v1/auth/register" in paths
    assert "/api/v1/resumes" in paths
    assert "/api/v1/careers/recommendations" in paths
    assert "/api/v1/skill-gaps/analyze" in paths
    assert "/api/v1/learning-plans" in paths
    assert "/api/v1/assistant/sessions" in paths


def test_text_preprocessor_normalizes_whitespace_and_counts_bullets() -> None:
    processor = ResumeTextPreprocessor()
    result = processor.process("  Summary   Line \r\n\r\n\r\n- Built API\n* Deployed Docker  ")
    assert result.cleaned_text == "Summary Line\n\n- Built API\n* Deployed Docker"
    assert result.bullet_count == 2
    assert result.word_count > 0
