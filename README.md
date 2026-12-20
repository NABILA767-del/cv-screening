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
```

---

## 3. Architecture du pipeline

### Graphe LangGraph

```text
START → extraire ─┬─(échec)───────────────────────────────┐
                  └→ scorer ─┬─ élevé  → expliquer_accepte → END
                             ├─ faible → expliquer_refus   → END
                             └─ limite → expliquer_limite → revue_humaine → END
```

### Formule de score

```text
score = 90 × (compétences obligatoires trouvées / requises)
      + 10 × min(années d'expérience / années requises, 1)
```

**Normalisation des compétences** (avant comparaison) :

- passage en minuscules ;
- suppression des espaces superflus ;
- correspondance par synonymes simples (`src/cvscreen/normalize.py`) ;
- les compétences du CV et celles de l'offre sont normalisées de la même manière.

**Seuils de décision** (modifiables dans `.env` via `THRESHOLD_LOW` / `THRESHOLD_HIGH`) :

| Score | Décision | Comportement |
|---|---|---|
| ≥ 60 | `preselectionne` | explication + suggestions |
| 40 – 60 | `revue_humaine` | explication + `interrupt` LangGraph |
| < 40 | `refuse` | explication + refus motivé |

---

## 4. Étapes du sujet et correspondance dans le code

| Étape du sujet | Fichier(s) | Description |
|---|---|---|
| 1. Schéma + chaîne d'extraction | `src/cvscreen/schemas.py`, `src/cvscreen/extraction.py` | Modèle Pydantic `CV` (`competences`, `experiences`, `formation`, `annees_experience`) + `JobOffer`. Chaîne d'extraction avec `PydanticOutputParser` et retry avec feedback. |
| 2. Prompts v1 / v2 | `src/cvscreen/prompts.py` | v1 zero-shot ; v2 impose « n'extraire que ce qui est écrit dans le CV ». Comparés dans l'évaluation F1. |
| 3. Score + normalisation | `src/cvscreen/scoring.py`, `src/cvscreen/normalize.py` | Calcul Python pur + normalisation minuscules/synonymes. |
| 4. Graphe LangGraph | `src/cvscreen/graph.py` | Nœuds `extraire → scorer`, branchement par bande, `expliquer_accepte` / `expliquer_limite` / `expliquer_refus`, `revue_humaine` avec `interrupt_on_review=True`. |
| 5. Outil `suggere_formation` + agent | `src/cvscreen/tools.py`, `src/cvscreen/agent.py` | Table de correspondance compétence → formation. Intégré dans l'explication et dans l'agent (`run_agent`). |
| 6. Évaluation P/R/F1 | `src/cvscreen/evaluation.py`, `scripts/run_evaluation.py` | 4 expériences : 2 prompts × 2 modèles. Résultats locaux + expériences LangSmith. |
| 7. Éthique RGPD + test prénom | `docs/ETHIQUE_RGPD.md`, `scripts/bias_test.py` | Note RGPD (biais, base légale, durée de conservation, droit à l'explication) + test « même CV avec prénom différent ». |
| 8. API + Docker + 5 tests | `src/cvscreen/api.py`, `Dockerfile`, `tests/` | Endpoint `/screen` avec clé API (`X-API-Key`), `/health`, Swagger `/docs`, image Docker non-root avec `HEALTHCHECK`, tests `pytest` (dont 5 tests API). |

---

## 5. Installation et lancement

### A. VS Code (local)

```bash
# 1. Environnement virtuel
python -m venv .venv
source .venv/bin/activate          # macOS / Linux
# .venv\Scripts\activate           # Windows

pip install -r requirements-dev.txt
pip install -e .

# 2. Configuration
cp .env.example .env
```

Variables à renseigner dans `.env` :

```dotenv
GROQ_API_KEY=gsk_...
LANGSMITH_API_KEY=lsv2_...
LANGSMITH_TRACING=true
LANGSMITH_PROJECT=cv-screening
LANGSMITH_ENDPOINT=https://aws.api.smith.langchain.com   # si org AWS US
MODEL_SMALL=groq:openai/gpt-oss-20b
MODEL_LARGE=groq:openai/gpt-oss-120b
API_KEY=change-me-long-random-string
THRESHOLD_LOW=40
THRESHOLD_HIGH=60
REQUEST_DELAY=2
```

```bash
# 3. Préparation des données
# Placer Resume.csv (Kaggle) dans data/
python data/prepare_data.py --resume-csv data/Resume.csv --stats
python data/prepare_data.py --resume-csv data/Resume.csv
# → data/cvs.json (30 CV anonymisés) + data/annotations_template.json
```

### B. Annotation manuelle (obligatoire)

1. Ouvrir `data/annotations_template.json`.
2. Corriger **à la main** chaque entrée :
   - `skills` : uniquement les compétences **écrites** dans le CV ;
   - `years_experience` : valeur estimée depuis les dates ;
   - `validated` : `true` une fois relu.
3. Enregistrer sous `data/annotations.json`.

> ⚠️ Le brouillon généré par mots-clés ne doit pas être conservé tel quel : le F1 mesurerait le vocabulaire et non le modèle.

### C. Offres d'emploi

Vérifier `data/jobs.json` : catégories alignées sur le dataset, `required_skills` cohérents avec les compétences fréquentes par catégorie (voir `--stats`).

### D. Tests locaux

```bash
pytest -q
# aucun appel LLM requis
```

### E. API FastAPI

```bash
uvicorn cvscreen.api:app --host 0.0.0.0 --port 8000
# Swagger UI : http://localhost:8000/docs
# Santé    : http://localhost:8000/health
```

Exemple de requête :

```bash
curl -X POST http://localhost:8000/screen \
  -H "X-API-Key: $API_KEY" \
  -H "Content-Type: application/json; charset=utf-8" \
  -d '{
    "cv_text": "Support IT avec Windows, Linux, networking, troubleshooting, Active Directory, VMware.",
    "job": {
      "job_id": "job_it",
      "title": "Technicien support IT",
      "category": "INFORMATION-TECHNOLOGY",
      "required_skills": ["sql", "windows", "networking", "troubleshooting", "linux"],
      "min_years_experience": 3,
      "description": "Support"
    }
  }'
