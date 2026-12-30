"""Graphe LangGraph : extraire → scorer → branche (élevé / faible / limite).

   START → extraire ─┬─(échec)────────────────────────────────┐
                     └→ scorer ─┬─ élevé  → expliquer_accepte → END
                                ├─ faible → expliquer_refus   → END   (refus motivé)
                                └─ limite → expliquer_limite → revue_humaine → END
"""
from __future__ import annotations

from typing import Callable, Optional, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt  # noqa: F401  (Command ré-exporté pour les notebooks)

from .explain import DECISIONS, extraction_failure_explanation, template_explanation
from .extraction import ExtractionError
from .schemas import CV, JobOffer, ScoreResult
from .scoring import compute_score
from .normalize import skill_matches
from .mcp_client import get_training
from functools import lru_cache

try:  # le nom de la classe a changé selon les versions
    from langgraph.checkpoint.memory import InMemorySaver as _Saver
except ImportError:  # pragma: no cover
    from langgraph.checkpoint.memory import MemorySaver as _Saver


class ScreeningState(TypedDict, total=False):
    cv_text: str
    job: dict
    cv: Optional[dict]
    extraction_error: Optional[str]
    score: Optional[dict]
    band: str
    decision: str
    suggestions: dict
    explanation: str
    summary: Optional[str]
    analysis: Optional[dict]
    needs_human_review: bool
    reviewer_verdict: Optional[dict]


def build_graph(extractor: Callable[[str], CV], summarizer: Callable | None = None,
                interrupt_on_review: bool = False, checkpointer=None, training_provider=None):
    """interrupt_on_review=False : marqueur (decision = revue_humaine, needs_human_review = True).
    interrupt_on_review=True : le graphe s'arrête (interrupt) jusqu'à Command(resume={...})."""

    @lru_cache(maxsize=256)
    def cached_training(skills: tuple[str, ...]):
        return get_training(list(skills))

    def extraire(state: ScreeningState):
        try:
            return {"cv": extractor(state["cv_text"]).model_dump(), "extraction_error": None}
        except ExtractionError as exc:
            return {"cv": None, "extraction_error": type(exc).__name__}

    def route_after_extract(state: ScreeningState) -> str:
        return "revue_humaine" if state.get("extraction_error") else "scorer"

    def scorer(state: ScreeningState):
        result = compute_score(CV(**state["cv"]), JobOffer(**state["job"]))
        return {"score": result.model_dump(), "band": result.band}

    def route_after_score(state: ScreeningState) -> str:
        return {"eleve": "expliquer_accepte", "faible": "expliquer_refus", "limite": "expliquer_limite"}[state["band"]]

    def _expliquer(mode: str):
        def node(state: ScreeningState):
            job, sc = JobOffer(**state["job"]), ScoreResult(**state["score"])
            # All training lookups go through MCP. No candidate details are sent.
            try:
                if not sc.missing_skills:
                    suggestions, source = {}, "not_needed"
                elif training_provider is not None:
                    suggestions, source = training_provider(sc.missing_skills)
                else:
                    suggestions, source = cached_training(tuple(sc.missing_skills)), "mcp"
            except Exception:
                # Explicit failure, never silently substitute invented training.
                suggestions = {s: "Catalogue MCP momentanément indisponible." for s in sc.missing_skills}
                source = "unavailable"
            cv = CV(**state["cv"])
            analysis = {
                "skills": [{"skill": skill, "matched": True,
                            "extracted_matches": [c for c in cv.competences if skill_matches(skill, c)]}
                           for skill in sc.matched_skills] +
                          [{"skill": skill, "matched": False, "extracted_matches": []}
                           for skill in sc.missing_skills],
                "skills_points": sc.skills_points,
                "experience_points": sc.experience_points,
                "experience_known": cv.annees_experience is not None,
                "training_source": source,
                "summary_status": "disabled",
            }
            update = {"decision": mode, "suggestions": suggestions,
                      "explanation": template_explanation(mode, job, sc, suggestions),
                      "needs_human_review": mode == "revue_humaine", "analysis": analysis}
            if summarizer is not None:
                try:
                    update["summary"] = summarizer(mode, job, sc, suggestions)
                except Exception:
                    update["summary"] = None
                analysis["summary_status"] = "generated" if update["summary"] else "unavailable"
            return update
        return node

    def revue_humaine(state: ScreeningState):
        update: dict = {}
        if state.get("extraction_error"):
            update["explanation"] = extraction_failure_explanation(state["extraction_error"])
            update["analysis"] = {"training_source": "not_needed", "summary_status": "not_needed",
                                  "skills": [], "extraction_failed": True}
        if interrupt_on_review:
            verdict = interrupt({
                "question": "Valider la décision : 'preselectionne' ou 'refuse' ?",
                "score": state.get("score"), "explication": update.get("explanation") or state.get("explanation"),
            })
            if verdict.get("decision") not in ("preselectionne", "refuse"):
                raise ValueError("decision doit valoir 'preselectionne' ou 'refuse'")
            return {**update, "decision": verdict["decision"], "needs_human_review": False,
                    "reviewer_verdict": verdict}
        return {**update, "decision": "revue_humaine", "needs_human_review": True}

    g = StateGraph(ScreeningState)
    g.add_node("extraire", extraire)
    g.add_node("scorer", scorer)
    g.add_node("expliquer_accepte", _expliquer("preselectionne"))
    g.add_node("expliquer_refus", _expliquer("refuse"))
    g.add_node("expliquer_limite", _expliquer("revue_humaine"))
    g.add_node("revue_humaine", revue_humaine)

    g.add_edge(START, "extraire")
    g.add_conditional_edges("extraire", route_after_extract, {"scorer": "scorer", "revue_humaine": "revue_humaine"})
    g.add_conditional_edges("scorer", route_after_score, {
        "expliquer_accepte": "expliquer_accepte", "expliquer_refus": "expliquer_refus",
        "expliquer_limite": "expliquer_limite"})
    g.add_edge("expliquer_accepte", END)
    g.add_edge("expliquer_refus", END)
    g.add_edge("expliquer_limite", "revue_humaine")
    g.add_edge("revue_humaine", END)

    if interrupt_on_review and checkpointer is None:
        checkpointer = _Saver()
    return g.compile(checkpointer=checkpointer)


def screen(graph, cv_text: str, job: JobOffer, thread_id: str | None = None) -> dict:
    """Lance le graphe. Avec checkpointer (mode interrupt), fournir un thread_id."""
    cfg = {"configurable": {"thread_id": thread_id}} if thread_id else None
    return graph.invoke({"cv_text": cv_text, "job": job.model_dump()}, config=cfg)
