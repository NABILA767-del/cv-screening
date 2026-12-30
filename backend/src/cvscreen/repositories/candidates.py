from uuid import uuid4

from ..database import get_db


def create_candidate(reference=None):
    if reference is None:
        reference = f"CV-{uuid4().hex[:12].upper()}"

    with get_db() as conn:
        cursor = conn.execute(
            """
            INSERT INTO candidates (reference)
            VALUES (?)
            """,
            (reference,)
        )

        candidate_id = cursor.lastrowid

        row = conn.execute(
            "SELECT * FROM candidates WHERE id = ?",
            (candidate_id,)
        ).fetchone()

        return dict(row)


def get_candidates():
    with get_db() as conn:
        rows = conn.execute(
            """
            SELECT *
            FROM candidates
            ORDER BY id DESC
            """
        ).fetchall()

        return [dict(row) for row in rows]


def get_candidate(candidate_id):
    with get_db() as conn:
        row = conn.execute(
            """
            SELECT *
            FROM candidates
            WHERE id = ?
            """,
            (candidate_id,)
        ).fetchone()

        return dict(row) if row else None


def delete_candidate(candidate_id):
    with get_db() as conn:
        cursor = conn.execute(
            """
            DELETE FROM candidates
            WHERE id = ?
            """,
            (candidate_id,)
        )

        return cursor.rowcount > 0