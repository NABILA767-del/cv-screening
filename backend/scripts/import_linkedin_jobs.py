"""Preview or import the five reviewed LinkedIn offers from backend/data."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"
DRAFT = DATA / "jobs_linkedin_annotated.json"
VERIFIED = DATA / "jobs_linkedin_verified.json"

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--confirm-reviewed", action="store_true",
                        help="You have read the postings, checked evidence and approved every annotation.")
    args = parser.parse_args()
    jobs = json.loads(DRAFT.read_text(encoding="utf-8-sig"))
    if len(jobs) != 5 or len({j["category"] for j in jobs}) != 5:
        raise ValueError("Five jobs in distinct categories are required")
    for j in jobs:
        if not j["required_skills"] or j["min_years_experience"] is None:
            raise ValueError(f"Incomplete annotation: {j['title']}")
        print(f"{j['title']}: {len(j['required_skills'])} skills, numeric minimum={j['min_years_experience']}")
    if not args.confirm_reviewed:
        print("Preview only. No changes made. Review the source and annotations before using --confirm-reviewed.")
        return
    from cvscreen.database import init_db
    from cvscreen.repositories.jobs import create_job, get_jobs
    from cvscreen.schemas import JobCreate, JobOffer

    payloads = [JobCreate(**{k: j[k] for k in
                     ("title","description","required_skills","min_years_experience","category")}) for j in jobs]
    for j in jobs:
        JobOffer(**{k: j[k] for k in
                     ("job_id","title","description","required_skills","min_years_experience","category")})
    init_db()
    current = {j.title.strip().casefold(): j for j in get_jobs()}
    for job, payload in zip(jobs, payloads):
        existing = current.get(job["title"].strip().casefold())
        if existing:
            same = (set(existing.required_skills) == set(payload.required_skills)
                    and existing.min_years_experience == payload.min_years_experience
                    and existing.description == payload.description)
            print(("Déjà présente : " if same else "Conflit de titre, offre existante conservée : ") + job["title"])
            if not same:
                print("Vérifiez cette offre dans l'interface : aucun remplacement automatique.")
            continue
        added = create_job(payload)
        current[added.title.strip().casefold()] = added
        print("Ajoutée :", added.title, "(ID:", added.job_id, ")")
    approved=[{**j,"validated":True,"annotation_status":"human_review_confirmed_by_operator"} for j in jobs]
    VERIFIED.write_text(json.dumps(approved,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("Annotations approuvées:", VERIFIED)
    print("Les anciens fichiers et les offres existantes sont conservés.")

if __name__ == "__main__":
    main()
