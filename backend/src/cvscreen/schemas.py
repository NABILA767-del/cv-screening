from __future__ import annotations

import re
from typing import Optional

from pydantic import BaseModel, Field, field_validator

_NUM = re.compile(r"\d+(?:[.,]\d+)?")


def _to_number(v):
    """Tolère « 5 ans », « 5+ years », « 3,5 » renvoyés par un petit modèle."""
    if v is None or isinstance(v, (int, float)):
        return v
    if isinstance(v, str):
        m = _NUM.search(v)
        return float(m.group().replace(",", ".")) if m else None
    return v


class Experience(BaseModel):
    poste: str = Field(description="Intitulé du poste tel qu'écrit dans le CV")
    entreprise: Optional[str] = Field(default=None, description="Employeur, si écrit")
    duree_annees: Optional[float] = Field(
        default=None, ge=0, le=60,
        description="Durée en années, seulement si écrite ou calculable à partir de dates écrites",
    )

    @field_validator("duree_annees", mode="before")
    @classmethod
    def parse_duree(cls, v):
        return _to_number(v)


class Formation(BaseModel):
    diplome: str = Field(description="Diplôme ou certification tel qu'écrit")
    etablissement: Optional[str] = Field(default=None, description="Établissement, si écrit")
    annee: Optional[int] = Field(default=None, ge=1950, le=2100, description="Année d'obtention, si écrite")


class CV(BaseModel):
    """Informations extraites d'un CV. Aucun champ d'identité (nom, adresse, âge...) : minimisation."""

    competences: list[str] = Field(
        default_factory=list,
        description="Compétences techniques, outils et savoir-faire métier explicitement cités",
    )
    experiences: list[Experience] = Field(default_factory=list, description="Expériences professionnelles")
    formation: list[Formation] = Field(default_factory=list, description="Formations et diplômes")
    annees_experience: Optional[float] = Field(
        default=None, ge=0, le=60,
        description="Total d'années d'expérience professionnelle, seulement si écrit ou calculable",
    )

    @field_validator("annees_experience", mode="before")
    @classmethod
    def parse_annees(cls, v):
        return _to_number(v)

    @field_validator("competences")
    @classmethod
    def _clean_skills(cls, v: list[str]) -> list[str]:
        seen, out = set(), []
        for s in v:
            s = str(s).strip()
            if s and s.lower() not in seen:
                seen.add(s.lower())
                out.append(s)
        return out


class JobOffer(BaseModel):
    job_id: str = "job"
    title: str
    required_skills: list[str] = Field(min_length=1, description="Compétences obligatoires")
    min_years_experience: float = Field(default=0, ge=0)
    description: str = ""
    category: Optional[str] = None  # catégorie du dataset correspondant (usage : tests)


class ScoreResult(BaseModel):
    score: float
    skills_ratio: float
    skills_points: float
    experience_points: float
    matched_skills: list[str]
    missing_skills: list[str]
    years_experience: float
    min_years_experience: float
    band: str  # "eleve" | "limite" | "faible"
    
    
class JobCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = ""
    required_skills: list[str] = Field(min_length=1)
    min_years_experience: float = Field(default=0, ge=0)

    @field_validator("title")
    @classmethod
    def clean_title(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Le titre est obligatoire")
        return v

    @field_validator("required_skills")
    @classmethod
    def clean_required_skills(cls, v: list[str]) -> list[str]:
        seen = set()
        skills = []

        for skill in v:
            skill = skill.strip()

            if skill and skill.lower() not in seen:
                seen.add(skill.lower())
                skills.append(skill)

        if not skills:
            raise ValueError(
                "Au moins une compétence est obligatoire"
            )

        return skills
