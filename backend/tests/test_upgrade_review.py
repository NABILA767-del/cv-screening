from contextlib import contextmanager
import sqlite3
import pytest
from cvscreen import review

def test_immutable_review_and_analysis(tmp_path, monkeypatch):
    path = tmp_path / "screening.db"
    @contextmanager
    def fake_db():
        db = sqlite3.connect(path)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        try:
            with db:
                yield db
        finally:
            db.close()
    monkeypatch.setattr(review, "get_db", fake_db)
    with fake_db() as db:
        db.execute("CREATE TABLE screening_results(id INTEGER PRIMARY KEY, result_json TEXT, decision TEXT)")
        db.execute("INSERT INTO screening_results VALUES (1, '{}', 'revue_humaine')")
    review.init_review_db()
    review.persist_analysis(1, "Résumé", {"training_source":"mcp"})
    assert review.get_review(1) is None
    r = review.save_review(1, "preselectionne", "relecteur-test", "Vérification manuelle")
    assert r["verdict"] == "preselectionne"
    with pytest.raises(FileExistsError):
        review.save_review(1, "refuse", "autre", "Deuxième avis")
    with fake_db() as db:
        assert db.execute("SELECT decision FROM screening_results").fetchone()[0] == "revue_humaine"
        assert '"training_source": "mcp"' in db.execute("SELECT result_json FROM screening_results").fetchone()[0]
        db.execute("DELETE FROM screening_results WHERE id=1")
        assert db.execute("SELECT COUNT(*) FROM screening_reviews").fetchone()[0] == 0

def test_explainability_before_review():
    from cvscreen.graph import build_graph, screen
    from cvscreen.schemas import CV, JobOffer
    calls = []
    def training(skills):
        calls.append("mcp")
        return {s: "Test formation" for s in skills}, "mcp"
    def summary(mode, job, score, suggestions):
        calls.append("llm")
        assert mode == "revue_humaine" and score.score == 46
        return "Synthèse de test"
    job = JobOffer(title="Test", required_skills=["sql","python","excel","linux","kafka"], min_years_experience=2)
    graph = build_graph(lambda _: CV(competences=["sql","excel"], annees_experience=2),
                        summary, training_provider=training)
    state = screen(graph, "CV de test anonyme", job)
    assert calls == ["mcp", "llm"]
    assert state["decision"] == "revue_humaine" and state["needs_human_review"]
    assert state["analysis"]["summary_status"] == "generated"
    assert state["score"]["score"] == 46
