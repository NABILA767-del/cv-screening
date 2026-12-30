"""Load the five curated teaching offers without deleting existing database rows."""
import json
from pathlib import Path
from cvscreen.database import init_db
from cvscreen.repositories.jobs import get_jobs, create_job
from cvscreen.schemas import JobCreate

def main():
    path = Path(__file__).resolve().parents[1] / "data" / "jobs.json"
    originals = json.loads(path.read_text(encoding="utf-8"))
    selected = [j for j in originals if not str(j["job_id"]).endswith("_linkedin")][:5]
    if len(selected) != 5:
        raise RuntimeError("Five curated jobs required")
    init_db()
    current = {j.title.strip().casefold() for j in get_jobs()}
    for job in selected:
        if job["title"].strip().casefold() in current:
            print("Déjà présente :", job["title"])
            continue
        new = create_job(JobCreate(**{k: v for k,v in job.items() if k != "job_id"}))
        current.add(job["title"].strip().casefold())
        print("Ajoutée :", new.title)

if __name__ == "__main__":
    main()
