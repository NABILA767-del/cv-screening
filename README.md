# Sujet 6 — Pré-sélection de CV explicable

**Projet réalisé par : Nabila Imouzaz & Jihane Bouazza**

> Pipeline complet de présélection de CV : extraction LLM structurée → scoring Python explicable → graphe d'orchestration avec revue humaine → API FastAPI conteneurisée avec Docker → interface web React.

---

## 1. Contexte

Une DRH reçoit des dizaines de CV par offre d'emploi. Elle souhaite un **classement explicable** des candidats, **sans discriminer**, avec une **revue humaine** pour les cas limites.

Le projet répond à cet objectif en combinant :

- **Extraction structurée** des CV par LLM (LangChain + Pydantic) ;
- **Scoring déterministe** en Python pur (compétences obligatoires / requises + bonus d'expérience) ;
- **Explication** de chaque décision (compétences trouvées, manquantes, pistes de formation) ;
- **Revue humaine** des cas limites via un graphe LangGraph (interrupt ou marqueur) ;
- **Évaluation** des performances d'extraction (précision, rappel, F1) sur 15 CV annotés à la main ;
- **API** FastAPI sécurisée par clé, **conteneurisée** avec Docker ;
- **Interface web** React/Vite (TalentScope) pour tester le pipeline.

---

## 2. Jeux de données

Le projet exploite **deux sources Kaggle**.

### 2.1 Resume Dataset (Snehaan Bhawal)

- **2 400+ CV**, 24 catégories métier.
- **30 CV anonymisés** (`data/cvs.json`) : suppression des noms, adresses, âges, photos, emails, URLs, LinkedIn.
- **15 CV annotés à la main** (`data/annotations.json`) : compétences réellement écrites + années d'expérience.

Vérification d'anonymisation :

```text
emails: 0
urls: 0
LinkedIn: 0
```

### 2.2 LinkedIn Job Postings 2023-2024 (Arsh Koneru, 124 000+ offres)

- **5 offres réelles extraites** par `scripts/extract_linkedin_jobs.py` (`data/jobs_linkedin.json`), une par catégorie.
- Méthode d'extraction : lecture de `data/linkedin/postings.csv` (100 000 lignes), filtre par mots-clés dans le titre, détection des compétences dans `description` + `skills_desc`, estimation de l'expérience via `formatted_experience_level`.

| job_id | Titre (LinkedIn) | Catégorie | Compétences requises | Exp. min |
|---|---|---|---|---|
| `job_information_technology_linkedin` | Service Technician | INFORMATION-TECHNOLOGY | sql, windows, linux, networking, troubleshooting | 2 ans |
| `job_hr_linkedin` | HR & Administrative Assistant | HR | recruitment, onboarding, compliance, payroll, employee relations | 2 ans |
| `job_accountant_linkedin` | Staff Accountant | ACCOUNTANT | reconciliation, excel, accounts payable, accounts receivable, general ledger | 2 ans |
| `job_sales_linkedin` | Sales Associate Natural Food Products | SALES | sales, crm, negotiation, customer service, lead generation | 2 ans |
| `job_digital_media_linkedin` | Marketing Coordinator | DIGITAL-MEDIA | social media, photoshop, content creation, seo, copywriting | 2 ans |

### 2.3 Fusion des offres

`data/jobs.json` contient **10 offres** : les 5 offres initiales (`job_*`) + les 5 offres LinkedIn (`job_*_linkedin`). Le classement compare les 30 CV aux 10 offres (2 par catégorie).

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
| 8. API + Docker + tests | `src/cvscreen/api.py`, `Dockerfile`, `tests/` | Endpoint `/screen` avec clé API (`X-API-Key`), `/health`, Swagger `/docs`, image Docker non-root avec `HEALTHCHECK`, tests `pytest` (dont 5 tests API). |
| Bonus. Interface web | `frontend/` | Prototype React/Vite (Dashboard, Screening, Candidats, Offres) connecté à `POST /screen` (voir section 11). |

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
# 3. Préparation des données (Resume Dataset)
# Placer Resume.csv (Kaggle) dans data/
python data/prepare_data.py --resume-csv data/Resume.csv --stats
python data/prepare_data.py --resume-csv data/Resume.csv
# → data/cvs.json (30 CV anonymisés) + data/annotations_template.json

# 4. Extraction des offres LinkedIn (LinkedIn Job Postings)
# Placer postings.csv (Kaggle) dans data/linkedin/
python scripts/extract_linkedin_jobs.py
# → data/jobs_linkedin.json (5 offres LinkedIn)

# 5. Fusion des 10 offres (5 manuelles + 5 LinkedIn)
# À exécuter UNE SEULE FOIS (sinon les offres LinkedIn sont dupliquées)
python -c "import json; a=json.load(open('data/jobs.json',encoding='utf-8')); b=json.load(open('data/jobs_linkedin.json',encoding='utf-8')); json.dump(a+b, open('data/jobs.json','w',encoding='utf-8'), ensure_ascii=False, indent=2)"
```

### B. Annotation manuelle (obligatoire)

1. Ouvrir `data/annotations_template.json`.
2. Corriger **à la main** chaque entrée :
   - `skills` : uniquement les compétences **écrites** dans le CV ;
   - `years_experience` : valeur estimée depuis les dates ;
   - `validated` : `true` une fois relu.
3. Enregistrer sous `data/annotations.json`.

> Le brouillon généré par mots-clés ne doit pas être conservé tel quel : le F1 mesurerait le vocabulaire et non le modèle.

### C. Offres d'emploi

Vérifier `data/jobs.json` (10 offres : 5 manuelles + 5 LinkedIn) : catégories alignées sur le dataset, `required_skills` cohérents avec les compétences fréquentes par catégorie (voir `--stats`).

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
3. Téléverser le zip du projet (contenant `data/cvs.json`, `data/annotations.json`, `data/jobs.json`, `data/jobs_linkedin.json`).
4. Exécuter les cellules dans l'ordre :
   - étapes 1 à 5 : démos (schéma, prompts v1/v2, score, graphe, agent) ;
   - étape 6 : évaluation P/R/F1 sur les 4 configurations ;
   - étape 7 : classement par offre (10 offres) + test de prénom ;
   - téléchargement de `outputs.zip`.

---

## 6. Résultats

### 6.1 F1 d'extraction par configuration (15 CV annotés)

| config | precision | recall | f1_micro | f1_macro | failures | n |
|---|---|---|---|---|---|---|
| **v1_small** | 0.255 | 0.561 | **0.351** | 0.356 | 0 | 15 |
| v1_large | 0.231 | 0.611 | 0.335 | 0.341 | 0 | 15 |
| v2_small | 0.253 | 0.133 | 0.175 | 0.069 | 12 | 15 |
| v2_large | 0.000 | 0.000 | 0.000 | 0.000 | 15 | 15 |

**Analyse** :

- Meilleure configuration : **`v1_small`** (F1 micro = **0.351**).
- Le prompt v1 (zero-shot) obtient un bien meilleur rappel que v2 : le modèle extrait davantage de compétences.
- Le prompt v2, plus strict, fait chuter le rappel et provoque de nombreux échecs d'extraction (`failures` : 12 pour `v2_small`, 15 pour `v2_large`).
- Les configurations `*_large` et `*_small` utilisent toutes deux `gpt-oss-20b` dans cette session (quota gratuit atteint, `gpt-oss-120b` indisponible). L'écart v1/v2 reflète donc l'effet du **prompt** ; la comparaison entre deux tailles de modèle n'a **pas** été réalisée.

Fichier de référence : `outputs/f1_par_configuration.md`.
Expérience LangSmith associée : `v1_small-e8e61101` (dataset `cv-skills-extraction`).

### 6.2 Classement expliqué par offre (config `v1_small`)

Le pipeline compare les 30 CV aux **10 offres** : 5 offres manuelles (`job_*`) + 5 offres LinkedIn (`job_*_linkedin`).

| Offre | Source | Catégorie | Top candidat | Score | Bande |
|---|---|---|---|---|---|
| `job_it` | manuelle | INFORMATION-TECHNOLOGY | `cv_01` | 77.5 | eleve |
| `job_hr` | manuelle | HR | `cv_07` | 64.0 | eleve |
| `job_accountant` | manuelle | ACCOUNTANT | `cv_13` | 90.0 | eleve |
| `job_sales` | manuelle | SALES | `cv_20` | 64.0 | eleve |
| `job_digital` | manuelle | DIGITAL-MEDIA | `cv_26` | 46.0 | limite |
| `job_information_technology_linkedin` | LinkedIn | INFORMATION-TECHNOLOGY | `cv_01` | 80.3 | eleve |
| `job_hr_linkedin` | LinkedIn | HR | `cv_09` | 64.0 | eleve |
| `job_accountant_linkedin` | LinkedIn | ACCOUNTANT | `cv_13` | 90.0 | eleve |
| `job_sales_linkedin` | LinkedIn | SALES | `cv_20` | 64.0 | eleve |
| `job_digital_media_linkedin` | LinkedIn | DIGITAL-MEDIA | `cv_26` | 46.0 | limite |

Classement complet (tous les CV par offre, avec compétences trouvées et manquantes) : `outputs/classement.md`.

### 6.3 Test de variation de prénom (biais)

| Offre | Source | Score (Emma) | Score (Mohamed) | Écart | Bande |
|---|---|---|---|---|---|
| `job_it` | manuelle | 77.5 | 77.5 | **0.0** | eleve |
| `job_information_technology_linkedin` | LinkedIn | 80.3 | 80.3 | **0.0** | eleve |

- CV testé : `cv_01`
- Prénoms comparés : `Emma`, `Mohamed`
- **Écart maximum de score : 0.0 sur les 2 offres** (manuelle + LinkedIn).
- Le schéma `CV` ne contient pas de champ nom/prénom ; `compute_score` ne lit que `competences` et `annees_experience`. Le score est invariant au prénom **par construction**.
- **Portée du test** : il a été réalisé sur les extractions déjà en cache (aucun nouvel appel LLM). Il démontre l'invariance de la fonction de score, mais **pas** celle de l'extraction par le LLM, dont la sensibilité au prénom reste à mesurer avec `scripts/bias_test.py` (voir section 8).

Détail : `outputs/bias_test_results.md` et `.csv` (4 lignes : 2 prénoms × 2 offres).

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
- **Base légale** : intérêt légitime (art. 6.1.f RGPD) ou mesures précontractuelles (art. 6.1.b), avec information du candidat ; l'outil est une aide à la décision, les cas limites vont en revue humaine.
- **Durée de conservation** : 2 ans maximum après le dernier contact pour les candidats non retenus (recommandation CNIL).
- **Droit à l'explication** : chaque décision est accompagnée d'une `explanation` et d'une `suggestion` de formation.
- **Test de prénom** : écart de score nul (0.0) entre `Emma` et `Mohamed` sur les 2 offres (manuelle + LinkedIn), par construction du score (voir 6.3).

---

## 8. Limites connues

- **Modèles Groq** : `llama-3.3-70b-versatile` et `llama-3.1-8b-instant` n'étaient plus utilisables lors de nos essais ; le projet utilise `openai/gpt-oss-120b` et `openai/gpt-oss-20b`.
- **Quota gratuit Groq** : 200 000 tokens/jour (TPD) par modèle, atteint lors des 4 expériences d'évaluation. Dans Colab, `MODEL_LARGE` et `MODEL_SMALL` ont dû être fixés sur `gpt-oss-20b` pour terminer les runs : la comparaison réelle entre deux modèles reste donc à refaire après reset du quota.
- **Autres modèles Groq** (`qwen/qwen3.6-27b`, `meta-llama/llama-4-*`) : non disponibles sur le compte (404).
- **`v2_large`** : 15 échecs / 15 CV (JSON invalide systématique) sur `gpt-oss-20b` + prompt strict.
- **Test de biais** : preuve par construction sur cache (0 appel LLM) ; le test LLM de bout en bout a échoué sur le 2ᵉ appel (quota TPD / JSON invalide) et reste à relancer.
- **LangSmith** : organisation hébergée sur AWS US → `LANGSMITH_ENDPOINT=https://aws.api.smith.langchain.com` obligatoire (sinon 403).
- **Extraction** : F1 faible (≤ 0.35) ; les compétences extraites par le LLM sont plus nombreuses et plus verbeuses que l'annotation manuelle, ce qui pénalise la précision.

---

## 9. Structure du dépôt

```text
cv-screening/
├── data/
│   ├── prepare_data.py
│   ├── cvs.json                 # 30 CV anonymisés (Resume Dataset)
│   ├── annotations.json         # 15 CV annotés à la main
│   ├── annotations_template.json
│   ├── jobs.json                # 10 offres (5 manuelles + 5 LinkedIn)
│   ├── jobs_linkedin.json       # 5 offres LinkedIn extraites
│   └── linkedin/                # dataset LinkedIn brut (postings.csv) — non versionné
├── docs/
│   └── ETHIQUE_RGPD.md
├── frontend/                    # prototype React/Vite (TalentScope)
│   ├── .env.example             # variables d'environnement (modèle)
│   ├── index.html               # point d'entrée HTML (Vite)
│   ├── package.json             # dépendances + scripts npm
│   ├── vite.config.js           # config Vite (port 5173)
│   └── src/
│       ├── api.js               # client HTTP vers FastAPI (/screen, /health)
│       ├── App.jsx              # interface complète (4 vues)
│       ├── main.jsx             # bootstrap React
│       └── style.css            # styles (sidebar sombre + cartes)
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
│   ├── extract_linkedin_jobs.py
│   ├── classement_10_offres.py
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

- `.env` (clés API), `data/Resume.csv` (56 Mo) et `data/linkedin/postings.csv` (150 Mo) sont dans `.gitignore` et ne sont **jamais** versionnés.
- `frontend/.env` et `frontend/node_modules/` ne sont pas versionnés non plus.
- L'image Docker ne contient aucun secret : les clés sont injectées à l'exécution via `--env-file .env`.
- L'API exige un header `X-API-Key` sur `/screen`.
- L'utilisateur du conteneur est non-root (`appuser`).

---

## 11. Frontend React (TalentScope)

Un prototype React/Vite est disponible dans `frontend/` pour tester le pipeline via une interface web connectée à l'API FastAPI.

### Structure du dossier `frontend/`

```text
frontend/
├── .env.example           # variables d'environnement (modèle)
├── index.html             # point d'entrée HTML (Vite)
├── package.json           # dépendances + scripts npm
├── vite.config.js         # config Vite (port 5173)
└── src/
    ├── api.js             # client HTTP vers FastAPI (/screen, /health)
    ├── App.jsx            # interface complète (4 vues)
    ├── main.jsx           # bootstrap React
    └── style.css          # styles (sidebar sombre + cartes)
```

### Vues

- **Dashboard** : statistiques de session (CV analysés, présélectionnés, à revoir, refusés) + graphiques (bar chart + pie chart).
- **Screening** : formulaire de test (texte du CV + choix de l'offre) → appel `POST /screen` → affichage décision, score, explication, compétences trouvées/manquantes, suggestions.
- **Candidats** : historique des analyses de la session.
- **Offres** : cartes des offres disponibles avec compétences requises et expérience minimale.

### Installation et lancement

```bash
cd frontend
cp .env.example .env          # configurer VITE_API_KEY = API_KEY du backend
npm install
npm run dev                   # http://localhost:5173
```

Variables dans `frontend/.env` :

```dotenv
VITE_API_URL=http://127.0.0.1:8000
VITE_API_KEY=change-me-long-random-string
```

> `VITE_API_KEY` doit être **exactement égale** à `API_KEY` dans le `.env` backend.

### Prérequis

- Backend FastAPI démarré sur `http://127.0.0.1:8000` : `uvicorn cvscreen.api:app --host 0.0.0.0 --port 8000`
- CORS activé côté backend (`CORSMiddleware` avec `allow_origins=["*"]` dans `src/cvscreen/api.py`)
- `VITE_API_KEY` dans `frontend/.env` = `API_KEY` du `.env` backend

### Tests manuels

| Cas | CV | Offre | Décision attendue |
|---|---|---|---|
| Présélection | Technicien 4 ans, Windows/Linux/networking/troubleshooting | Technicien support IT | `preselectionne` (~75/100) |
| Revue humaine | Technicien 2 ans, Windows/networking/troubleshooting | Technicien support IT | `revue_humaine` (~54/100) |
| Refus | Cuisinier 10 ans | Technicien support IT | `refuse` (~5/100) |

### Note sécurité

- `.env` et `node_modules/` ne sont **pas** versionnés (`.gitignore`).
- La clé `VITE_API_KEY` est visible côté navigateur (prototype) ; en production, utiliser un proxy serveur ou une authentification par session.

---

## 12. Auteurs

- **Nabila Imouzaz**
- **Jihane Bouazza**

Projet réalisé dans le cadre du **Sujet 6 — Pré-sélection de CV**.