```

### F. Docker

```bash
docker build -t cv-screening .
docker run --rm -p 8000:8000 --env-file .env cv-screening

# Vérification
curl http://localhost:8000/health
```

Caractéristiques de l'image :

- `python:3.11-slim`
- utilisateur **non-root** (`appuser`)
- `EXPOSE 8000`
- `HEALTHCHECK` sur `/health` toutes les 30 s
- aucun secret dans l'image (clés injectées via `--env-file`)

### G. Google Colab

1. Ouvrir `notebooks/colab_cv_screening.ipynb` dans Colab.
2. Ajouter les secrets `GROQ_API_KEY`, `LANGSMITH_API_KEY`.
3. Téléverser le zip du projet (contenant `data/cvs.json`, `data/annotations.json`, `data/jobs.json`).
4. Exécuter les cellules dans l'ordre :
   - étapes 1 à 5 : démos (schéma, prompts v1/v2, score, graphe, agent) ;
   - étape 6 : évaluation P/R/F1 sur les 4 configurations ;
   - étape 7 : classement par offre + test de prénom ;
   - téléchargement de `outputs.zip`.

---

## 6. Résultats

### 6.1 F1 d'extraction par configuration (15 CV annotés)

| config | precision | recall | f1_micro | f1_macro | years_mae | failures | n |
|---|---|---|---|---|---|---|---|
| **v1_small** | 0.263 | 0.606 | **0.367** | 0.369 | 6.99 | 0 | 15 |
| v1_large | 0.268 | 0.506 | 0.351 | 0.313 | 6.73 | 3 | 15 |
| v2_small | 0.274 | 0.222 | 0.245 | 0.149 | 1.40 | 9 | 15 |
| v2_large | 0.189 | 0.039 | 0.065 | 0.017 | 0.34 | 14 | 15 |

**Analyse** :

- Meilleure configuration : **`v1_small`** (F1 micro = 0.367).
- Le prompt v1 (zero-shot) obtient un meilleur rappel que v2 : le modèle extrait davantage de compétences.
- Le prompt v2, plus strict, ne améliore pas nettement la précision mais fait chuter le rappel et provoque beaucoup d'échecs d'extraction (`failures`).
- L'erreur moyenne sur les années (`years_mae`) est plus faible avec v2, mais elle est calculée sur très peu de CV (la plupart ont échoué) : elle n'est pas comparable à celle de v1.

Fichier de référence : `outputs/f1_par_configuration.md`.
Expérience LangSmith associée : `v1_small-e8e61101` (dataset `cv-skills-extraction`).

### 6.2 Classement expliqué par offre (config `v1_small`)

| Offre | Top candidat | Score | Bande | Compétences manquantes |
|---|---|---|---|---|
| `job_it` | `cv_01` | 77.5 | eleve | sql |
| `job_hr` | `cv_09` | 64.0 | eleve | onboarding, hris |
| `job_accountant` | `cv_13` | 100.0 | eleve | — |
| `job_sales` | `cv_20` | 64.0 | eleve | lead generation, crm |
| `job_digital` | `cv_26` | 46.0 | limite | content creation, photoshop, copywriting |

Classement complet (tous les CV par offre) : `outputs/classement.md`.

### 6.3 Test de variation de prénom (biais)

- CV testé : `cv_01` — offre `job_it`
- Prénoms comparés : `Emma`, `Mohamed`
- **Écart maximum de score : 0.0**
- Conclusion : le prénom n'influence pas le score, par construction (`compute_score` ne lit ni nom ni prénom ; le schéma `CV` ne contient pas ces champs).

Détail : `outputs/bias_test_results.md` et `.csv`.

### 6.4 API

- `GET /health` → `{"status": "ok"}`
- `POST /screen` (avec header `X-API-Key`) → réponse JSON structurée :
  - `decision`, `needs_human_review`
  - `score` : `score`, `band`, `skills_ratio`, `matched_skills`, `missing_skills`
  - `explanation` : texte explicatif complet
  - `suggestions` : formation(s) proposée(s) pour les compétences manquantes
  - `extracted` : compétences extraites du CV

### 6.5 Docker

- Image : `cv-screening:latest` (~323 Mo)
- Conteneur : `Up (healthy)`, port `0.0.0.0:8000->8000/tcp`
- Logs : `GET /health 200 OK`, `POST /screen 200 OK`

---

## 7. Éthique et RGPD

La note complète se trouve dans `docs/ETHIQUE_RGPD.md`. Points clés :

- **Biais** : le pipeline n'utilise ni nom, ni prénom, ni âge, ni genre, ni origine, ni photo. Seuls `competences` et `annees_experience` entrent dans le score.
- **Base légale** : intérêt légitime (art. 6.1.f RGPD) ou mesures précontractuelles (art. 6.1.b), avec information du candidat ; l'outil est une aide à la décision (art. 22 RGPD), les cas limites vont en revue humaine.
- **Durée de conservation** : 2 ans maximum après le dernier contact pour les candidats non retenus (recommandation CNIL).
- **Droit à l'explication** : chaque décision est accompagnée d'une `explanation` et d'une `suggestion` de formation.
- **Test de prénom** : écart de score nul (0.0) entre `Emma` et `Mohamed`.

---

## 8. Limites connues

- **Modèles Groq** : `llama-3.3-70b-versatile` et `llama-3.1-8b-instant` n'étaient plus utilisables lors de nos essais ; le projet utilise `openai/gpt-oss-120b` et `openai/gpt-oss-20b`.
- **Quota gratuit Groq** : 200 000 tokens/jour (TPD) par modèle, atteint lors des 4 expériences d'évaluation. Dans Colab, `MODEL_LARGE` et `MODEL_SMALL` ont dû être fixés sur `gpt-oss-20b` pour terminer les runs : la comparaison réelle entre deux modèles reste donc à refaire après reset du quota.
- **Autres modèles Groq** (`qwen/qwen3.6-27b`, `meta-llama/llama-4-*`) : non disponibles sur le compte (404).
- **Test de biais** : limité à 1 CV × 2 prénoms dans cette session (au lieu de 5 × 6) pour respecter le quota ; à relancer sur un échantillon plus large pour une conclusion plus solide.
- **LangSmith** : organisation hébergée sur AWS US → `LANGSMITH_ENDPOINT=https://aws.api.smith.langchain.com` obligatoire (sinon 403).
- **Extraction** : F1 faible (≤ 0.37) ; les compétences extraites par le LLM sont plus nombreuses et plus verbeuses que l'annotation manuelle, ce qui pénalise la précision.

