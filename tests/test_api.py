"""5 tests de l'API (extracteur factice : aucun appel LLM, aucune clé LLM nécessaire)."""
import os

os.environ["API_KEY"] = "test-key"

from fastapi.testclient import TestClient  # noqa: E402

from cvscreen.api import app, get_extractor, get_summarizer  # noqa: E402
from cvscreen.schemas import CV  # noqa: E402

JOB = {"job_id": "j", "title": "Analyste", "required_skills": ["sql", "python", "excel", "power bi", "statistics"],
       "min_years_experience": 2}
HEADERS = {"X-API-Key": "test-key"}


def fake_extractor(text: str) -> CV:
    if "STRONG" in text:
        return CV(competences=["sql", "python", "excel", "power bi", "statistics"], annees_experience=5)
    return CV(competences=["sql", "excel"], annees_experience=2)  # score 46 -> limite


app.dependency_overrides[get_extractor] = lambda: fake_extractor
app.dependency_overrides[get_summarizer] = lambda: None
client = TestClient(app)
BODY = lambda tag: {"cv_text": f"{tag} " + "candidat sans identité " * 5, "job": JOB}  # noqa: E731


def test_1_missing_api_key_is_rejected():
    assert client.post("/screen", json=BODY("STRONG")).status_code == 401


def test_2_wrong_api_key_is_rejected():
    assert client.post("/screen", json=BODY("STRONG"), headers={"X-API-Key": "nope"}).status_code == 401


def test_3_invalid_payload_returns_422():
    r = client.post("/screen", json={"cv_text": "trop court", "job": JOB}, headers=HEADERS)
    assert r.status_code == 422


def test_4_strong_candidate_is_preselected_with_explanation():
    r = client.post("/screen", json=BODY("STRONG"), headers=HEADERS)
    assert r.status_code == 200
    data = r.json()
    assert data["decision"] == "preselectionne" and data["score"]["score"] == 100.0
    assert "Score" in data["explanation"]


def test_5_borderline_candidate_goes_to_human_review():
    r = client.post("/screen", json=BODY("MEDIUM"), headers=HEADERS)
    data = r.json()
    assert r.status_code == 200 and data["decision"] == "revue_humaine" and data["needs_human_review"] is True
