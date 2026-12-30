from cvscreen.database import init_db

from cvscreen.repositories.jobs import get_jobs

from cvscreen.repositories.candidates import (
    create_candidate,
    get_candidates,
    delete_candidate
)

from cvscreen.repositories.screenings import (
    create_screening,
    get_screenings,
    get_candidate_screenings,
    get_job_ranking
)


init_db()

jobs = get_jobs()

if not jobs:
    raise RuntimeError("No job offers available.")

job = jobs[0]

print("\n--- SELECTED JOB ---")
print(job.title)


print("\n--- CREATE CANDIDATE ---")

candidate = create_candidate()

print(candidate)


print("\n--- CREATE SCREENING ---")

# Simulated screening result for repository testing
result = {
    "decision": "preselectionne",
    "needs_human_review": False,
    "score": {
        "score": 100,
        "skills_ratio": 1,
        "skills_points": 90,
        "experience_points": 10,
        "matched_skills": job.required_skills,
        "missing_skills": [],
        "years_experience": job.min_years_experience,
        "min_years_experience": job.min_years_experience,
        "band": "eleve"
    },
    "explanation": "Test de persistance du résultat.",
    "suggestions": {}
}

try:
    screening = create_screening(
        candidate_id=candidate["id"],
        job=job,
        result=result
    )

    print("Screening ID:", screening["id"])
    print("Score:", screening["score"])
    print("Decision:", screening["decision"])


    print("\n--- ALL CANDIDATES ---")

    for c in get_candidates():
        print(c["id"], c["reference"])


    print("\n--- ALL SCREENINGS ---")

    for s in get_screenings():
        print(
            s["candidate_reference"],
            s["score"],
            s["decision"]
        )


    print("\n--- CANDIDATE HISTORY ---")

    history = get_candidate_screenings(
        candidate["id"]
    )

    print("Number of analyses:", len(history))


    print("\n--- JOB RANKING ---")

    ranking = get_job_ranking(int(job.job_id))

    for position, s in enumerate(ranking, start=1):
        print(
            position,
            s["candidate_reference"],
            s["score"]
        )

finally:
    print("\n--- CLEANUP TEST DATA ---")

    print(
        "Candidate deleted:",
        delete_candidate(candidate["id"])
    )