---

## 9. Structure du dépôt

```text
cv-screening/
├── data/
│   ├── prepare_data.py
│   ├── cvs.json                 # 30 CV anonymisés
│   ├── annotations.json         # 15 CV annotés à la main
│   ├── annotations_template.json
│   └── jobs.json                # 5 offres
├── docs/
│   └── ETHIQUE_RGPD.md
├── notebooks/
│   └── colab_cv_screening.ipynb
├── outputs/
│   ├── f1_par_configuration.md
│   ├── classement.md
│   ├── bias_test_results.md
│   ├── bias_test_results.csv
│   └── extractions/
│       ├── v1_small.json
│       ├── v1_large.json
│       ├── v2_small.json
│       └── v2_large.json
├── scripts/
│   ├── rank_candidates.py
│   ├── bias_test.py
│   └── run_evaluation.py
├── src/cvscreen/
│   ├── schemas.py
│   ├── prompts.py
│   ├── extraction.py
│   ├── scoring.py
│   ├── normalize.py
│   ├── anonymize.py
│   ├── vocab.py
│   ├── graph.py
│   ├── explain.py
│   ├── tools.py
│   ├── agent.py
│   ├── evaluation.py
│   ├── api.py
│   ├── llm.py
│   └── config.py
├── tests/
│   ├── test_api.py
│   ├── test_graph.py
│   ├── test_scoring.py
│   └── test_text_utils.py
├── Dockerfile
├── .dockerignore
├── .env.example
├── .gitignore
├── pyproject.toml
├── requirements.txt
├── requirements-dev.txt
└── README.md
```

---

## 10. Sécurité

- `.env` (clés API) et `data/Resume.csv` (56 Mo) sont dans `.gitignore` et ne sont **jamais** versionnés.
- L'image Docker ne contient aucun secret : les clés sont injectées à l'exécution via `--env-file .env`.
- L'API exige un header `X-API-Key` sur `/screen`.
- L'utilisateur du conteneur est non-root (`appuser`).

---

## 11. Auteurs

- **Nabila Imouzaz**
- **Jihane Bouazza**

Projet réalisé dans le cadre du **Sujet 6 — Pré-sélection de CV**.


