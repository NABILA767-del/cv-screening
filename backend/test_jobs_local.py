from cvscreen.database import init_db
from cvscreen.schemas import JobCreate
from cvscreen.repositories.jobs import (
    create_job,
    get_jobs,
    get_job,
    update_job,
    delete_job,
)

init_db()

# CREATE
print("\n--- CREATE ---")

job = create_job(
    JobCreate(
        title="Data Engineer",
        description="Develop and maintain data pipelines.",
        required_skills=[
            "Python",
            "SQL",
            "Apache Spark",
            "Kafka",
        ],
        min_years_experience=2,
    )
)

job_id = int(job.job_id)

print(job.model_dump_json(indent=2))


# READ ALL
print("\n--- READ ALL ---")

for offer in get_jobs():
    print(offer.title, offer.required_skills)


# READ ONE
print("\n--- READ ONE ---")

print(get_job(job_id))


# UPDATE
print("\n--- UPDATE ---")

updated = update_job(
    job_id,
    JobCreate(
        title="Senior Data Engineer",
        description="Design scalable data architectures.",
        required_skills=[
            "Python",
            "SQL",
            "Apache Spark",
            "Kafka",
            "Airflow",
        ],
        min_years_experience=5,
    ),
)

print(updated.model_dump_json(indent=2))


# DELETE
print("\n--- DELETE ---")

print("Deleted:", delete_job(job_id))
print("Job after deletion:", get_job(job_id))