"""API FastAPI : POST /screen (CV + offre) protégée par clé API (en-tête X-API-Key)."""
from __future__ import annotations

import os
import secrets
from functools import lru_cache
from typing import Literal, Optional

from fastapi import Depends, FastAPI, HTTPException, Security
from fastapi.security import APIKeyHeader
from pydantic import BaseModel, Field

from .graph import build_graph, screen
from .schemas import CV, JobOffer, ScoreResult

app = FastAPI(title="CV Screening API", version="1.0.0",
              description="Pré-sélection explicable de CV. Les CV ne sont ni stockés ni journalisés.")

_api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def require_api_key(key: Optional[str] = Security(_api_key_header)) -> None:
    expected = os.getenv("API_KEY", "")
    if not expected:
        raise HTTPException(status_code=500, detail="API_KEY non configurée côté serveur")
    if not key or not secrets.compare_digest(key, expected):
        raise HTTPException(status_code=401, detail="Clé API absente ou invalide")


@lru_cache(maxsize=1)
def get_extractor():
    from .extraction import make_extractor
    from .llm import get_llm
    return make_extractor(get_llm(os.getenv("API_MODEL", "large")), os.getenv("API_PROMPT", "v2"))


@lru_cache(maxsize=1)
def get_summarizer():
    if os.getenv("API_LLM_SUMMARY", "0") != "1":
        return None
    from .explain import make_llm_summarizer
    from .llm import get_llm
    return make_llm_summarizer(get_llm(os.getenv("API_MODEL", "large")))


class ScreenRequest(BaseModel):
    cv_text: str = Field(min_length=50, max_length=20000, description="Texte du CV (anonymisé de préférence)")
    job: JobOffer


class ScreenResponse(BaseModel):
    decision: Literal["preselectionne", "refuse", "revue_humaine"]
    needs_human_review: bool
    score: Optional[ScoreResult] = None
    explanation: str
    summary: Optional[str] = None
    suggestions: dict[str, str] = {}
    extracted: Optional[CV] = None


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/screen", response_model=ScreenResponse, dependencies=[Depends(require_api_key)])
def screen_endpoint(req: ScreenRequest, extractor=Depends(get_extractor), summarizer=Depends(get_summarizer)):
    graph = build_graph(extractor, summarizer)
    state = screen(graph, req.cv_text, req.job)
    return ScreenResponse(
        decision=state["decision"], needs_human_review=state.get("needs_human_review", False),
        score=state.get("score"), explanation=state["explanation"], summary=state.get("summary"),
        suggestions=state.get("suggestions", {}), extracted=state.get("cv"))
