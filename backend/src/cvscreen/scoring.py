"""Score déterministe en Python (aucun LLM, aucune donnée d'identité en entrée).

score = 90 × (compétences obligatoires trouvées / requises)
      + 10 × min(années d'expérience / années requises, 1)      (bonus d'expérience)
"""
from __future__ import annotations

from . import config
from .normalize import normalize_skill, skill_matches
from .schemas import CV, JobOffer, ScoreResult


def decision_band(score: float, low: float | None = None, high: float | None = None) -> str:
    low = config.THRESHOLD_LOW if low is None else low
    high = config.THRESHOLD_HIGH if high is None else high
    if score >= high:
        return "eleve"
    if score < low:
        return "faible"
    return "limite"


def compute_score(cv: CV, job: JobOffer) -> ScoreResult:
    candidate = [c for c in (normalize_skill(s) for s in cv.competences) if c]

    required, seen = [], set()
    for r in job.required_skills:  # normalisation + dédoublonnage des exigences
        n = normalize_skill(r)
        if n and n not in seen:
            seen.add(n)
            required.append(n)

    matched = [r for r in required if any(skill_matches(r, c) for c in candidate)]
    missing = [r for r in required if r not in matched]
    ratio = len(matched) / len(required) if required else 0.0

    years = float(cv.annees_experience or 0.0)
    exp_ratio = 1.0 if job.min_years_experience <= 0 else min(years / job.min_years_experience, 1.0)

    skills_pts = config.SKILLS_WEIGHT * ratio
    exp_pts = config.EXPERIENCE_WEIGHT * exp_ratio
    score = round(skills_pts + exp_pts, 1)

    return ScoreResult(
        score=score,
        skills_ratio=round(ratio, 3),
        skills_points=round(skills_pts, 1),
        experience_points=round(exp_pts, 1),
        matched_skills=matched,
        missing_skills=missing,
        years_experience=years,
        min_years_experience=job.min_years_experience,
        band=decision_band(score),
    )
