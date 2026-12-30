import pytest

from cvscreen.schemas import CV, JobOffer
from cvscreen.scoring import compute_score, decision_band

JOB = JobOffer(job_id="j", title="Analyste", required_skills=["SQL", "Python", "Excel", "Power BI", "Statistics"],
               min_years_experience=2)


def test_full_match_gives_100():
    cv = CV(competences=["sql", "Python", "MS Excel", "power bi", "statistics"], annees_experience=5)
    r = compute_score(cv, JOB)
    assert r.score == 100.0 and r.band == "eleve" and r.missing_skills == []


def test_partial_match_and_experience_bonus():
    cv = CV(competences=["SQL", "Excel"], annees_experience=1)   # 2/5 -> 36 pts ; 1/2 an -> 5 pts
    r = compute_score(cv, JOB)
    assert r.score == 41.0 and r.band == "limite"
    assert set(r.missing_skills) == {"python", "power bi", "statistics"}


def test_no_skill_is_refused():
    r = compute_score(CV(competences=["cooking"]), JOB)
    assert r.score == 0.0 and r.band == "faible"


def test_thresholds():
    assert decision_band(60) == "eleve" and decision_band(59.9) == "limite"
    assert decision_band(40) == "limite" and decision_band(39.9) == "faible"


def test_score_independent_of_anything_but_cv_fields():
    """Le score ne dépend que des compétences et des années : le CV n'a aucun champ d'identité."""
    assert "nom" not in CV.model_fields and "prenom" not in CV.model_fields
    a = compute_score(CV(competences=["SQL"], annees_experience=3), JOB)
    b = compute_score(CV(competences=["SQL"], annees_experience=3), JOB)
    assert a == b


def test_years_string_is_coerced():
    assert CV(competences=[], annees_experience="5+ years").annees_experience == 5.0
