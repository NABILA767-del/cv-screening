"""Outil suggere_formation : table de correspondance compétence manquante -> formation.
La table est illustrative : à remplacer par le catalogue de formation réel de l'entreprise."""
from __future__ import annotations

from .normalize import normalize_skill

TRAINING_MAP: dict[str, str] = {
    # IT
    "sql": "Formation « SQL pour l'analyse de données » (requêtes, jointures, agrégations)",
    "python": "Parcours « Python pour débutants » puis « Python pour la data »",
    "linux": "Formation « Administration Linux de base » (shell, droits, services)",
    "windows": "Formation « Administration Windows / poste de travail »",
    "networking": "Formation « Fondamentaux des réseaux » (TCP/IP, DNS, DHCP, VLAN)",
    "troubleshooting": "Atelier « Diagnostic et résolution d'incidents » (méthode ITIL)",
    "help desk": "Formation « Support utilisateurs et gestion des tickets »",
    "active directory": "Formation « Active Directory et gestion des identités »",
    "apache spark": "Formation « Apache Spark et PySpark »",
    "spark": "Formation « Apache Spark et PySpark »",
    "kafka": "Formation « Apache Kafka : producteurs, consommateurs et topics »",
    "airflow": "Formation « Apache Airflow et orchestration de workflows »",
    "power bi": "Formation « Power BI : modélisation et tableaux de bord »",
    "statistics": "Formation « Statistiques appliquées »",
    "hvac": "Formation « Maintenance des systèmes HVAC »",
    # RH
    "recruitment": "Formation « Techniques de recrutement et d'entretien structuré »",
    "onboarding": "Formation « Intégration des nouveaux collaborateurs »",
    "payroll": "Formation « Paie : bases et cadre légal »",
    "employee relations": "Formation « Relations sociales et gestion des conflits »",
    "hris": "Formation « Utilisation d'un SIRH (gestion des dossiers du personnel) »",
    "benefits": "Formation « Rémunération et avantages sociaux »",
    "compliance": "Formation « Conformité RH et droit du travail »",
    # compta / finance
    "accounts payable": "Formation « Comptabilité fournisseurs »",
    "accounts receivable": "Formation « Comptabilité clients et recouvrement »",
    "general ledger": "Formation « Grand livre et écritures comptables »",
    "reconciliation": "Formation « Rapprochements bancaires et de comptes »",
    "excel": "Formation « Excel : formules, tableaux croisés dynamiques »",
    "quickbooks": "Formation « Prise en main de QuickBooks »",
    "financial reporting": "Formation « Reporting financier et tableaux de bord »",
    # vente
    "lead generation": "Atelier « Génération de leads et prospection »",
    "crm": "Formation « Utiliser un CRM (pipeline, suivi client) »",
    "negotiation": "Formation « Techniques de négociation commerciale »",
    "customer service": "Formation « Relation client et gestion des réclamations »",
    "sales": "Formation « Fondamentaux de la vente »",
    "cold calling": "Atelier « Prospection téléphonique »",
    # médias / communication
    "social media": "Formation « Community management et réseaux sociaux »",
    "content creation": "Atelier « Création de contenu éditorial »",
    "seo": "Formation « Référencement naturel (SEO) »",
    "photoshop": "Formation « Retouche d'image avec Photoshop »",
    "copywriting": "Atelier « Rédaction publicitaire (copywriting) »",
    "google analytics": "Formation « Google Analytics : mesure d'audience »",
}

_DEFAULT = ("Aucune formation référencée pour « {skill} » : consulter le catalogue de formation "
            "interne ou une plateforme de cours en ligne.")


def lookup_training(skill: str) -> str:
    key = normalize_skill(skill)
    return TRAINING_MAP.get(key, _DEFAULT.format(skill=key or skill))

