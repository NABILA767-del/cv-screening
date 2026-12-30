# TalentScope upgrade — quick install

Run these commands in Windows PowerShell from the existing `cv-screening` root. Stop both dev servers first (Ctrl+C). Extract this ZIP into the project root so `talentscope-upgrade/apply_upgrade.py` is present.

```powershell
python .\talentscope-upgrade\apply_upgrade.py --dry-run
python .\talentscope-upgrade\apply_upgrade.py
cd backend
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip install -e .
python -m pytest tests/ -v
```

If your virtual environment lives in the root rather than backend, activate `..\.venv\Scripts\Activate.ps1` instead. Existing `.env`, SQLite and datasets are not overwritten. Edited files are backed up under `.git/talentscope-upgrades/` (when a Git directory exists). If dry run says it cannot find an anchor, stop and send the message.

## Run

In the backend terminal:

```powershell
$env:API_LLM_SUMMARY = "1"
$env:API_MCP_AGENT = "1"
$env:LANGSMITH_HIDE_INPUTS = "true"
$env:LANGSMITH_HIDE_OUTPUTS = "true"
python -m uvicorn cvscreen.api:app --reload --host 127.0.0.1 --port 8000
```

In a second terminal from the project root:

```powershell
cd frontend
npm run dev
```

Open http://localhost:5173. Use the same API key/configuration you already used. You can make the flags persistent in backend/.env later. This is a local academic prototype with one shared API key, not an individually authenticated reviewer system.

## Try the review workflow

Select your Data Engineer offer: Python, SQL, Apache Spark, Kafka, Airflow; 2 years required. Paste an anonymized synthetic CV:

```
Data engineer with 2 years of professional experience.
Technical skills: Python, SQL. Experience developing SQL queries and Python scripts, and a master's degree in computer science.
```

Expected if extracted faithfully: 46/100, human review, missing Spark/Kafka/Airflow, training suggestions from MCP, LLM summary, and a human review form. Save a reviewer reference and comment; reopen the result from history. The recommendation, score and human verdict are separate. The human verdict is immutable for each screening; use a new screening for reconsideration. Do not enter real candidate identities or raw CV text into reviewer comments.

## Academic data and evaluation

From the backend terminal with its virtual environment active:

```powershell
python scripts/audit_datasets.py
python scripts/seed_demo_jobs.py
```

The seeding script adds the five **curated teaching offers** only, without deleting your existing offers or creating duplicates by title. The original five LinkedIn excerpts are *not* validated job requirements: a Service Technician job is HVAC, not IT, and several descriptions are truncated. Obtain complete original postings before manually validating their required skills and experience. No labels have been fabricated or changed. The existing 15 annotation flags are inherited and require manual confirmation.

For new experiments, not reused old caches:

```powershell
python scripts/run_academic_upgrade.py --mode both --delay 2
```

This runs 4 local configurations and 4 LangSmith experiments (60 model calls per group before retries); use `--mode local` for only the local results. Groq and LangSmith credentials, quotas and network must work. The local results go into a new dated folder rather than replacing old results. Check privacy before uploading any dataset; hiding traces does not anonymize a dataset.

## Architecture

CV text (anonymize before API graph) → LLM extraction → Python score/classification → MCP training recommendations (optional LLM tool-calling agent) → deterministic explanation + optional LLM summary → human review marker for borderline results. A separate SQLite review endpoint records the human decision. The LLM cannot change the deterministic score. Match evidence is extracted-skill evidence, not a verified verbatim CV quote; the generated summary is not guaranteed correct.

The existing `/screen` (stateless) and `/screen/job` (persisted) stay available. `GET/POST /screenings/{id}/review` require the existing X-API-Key. The app persists summary and derived analysis, not raw CV text or the whole extracted CV. The current dashboard/ranking continues to report automated recommendations, not human verdicts.

Validation: Python syntax, installer dry-run/idempotence against the attached frontend and a representative backend, native MCP list/call with both tools, SQLite review storage in a test database and dataset counts validated here. Full pytest, Groq/LLM, your exact local repositories and browser rendering must be checked on your machine. No real CV screening results were generated here.
