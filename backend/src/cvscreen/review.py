"""Persist human verdict separately from the immutable screening recommendation."""
from __future__ import annotations
import json
import sqlite3
from .database import get_db

def init_review_db():
    with get_db() as db:
        db.execute("""
          CREATE TABLE IF NOT EXISTS screening_reviews (
            screening_id INTEGER PRIMARY KEY REFERENCES screening_results(id) ON DELETE CASCADE,
            verdict TEXT NOT NULL CHECK(verdict IN ('preselectionne','refuse')),
            reviewer TEXT NOT NULL,
            comment TEXT NOT NULL,
            reviewed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
          )
        """)

def persist_analysis(screening_id: int, summary: str | None, analysis: dict | None):
    """Only derived facts, not raw CV or full extracted personal data."""
    with get_db() as db:
        row = db.execute("SELECT result_json FROM screening_results WHERE id=?", (screening_id,)).fetchone()
        if row is None:
            raise LookupError("Screening not found")
        result = json.loads(row[0])
        result.update({"summary": summary, "analysis": analysis})
        db.execute("UPDATE screening_results SET result_json=? WHERE id=?",
                   (json.dumps(result, ensure_ascii=False), screening_id))

def get_review(screening_id: int):
    with get_db() as db:
        if db.execute("SELECT id FROM screening_results WHERE id=?", (screening_id,)).fetchone() is None:
            raise LookupError("Analyse introuvable")
        row = db.execute("SELECT * FROM screening_reviews WHERE screening_id=?", (screening_id,)).fetchone()
        return dict(row) if row else None

def save_review(screening_id: int, verdict: str, reviewer: str, comment: str):
    # Explicit human review: one immutable verdict per analysis.
    if verdict not in ("preselectionne", "refuse") or not reviewer.strip() or not comment.strip():
        raise ValueError("Avis, référence du relecteur et justification obligatoires")
    try:
        with get_db() as db:
            if db.execute("SELECT id FROM screening_results WHERE id=?", (screening_id,)).fetchone() is None:
                raise LookupError("Analyse introuvable")
            db.execute("INSERT INTO screening_reviews(screening_id,verdict,reviewer,comment) VALUES (?,?,?,?)",
                       (screening_id, verdict, reviewer.strip(), comment.strip()))
            row = db.execute("SELECT * FROM screening_reviews WHERE screening_id=?", (screening_id,)).fetchone()
            return dict(row)
    except sqlite3.IntegrityError as exc:
        raise FileExistsError("Un avis humain existe déjà pour cette analyse") from exc
