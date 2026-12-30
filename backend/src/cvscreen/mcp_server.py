"""Read-only TalentScope MCP tools (stdio). No candidate data is accepted."""
from __future__ import annotations

import json
from mcp.server.fastmcp import FastMCP
from .training_catalog import lookup_training
from .normalize import normalize_skill
from . import config

mcp = FastMCP("TalentScope")

@mcp.tool()
def suggere_formation(competence_manquante: str) -> dict:
    """Look up an illustrative training topic for a missing skill."""
    skill = normalize_skill(competence_manquante)
    if not skill or len(skill) > 200:
        return {"success": False, "error": "Compétence invalide"}
    return {"success": True, "competence": skill,
            "formation": lookup_training(skill), "source": "catalogue illustratif"}

@mcp.tool()
def liste_competences_requises(job_id: str) -> dict:
    """Read required job skills; accepts SQLite job IDs or academic dataset IDs."""
    if job_id.isdecimal():
        from .repositories.jobs import get_job
        job = get_job(int(job_id))
        if job:
            return {"success": True, "job_id": job_id, "title": job.title,
                    "required_skills": job.required_skills,
                    "min_years_experience": job.min_years_experience}
    else:
        path = config.DATA_DIR / "jobs.json"
        if path.exists():
            for job in json.loads(path.read_text(encoding="utf-8")):
                if str(job["job_id"]) == job_id:
                    return {"success": True, "job_id": job_id, "title": job["title"],
                            "required_skills": job["required_skills"],
                            "min_years_experience": job.get("min_years_experience", 0)}
    return {"success": False, "error": "Offre introuvable"}

if __name__ == "__main__":
    mcp.run(transport="stdio")
