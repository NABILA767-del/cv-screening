from ..database import get_db
from ..schemas import JobCreate, JobOffer


def _row_to_job(conn, row) -> JobOffer:
    """Convert a database record into a JobOffer."""

    skills = conn.execute(
        """
        SELECT skill
        FROM job_skills
        WHERE job_id = ?
        ORDER BY id
        """,
        (row["id"],),
    ).fetchall()

    return JobOffer(
        job_id=str(row["id"]),
        title=row["title"],
        description=row["description"],
        required_skills=[s["skill"] for s in skills],
        min_years_experience=row["min_years_experience"],
    )


def create_job(job: JobCreate) -> JobOffer:
    """Create a new job offer and its mandatory skills."""

    with get_db() as conn:

        cursor = conn.execute(
            """
            INSERT INTO job_offers (
                title,
                description,
                min_years_experience
            )
            VALUES (?, ?, ?)
            """,
            (
                job.title,
                job.description,
                job.min_years_experience,
            ),
        )

        job_id = cursor.lastrowid

        conn.executemany(
            """
            INSERT INTO job_skills (job_id, skill)
            VALUES (?, ?)
            """,
            [
                (job_id, skill)
                for skill in job.required_skills
            ],
        )

        row = conn.execute(
            "SELECT * FROM job_offers WHERE id = ?",
            (job_id,),
        ).fetchone()

        return _row_to_job(conn, row)


def get_jobs() -> list[JobOffer]:
    """Retrieve all job offers."""

    with get_db() as conn:

        rows = conn.execute(
            """
            SELECT *
            FROM job_offers
            ORDER BY id DESC
            """
        ).fetchall()

        return [
            _row_to_job(conn, row)
            for row in rows
        ]


def get_job(job_id: int) -> JobOffer | None:
    """Retrieve a single job offer."""

    with get_db() as conn:

        row = conn.execute(
            "SELECT * FROM job_offers WHERE id = ?",
            (job_id,),
        ).fetchone()

        if row is None:
            return None

        return _row_to_job(conn, row)


def update_job(
    job_id: int,
    job: JobCreate,
) -> JobOffer | None:
    """Update an existing job offer."""

    with get_db() as conn:

        cursor = conn.execute(
            """
            UPDATE job_offers
            SET title = ?,
                description = ?,
                min_years_experience = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (
                job.title,
                job.description,
                job.min_years_experience,
                job_id,
            ),
        )

        if cursor.rowcount == 0:
            return None

        conn.execute(
            "DELETE FROM job_skills WHERE job_id = ?",
            (job_id,),
        )

        conn.executemany(
            """
            INSERT INTO job_skills (job_id, skill)
            VALUES (?, ?)
            """,
            [
                (job_id, skill)
                for skill in job.required_skills
            ],
        )

        row = conn.execute(
            "SELECT * FROM job_offers WHERE id = ?",
            (job_id,),
        ).fetchone()

        return _row_to_job(conn, row)


def delete_job(job_id: int) -> bool:
    """Delete a job offer and its associated skills."""

    with get_db() as conn:

        cursor = conn.execute(
            "DELETE FROM job_offers WHERE id = ?",
            (job_id,),
        )

        return cursor.rowcount > 0