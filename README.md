
# Sujet 6 — Pré-sélection de CV explicable

**Projet réalisé par : Nabila Imouzaz & Jihane Bouazza**

> Pipeline complet de présélection de CV : extraction LLM structurée → scoring Python explicable → graphe d'orchestration avec revue humaine → API FastAPI conteneurisée avec Docker.

---

## 1. Contexte

Une DRH reçoit des dizaines de CV par offre d'emploi. Elle souhaite un **classement explicable** des candidats, **sans discriminer**, avec une **revue humaine** pour les cas limites.

Le projet répond à cet objectif en combinant :

- **Extraction structurée** des CV par LLM (LangChain + Pydantic) ;
- **Scoring déterministe** en Python pur (compétences obligatoires / requises + bonus d'expérience) ;
- **Explication** de chaque décision (compétences trouvées, manquantes, pistes de formation) ;
- **Revue humaine** des cas limites via un graphe LangGraph (interrupt ou marqueur) ;
- **Évaluation** des performances d'extraction (précision, rappel, F1) sur 15 CV annotés à la main ;
- **API** FastAPI sécurisée par clé, **conteneurisée** avec Docker.

---

## 2. Jeu de données

### Source

- **Resume Dataset** (Kaggle, Snehaan Bhawal) — 2 400+ CV, 24 catégories métier.
- 5 offres d'emploi écrites pour le projet (`data/jobs.json`), couvrant 5 catégories :

| Catégorie | Offre |
|---|---|
| `INFORMATION-TECHNOLOGY` | Technicien / Ingénieur support IT |
| `HR` | Chargé(e) de ressources humaines |
| `ACCOUNTANT` | Comptable |
| `SALES` | Commercial / Business developer |
| `DIGITAL-MEDIA` | Chargé(e) de communication digitale |

### Volume et anonymisation

- **30 CV anonymisés** (`data/cvs.json`) : suppression des noms, adresses, âges, photos, emails, URLs, LinkedIn.
- **15 CV annotés à la main** (`data/annotations.json`) : compétences réellement écrites + années d'expérience.
- **5 offres** (`data/jobs.json`) : compétences obligatoires (`required_skills`) + expérience minimale.

Vérification d'anonymisation :

```text
emails: 0
urls: 0
LinkedIn: 0




