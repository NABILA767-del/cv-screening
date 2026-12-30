"""Tests du graphe LangGraph avec un extracteur factice (aucun appel LLM)."""
from langgraph.types import Command

from cvscreen.extraction import ExtractionError
from cvscreen.graph import build_graph, screen
from cvscreen.schemas import CV, JobOffer

JOB = JobOffer(job_id="j", title="Analyste", required_skills=["sql", "python", "excel", "power bi", "statistics"],
               min_years_experience=2)
TEXT = "x" * 80

STRONG = CV(competences=["sql", "python", "excel", "power bi", "statistics"], annees_experience=5)
BORDER = CV(competences=["sql", "excel"], annees_experience=2)          # 36 + 10 = 46
WEAK = CV(competences=["cooking"], annees_experience=0)


def run(cv, **kw):
    return screen(build_graph(lambda _t: cv, **kw), TEXT, JOB)


def test_high_score_is_preselected():
    st = run(STRONG)
    assert st["decision"] == "preselectionne" and not st["needs_human_review"]


def test_low_score_gets_motivated_refusal_and_training_suggestions():
    st = run(WEAK)
    assert st["decision"] == "refuse"
    assert "Motif" in st["explanation"] and st["suggestions"]


def test_borderline_is_flagged_for_human_review():
    st = run(BORDER)
    assert st["decision"] == "revue_humaine" and st["needs_human_review"] is True


def test_extraction_failure_goes_to_human_review():
    def boom(_t):
        raise ExtractionError("sortie invalide")
    st = screen(build_graph(boom), TEXT, JOB)
    assert st["decision"] == "revue_humaine" and "échoué" in st["explanation"]


def test_interrupt_then_resume_with_human_verdict():
    graph = build_graph(lambda _t: BORDER, interrupt_on_review=True)
    cfg = {"configurable": {"thread_id": "t-1"}}
    first = graph.invoke({"cv_text": TEXT, "job": JOB.model_dump()}, config=cfg)
    assert "__interrupt__" in first
    final = graph.invoke(Command(resume={"decision": "preselectionne", "reviewer": "drh", "comment": "ok"}), config=cfg)
    assert final["decision"] == "preselectionne" and final["needs_human_review"] is False
