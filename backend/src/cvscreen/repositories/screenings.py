import json

from ..database import get_db


def _deserialize(row):
    result = dict(row)

    result["job_snapshot"] = json.loads(
        result["job_snapshot"]
    )

    result["result_json"] = json.loads(
        result["result_json"]
    )

    result["needs_human_review"] = bool(
        result["needs_human_review"]
    )

    return result


def create_screening(candidate_id, job, result):
    score_data = result.get("score") or {}

    # Store selected screening information only.
    # Do not store raw CV text or extracted identity data.
    safe_result = {
        "decision": result["decision"],
        "needs_human_review": result.get(
            "needs_human_review", False
        ),
        "score": score_data or None,
        "explanation": result["explanation"],
        "suggestions": result.get("suggestions", {})
    }

    with get_db() as conn:
        cursor = conn.execute(
            """
            INSERT INTO screening_results (
                candidate_id,
                job_id,
                job_snapshot,
                score,
                decision,
                needs_human_review,
                explanation,
                result_json
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                candidate_id,
                int(job.job_id),
                job.model_dump_json(),
                score_data.get("score"),
                result["decision"],
                int(result.get("needs_human_review", False)),
                result["explanation"],
                json.dumps(
                    safe_result,
                    ensure_ascii=False
                )
            )
        )

        screening_id = cursor.lastrowid

        row = conn.execute(
            """
            SELECT *
            FROM screening_results
            WHERE id = ?
            """,
            (screening_id,)
        ).fetchone()

        return _deserialize(row)


def get_screenings():
    with get_db() as conn:
        rows = conn.execute(
            """
            SELECT
                s.*,
                c.reference AS candidate_reference
            FROM screening_results s
            JOIN candidates c
                ON s.candidate_id = c.id
            ORDER BY s.id DESC
            """
        ).fetchall()

        return [_deserialize(row) for row in rows]


def get_screening(screening_id):
    with get_db() as conn:
        row = conn.execute(
            """
            SELECT
                s.*,
                c.reference AS candidate_reference
            FROM screening_results s
            JOIN candidates c
                ON s.candidate_id = c.id
            WHERE s.id = ?
            """,
            (screening_id,)
        ).fetchone()

        return _deserialize(row) if row else None


def get_candidate_screenings(candidate_id):
    with get_db() as conn:
        rows = conn.execute(
            """
            SELECT *
            FROM screening_results
            WHERE candidate_id = ?
            ORDER BY id DESC
            """,
            (candidate_id,)
        ).fetchall()

        return [_deserialize(row) for row in rows]


def get_job_ranking(job_id):
    with get_db() as conn:
        rows = conn.execute(
            """
            SELECT
                s.*,
                c.reference AS candidate_reference
            FROM screening_results s
            JOIN candidates c
                ON s.candidate_id = c.id
            WHERE s.job_id = ?
            AND s.id = (
                SELECT MAX(s2.id)
                FROM screening_results s2
                WHERE s2.candidate_id = s.candidate_id
                AND s2.job_id = s.job_id
            )
            ORDER BY
                s.score IS NULL ASC,
                s.score DESC,
                s.id ASC
            """,
            (job_id,)
        ).fetchall()

        return [_deserialize(row) for row in rows]


def delete_screening(screening_id):
    with get_db() as conn:
        cursor = conn.execute(
            """
            DELETE FROM screening_results
            WHERE id = ?
            """,
            (screening_id,)
        )

        return cursor.rowcount > 0
