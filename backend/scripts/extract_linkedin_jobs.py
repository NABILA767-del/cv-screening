import csv
import json
import re
from pathlib import Path

SOURCE = Path("data/linkedin/postings.csv")
OUTPUT = Path("data/jobs_linkedin_candidates.json")

csv.field_size_limit(2**31 - 1)

CATEGORIES = {
    "INFORMATION-TECHNOLOGY": r"IT Support|Help Desk|System Administrator|Network Engineer",
    "HR": r"Human Resources|HR Specialist|HR Coordinator|Recruiter",
    "ACCOUNTANT": r"Accountant|Accounting Specialist",
    "SALES": r"Sales Representative|Business Development|Account Executive",
    "DIGITAL-MEDIA": r"Digital Marketing|Social Media|Content Marketing",
}

best_jobs = {}

with SOURCE.open(encoding="utf-8-sig", newline="") as file:
    reader = csv.DictReader(file)

    for row in reader:
        title = row.get("title") or ""
        description = row.get("description") or ""
        skills_description = row.get("skills_desc") or ""

        if len(description) < 500:
            continue

        for category, pattern in CATEGORIES.items():

            if not re.search(pattern, title, re.IGNORECASE):
                continue

            # Prefer detailed postings with qualification sections.
            quality = sum(
                keyword in description.lower()
                for keyword in [
                    "requirements",
                    "qualifications",
                    "experience",
                    "required",
                    "skills",
                ]
            )

            current = best_jobs.get(category)

            if current is None or quality > current["quality"]:

                best_jobs[category] = {
                    "quality": quality,
                    "job": {
                        "job_id": f"job_{category.lower()}_linkedin",
                        "source_job_id": row.get("job_id"),
                        "title": title.strip(),
                        "category": category,
                        "description": description,
                        "skills_description": skills_description,
                        "experience_level": row.get(
                            "formatted_experience_level"
                        ),
                        "required_skills": [],
                        "min_years_experience": None,
                        "validated": False,
                    },
                }

jobs = [item["job"] for item in best_jobs.values()]

OUTPUT.write_text(
    json.dumps(jobs, ensure_ascii=False, indent=2),
    encoding="utf-8",
)

print(f"{len(jobs)} offres sélectionnées.")

for job in jobs:
    print(
        job["category"],
        "|",
        job["title"],
        "|",
        len(job["description"]),
        "caractères",
    )

print(f"Résultat : {OUTPUT}")