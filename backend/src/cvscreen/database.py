import sqlite3
from pathlib import Path
from contextlib import contextmanager


# Absolute path to the backend directory
BASE_DIR = Path(__file__).resolve().parents[2]

# Database location
DB_PATH = BASE_DIR / "data" / "recruitment.db"


@contextmanager
def get_db():
    """Open and safely close a database connection."""

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(DB_PATH), timeout=10)

    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")

    try:
        yield conn
        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def init_db():
    """Create the database tables if they do not exist."""

    with get_db() as conn:

        conn.executescript("""
            CREATE TABLE IF NOT EXISTS job_offers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                min_years_experience REAL NOT NULL DEFAULT 0
                    CHECK (min_years_experience >= 0),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS job_skills (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_id INTEGER NOT NULL,
                skill TEXT NOT NULL COLLATE NOCASE,

                FOREIGN KEY (job_id)
                    REFERENCES job_offers(id)
                    ON DELETE CASCADE,

                UNIQUE (job_id, skill)
            );
            CREATE TABLE IF NOT EXISTS candidates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                reference TEXT NOT NULL UNIQUE,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS screening_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                candidate_id INTEGER NOT NULL,
                job_id INTEGER,
                job_snapshot TEXT NOT NULL,
                score REAL CHECK (score BETWEEN 0 AND 100),
                decision TEXT NOT NULL CHECK (
                    decision IN (
                        'preselectionne',
                        'revue_humaine',
                        'refuse'
                    )
                ),
                needs_human_review INTEGER NOT NULL DEFAULT 0,
                explanation TEXT NOT NULL,
                result_json TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (candidate_id)
                    REFERENCES candidates(id)
                    ON DELETE CASCADE,

                FOREIGN KEY (job_id)
                    REFERENCES job_offers(id)
                    ON DELETE SET NULL
            );

            CREATE INDEX IF NOT EXISTS idx_screening_candidate
            ON screening_results(candidate_id);

            CREATE INDEX IF NOT EXISTS idx_screening_job
            ON screening_results(job_id);
        """)

    print(f"Database initialized: {DB_PATH}")



if __name__ == "__main__":
    init_db()