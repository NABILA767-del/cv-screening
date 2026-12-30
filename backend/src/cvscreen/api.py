"""API FastAPI : POST /screen (CV + offre) protégée par clé API (en-tête X-API-Key)."""
from __future__ import annotations

import os

import secrets
from fastapi.middleware.cors import CORSMiddleware
from functools import lru_cache
from typing import Literal, Optional

from fastapi import Depends, FastAPI, HTTPException, Security
from fastapi.security import APIKeyHeader
from pydantic import BaseModel, Field

from .graph import build_graph, screen
from .schemas import CV, JobOffer, ScoreResult, JobCreate
from .database import init_db
from . import review as review_repository
from .anonymize import anonymize
from .repositories import jobs as job_repository
from contextlib import asynccontextmanager

from .repositories import candidates as candidate_repository
from .repositories import screenings as screening_repository


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    review_repository.init_review_db()
    yield


app = FastAPI(
    title="CV Screening API",
    version="1.1.0",
    description="Pré-sélection explicable de CV et gestion des offres.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)
_api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def require_api_key(key: Optional[str] = Security(_api_key_header)) -> None:
    expected = os.getenv("API_KEY", "")
    if not expected:
        raise HTTPException(
            status_code=500, detail="API_KEY non configurée côté serveur")
    if not key or not secrets.compare_digest(key, expected):
        raise HTTPException(
            status_code=401, detail="Clé API absente ou invalide")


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



@lru_cache(maxsize=1)
def get_training_provider():
    if os.getenv("API_MCP_AGENT", "0") != "1":
        return None
    from .agent import make_training_agent
    from .llm import get_llm
    # Construct the LLM only when missing skills require tool calls.
    def provider(skills):
        try:
            return make_training_agent(get_llm(os.getenv("API_MODEL", "large")))(skills)
        except Exception:
            from .mcp_client import get_training
            return get_training(skills), "mcp"
    return provider


class ScreenRequest(BaseModel):
    cv_text: str = Field(min_length=50, max_length=20000,
                         description="Texte du CV (anonymisé de préférence)")
    job: JobOffer


class ScreenByJobRequest(BaseModel):
    cv_text: str = Field(
        min_length=50,
        max_length=20000
    )

    job_id: int = Field(gt=0)

    candidate_id: Optional[int] = Field(
        default=None,
        gt=0
    )


class ScreenResponse(BaseModel):
    decision: Literal[
        "preselectionne",
        "refuse",
        "revue_humaine"
    ]

    needs_human_review: bool
    score: Optional[ScoreResult] = None
    explanation: str
    summary: Optional[str] = None
    analysis: Optional[dict] = None
    suggestions: dict[str, str] = Field(default_factory=dict)
    extracted: Optional[CV] = None

    # Persistence information
    candidate_id: Optional[int] = None
    candidate_reference: Optional[str] = None
    screening_id: Optional[int] = None


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/screen", response_model=ScreenResponse, dependencies=[Depends(require_api_key)])
def screen_endpoint(req: ScreenRequest, extractor=Depends(get_extractor), summarizer=Depends(get_summarizer)):
    graph = build_graph(extractor, summarizer, training_provider=get_training_provider() if summarizer is not None else None)
    state = screen(graph, anonymize(req.cv_text), req.job)
    return ScreenResponse(
        decision=state["decision"], needs_human_review=state.get(
            "needs_human_review", False),
        score=state.get("score"), explanation=state["explanation"], summary=state.get("summary"),
        suggestions=state.get("suggestions", {}), analysis=state.get("analysis"), extracted=state.get("cv"))

# ==========================================
# JOB MANAGEMENT ENDPOINTS
# ==========================================


@app.get(
    "/jobs",
    response_model=list[JobOffer],
    dependencies=[Depends(require_api_key)],
)
def list_jobs():
    return job_repository.get_jobs()


@app.get(
    "/jobs/{job_id}",
    response_model=JobOffer,
    dependencies=[Depends(require_api_key)],
)
def retrieve_job(job_id: int):

    job = job_repository.get_job(job_id)

    if job is None:
        raise HTTPException(
            status_code=404,
            detail="Offre introuvable",
        )

    return job


@app.post(
    "/jobs",
    response_model=JobOffer,
    status_code=201,
    dependencies=[Depends(require_api_key)],
)
def create_job_endpoint(job: JobCreate):

    return job_repository.create_job(job)


@app.put(
    "/jobs/{job_id}",
    response_model=JobOffer,
    dependencies=[Depends(require_api_key)],
)
def update_job_endpoint(job_id: int, job: JobCreate):

    updated_job = job_repository.update_job(
        job_id,
        job,
    )

    if updated_job is None:
        raise HTTPException(
            status_code=404,
            detail="Offre introuvable",
        )

    return updated_job


@app.delete(
    "/jobs/{job_id}",
    dependencies=[Depends(require_api_key)],
)
def delete_job_endpoint(job_id: int):

    deleted = job_repository.delete_job(job_id)

    if not deleted:
        raise HTTPException(
            status_code=404,
            detail="Offre introuvable",
        )

    return {
        "message": "Offre supprimée avec succès",
        "job_id": job_id,
    }


@app.post(
    "/screen/job",
    response_model=ScreenResponse,
    dependencies=[Depends(require_api_key)]
)
def screen_by_job_endpoint(
    req: ScreenByJobRequest,
    extractor=Depends(get_extractor),
    summarizer=Depends(get_summarizer)
):
    # 1. Retrieve job requirements
    job = job_repository.get_job(req.job_id)

    if job is None:
        raise HTTPException(
            status_code=404,
            detail="Offre introuvable"
        )

    # 2. Check existing candidate
    candidate = None

    if req.candidate_id is not None:
        candidate = candidate_repository.get_candidate(
            req.candidate_id
        )

        if candidate is None:
            raise HTTPException(
                status_code=404,
                detail="Candidat introuvable"
            )

    # 3. Execute LangGraph
    graph = build_graph(extractor, summarizer, training_provider=get_training_provider() if summarizer is not None else None)

    state = screen(
        graph,
        anonymize(req.cv_text),
        job
    )

    # 4. Build screening response
    response = ScreenResponse(
        decision=state["decision"],
        needs_human_review=state.get(
            "needs_human_review", False
        ),
        score=state.get("score"),
        explanation=state["explanation"],
        summary=state.get("summary"),
        suggestions=state.get("suggestions", {}),
        analysis=state.get("analysis"), extracted=state.get("cv")
    )

    # 5. Register candidate if necessary
    new_candidate = candidate is None

    if new_candidate:
        candidate = candidate_repository.create_candidate()

    # 6. Persist screening result
    try:
        saved_screening = screening_repository.create_screening(
            candidate_id=candidate["id"],
            job=job,
            result=response.model_dump(mode="json")
        )
        try:
            review_repository.persist_analysis(saved_screening["id"], response.summary, response.analysis)
        except Exception:
            screening_repository.delete_screening(saved_screening["id"])
            raise

    except Exception:
        # Avoid leaving an unused newly created candidate
        if new_candidate:
            candidate_repository.delete_candidate(
                candidate["id"]
            )
        raise

    # 7. Include persistence information
    response.candidate_id = candidate["id"]
    response.candidate_reference = candidate["reference"]
    response.screening_id = saved_screening["id"]

    return response


@app.get(
    "/candidates",
    dependencies=[Depends(require_api_key)]
)
def list_candidates():
    return candidate_repository.get_candidates()


@app.get(
    "/candidates/{candidate_id}",
    dependencies=[Depends(require_api_key)]
)
def retrieve_candidate(candidate_id: int):
    candidate = candidate_repository.get_candidate(
        candidate_id
    )

    if candidate is None:
        raise HTTPException(
            status_code=404,
            detail="Candidat introuvable"
        )

    return candidate


@app.get(
    "/candidates/{candidate_id}/screenings",
    dependencies=[Depends(require_api_key)]
)
def candidate_history(candidate_id: int):
    candidate = candidate_repository.get_candidate(
        candidate_id
    )

    if candidate is None:
        raise HTTPException(
            status_code=404,
            detail="Candidat introuvable"
        )

    return screening_repository.get_candidate_screenings(
        candidate_id
    )


@app.delete(
    "/candidates/{candidate_id}",
    dependencies=[Depends(require_api_key)]
)
def remove_candidate(candidate_id: int):
    deleted = candidate_repository.delete_candidate(
        candidate_id
    )

    if not deleted:
        raise HTTPException(
            status_code=404,
            detail="Candidat introuvable"
        )

    return {
        "message": "Candidat supprimé avec succès",
        "candidate_id": candidate_id
    }


@app.get(
    "/screenings",
    dependencies=[Depends(require_api_key)]
)
def list_screenings():
    return screening_repository.get_screenings()


@app.get(
    "/screenings/{screening_id}",
    dependencies=[Depends(require_api_key)]
)
def retrieve_screening(screening_id: int):
    screening = screening_repository.get_screening(
        screening_id
    )

    if screening is None:
        raise HTTPException(
            status_code=404,
            detail="Analyse introuvable"
        )

    return screening


@app.delete(
    "/screenings/{screening_id}",
    dependencies=[Depends(require_api_key)]
)
def remove_screening(screening_id: int):
    deleted = screening_repository.delete_screening(
        screening_id
    )

    if not deleted:
        raise HTTPException(
            status_code=404,
            detail="Analyse introuvable"
        )

    return {
        "message": "Analyse supprimée avec succès",
        "screening_id": screening_id
    }


@app.get(
    "/jobs/{job_id}/ranking",
    dependencies=[Depends(require_api_key)]
)
def job_ranking(job_id: int):
    job = job_repository.get_job(job_id)

    if job is None:
        raise HTTPException(
            status_code=404,
            detail="Offre introuvable"
        )

    return screening_repository.get_job_ranking(job_id)




# Human verdicts are stored separately from automatic recommendations.
class ReviewRequest(BaseModel):
    verdict: Literal["preselectionne", "refuse"]
    reviewer: str = Field(min_length=1, max_length=100)
    comment: str = Field(min_length=1, max_length=1000)


@app.get("/screenings/{screening_id}/review", dependencies=[Depends(require_api_key)])
def screening_review_endpoint(screening_id: int):
    try:
        return {"review": review_repository.get_review(screening_id)}
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/screenings/{screening_id}/review", status_code=201,
          dependencies=[Depends(require_api_key)])
def save_screening_review_endpoint(screening_id: int, req: ReviewRequest):
    try:
        return review_repository.save_review(screening_id, req.verdict, req.reviewer, req.comment)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except FileExistsError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
