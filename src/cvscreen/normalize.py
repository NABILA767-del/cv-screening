"""Normalisation des compétences : minuscules, ponctuation, synonymes simples."""
from __future__ import annotations

import re

# variante -> forme canonique
SYNONYMS: dict[str, str] = {
    # bureautique
    "ms excel": "excel", "microsoft excel": "excel", "ms-excel": "excel", "advanced excel": "excel",
    "ms word": "word", "microsoft word": "word",
    "ms powerpoint": "powerpoint", "microsoft powerpoint": "powerpoint", "power point": "powerpoint",
    "ms outlook": "outlook", "microsoft outlook": "outlook",
    "ms office": "microsoft office", "ms office suite": "microsoft office",
    "microsoft office suite": "microsoft office", "office suite": "microsoft office", "ms-office": "microsoft office",
    # développement / IT
    "js": "javascript", "py": "python", "c plus plus": "c++", "dot net": ".net", "dotnet": ".net",
    "mysql": "sql", "t-sql": "sql", "pl/sql": "sql", "sql server": "sql", "ms sql server": "sql",
    "microsoft sql server": "sql", "postgresql": "sql", "oracle sql": "sql",
    "ml": "machine learning", "network": "networking", "networks": "networking",
    "computer networking": "networking", "network administration": "networking",
    "tcp/ip": "networking", "trouble shooting": "troubleshooting", "trouble-shooting": "troubleshooting",
    "technical support": "help desk", "helpdesk": "help desk", "it support": "help desk",
    "ms windows": "windows", "windows server": "windows", "microsoft windows": "windows",
    "unix": "linux", "red hat": "linux", "ubuntu": "linux",
    # RH
    "hr": "human resources", "recruiting": "recruitment", "talent acquisition": "recruitment",
    "staffing": "recruitment", "new hire orientation": "onboarding", "employee onboarding": "onboarding",
    "payroll processing": "payroll", "employee relation": "employee relations",
    "hris systems": "hris", "hr information systems": "hris", "benefits administration": "benefits",
    # compta / finance
    "a/p": "accounts payable", "ap": "accounts payable", "a/r": "accounts receivable",
    "ar": "accounts receivable", "gl": "general ledger", "g/l": "general ledger",
    "bank reconciliation": "reconciliation", "account reconciliation": "reconciliation",
    "reconciliations": "reconciliation", "quick books": "quickbooks", "financial reports": "financial reporting",
    # vente
    "customer relationship management": "crm", "salesforce.com": "salesforce", "cold-calling": "cold calling",
    "customer relations": "customer service", "client service": "customer service",
    "lead gen": "lead generation", "negotiations": "negotiation", "business development": "sales",
    # communication / médias
    "search engine optimization": "seo", "social media marketing": "social media",
    "social networking": "social media", "adobe photoshop": "photoshop", "adobe illustrator": "illustrator",
    "adobe indesign": "indesign", "adobe premiere": "premiere pro", "copy writing": "copywriting",
    "content writing": "content creation", "content development": "content creation",
}

_CLEAN = re.compile(r"[^a-z0-9+#/.\- ]")
_SPACES = re.compile(r"\s+")


def normalize_skill(s: str) -> str:
    """minuscules, ponctuation retirée, synonymes remplacés (forme d'affichage canonique)."""
    s = (s or "").lower().replace("&", " and ")
    s = _CLEAN.sub(" ", s)
    s = _SPACES.sub(" ", s).strip(" .-/")
    return SYNONYMS.get(s, s)


def _stem(s: str) -> str:
    """Pluriel simple, pour COMPARER seulement (statistics ~ statistic) ; jamais pour afficher."""
    return s[:-1] if len(s) > 3 and s.endswith("s") and not s.endswith("ss") else s


def skill_key(s: str) -> str:
    """Clé de comparaison : forme normalisée + pluriel simple retiré."""
    return _stem(normalize_skill(s))


def skill_matches(required: str, candidate: str) -> bool:
    """Vrai si les clés sont égales, ou si la compétence requise apparaît comme mot entier dans la
    compétence du candidat (ex. « sql » dans « sql reporting »)."""
    r, c = skill_key(required), skill_key(candidate)
    if not r or not c:
        return False
    if r == c:
        return True
    return re.search(rf"(?<![\w+#]){re.escape(r)}s?(?![\w+#])", normalize_skill(candidate)) is not None
