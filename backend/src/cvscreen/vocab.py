"""Vocabulaire de compétences : sert UNIQUEMENT à pré-remplir un brouillon d'annotation
et à afficher des statistiques. Il n'intervient jamais dans le score ni dans l'extraction."""
from __future__ import annotations

import re

from .normalize import SYNONYMS, normalize_skill

SKILL_VOCAB = [
    # IT
    "sql", "python", "java", "javascript", "c++", "c#", ".net", "html", "css", "php", "linux", "windows",
    "networking", "troubleshooting", "help desk", "active directory", "vmware", "aws", "azure", "cisco",
    "vpn", "dns", "dhcp", "firewall", "itil", "sharepoint", "oracle", "databases", "git", "agile",
    "project management", "data analysis", "machine learning", "tableau", "power bi",
    # RH
    "recruitment", "onboarding", "payroll", "employee relations", "hris", "benefits", "training",
    "performance management", "compliance", "interviewing", "workforce planning", "labor relations",
    "human resources", "talent management", "succession planning", "policy development",
    # compta / finance
    "accounts payable", "accounts receivable", "general ledger", "reconciliation", "budgeting",
    "financial reporting", "tax", "auditing", "quickbooks", "sap", "month-end close", "invoicing",
    "forecasting", "financial analysis", "gaap", "payroll",
    # vente
    "lead generation", "crm", "negotiation", "customer service", "cold calling", "account management",
    "salesforce", "sales", "prospecting", "merchandising", "market research", "upselling",
    # médias / communication
    "social media", "content creation", "seo", "photoshop", "copywriting", "adobe creative suite",
    "video editing", "graphic design", "google analytics", "email marketing", "premiere pro",
    "illustrator", "indesign", "wordpress", "public relations", "branding",
    # transverses
    "excel", "word", "powerpoint", "outlook", "microsoft office", "communication", "leadership",
]

_TERMS = sorted(set(SKILL_VOCAB) | set(SYNONYMS), key=len, reverse=True)


def draft_skills(text: str) -> list[str]:
    """Compétences du vocabulaire (ou de leurs synonymes) trouvées dans le texte, normalisées."""
    low = text.lower()
    found: set[str] = set()
    for term in _TERMS:
        if len(term) <= 2:  # évite « ap », « ar », « gl », « js » en plein texte
            continue
        if re.search(rf"(?<![\w+#]){re.escape(term)}(?![\w+#])", low):
            found.add(normalize_skill(term))
    return sorted(found)


_YEARS = re.compile(r"(\d{1,2})\s*\+?\s*(?:years|yrs|ans)", re.I)


def draft_years(text: str) -> float | None:
    """Brouillon : plus grand « N years/ans » rencontré (à vérifier à la main)."""
    vals = [int(m.group(1)) for m in _YEARS.finditer(text)]
    vals = [v for v in vals if 0 < v <= 45]
    return float(max(vals)) if vals else None
