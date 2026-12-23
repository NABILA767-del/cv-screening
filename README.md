Sujet 6 — Pré-sélection de CV explicable

Projet réalisé par : Nabila Imouzaz & Jihane Bouazza

Pipeline complet de présélection de CV : extraction LLM structurée → scoring Python explicable → graphe d’orchestration avec revue humaine → API FastAPI conteneurisée avec Docker → interface web React.

⸻

1. Contexte

Une DRH reçoit des dizaines de CV par offre d’emploi. Elle souhaite un classement explicable des candidats, sans discriminer, avec une revue humaine pour les cas limites.

Le projet répond à cet objectif en combinant :

* Extraction structurée des CV par LLM (LangChain + Pydantic) ;
* Scoring déterministe en Python pur (compétences obligatoires / requises + bonus d’expérience) ;
* Explication de chaque décision (compétences trouvées, manquantes, pistes de formation) ;
* Revue humaine des cas limites via un graphe LangGraph (interrupt ou marqueur) ;
* Évaluation des performances d’extraction (précision, rappel, F1) sur 15 CV annotés à la main ;
* API FastAPI sécurisée par clé, conteneurisée avec Docker ;
* Interface web React/Vite (TalentScope) pour tester le pipeline.

⸻

2. Jeux de données

Le projet exploite deux sources Kaggle.

2.1 Resume Dataset (Snehaan Bhawal)

* 2 400+ CV, 24 catégories métier.
* 30 CV anonymisés (data/cvs.json) : suppression des noms, adresses, âges, photos, emails, URLs, LinkedIn.
* 15 CV annotés à la main (data/annotations.json) : compétences réellement écrites + années d’expérience.

Vérification d’anonymisation :

emails: 0
urls: 0
LinkedIn: 0

2.2 LinkedIn Job Postings 2023-2024 (Arsh Koneru, 124 000+ offres)

* 5 offres réelles extraites par scripts/extract_linkedin_jobs.py (data/jobs_linkedin.json), une par catégorie.
* Méthode d’extraction : lecture de data/linkedin/postings.csv (100 000 lignes), filtre par mots-clés dans le titre, détection des compétences dans description + skills_desc, estimation de l’expérience via formatted_experience_level.

job_id	Titre (LinkedIn)	Catégorie	Compétences requises	Exp. min
job_information_technology_linkedin	Service Technician	INFORMATION-TECHNOLOGY	sql, windows, linux, networking, troubleshooting	2 ans
job_hr_linkedin	HR & Administrative Assistant	HR	recruitment, onboarding, compliance, payroll, employee relations	2 ans
job_accountant_linkedin	Staff Accountant	ACCOUNTANT	reconciliation, excel, accounts payable, accounts receivable, general ledger	2 ans
job_sales_linkedin	Sales Associate Natural Food Products	SALES	sales, crm, negotiation, customer service, lead generation	2 ans
job_digital_media_linkedin	Marketing Coordinator	DIGITAL-MEDIA	social media, photoshop, content creation, seo, copywriting	2 ans

2.3 Fusion des offres

data/jobs.json contient 10 offres : les 5 offres initiales (job_*) + les 5 offres LinkedIn (job_*_linkedin). Le classement compare les 30 CV aux 10 offres (2 par catégorie).

⸻

3. Architecture du pipeline

Graphe LangGraph

START → extraire ─┬─(échec)───────────────────────────────┐
                  └→ scorer ─┬─ élevé  → expliquer_accepte → END
                             ├─ faible → expliquer_refus   → END
                             └─ limite → expliquer_limite → revue_humaine → END

Formule de score

score = 90 × (compétences obligatoires trouvées / requises)
      + 10 × min(années d'expérience / années requises, 1)

Normalisation des compétences (avant comparaison) :

* passage en minuscules ;
* suppression des espaces superflus ;
* correspondance par synonymes simples (src/cvscreen/normalize.py) ;
* les compétences du CV et celles de l’offre sont normalisées de la même manière.

Seuils de décision (modifiables dans .env via THRESHOLD_LOW / THRESHOLD_HIGH) :

Score	Décision	Comportement
≥ 60	preselectionne	explication + suggestions
40 – 60	revue_humaine	explication + interrupt LangGraph
< 40	refuse	explication + refus motivé

⸻

4. Étapes du sujet et correspondance dans le code

Étape du sujet	Fichier(s)	Description
1. Schéma + chaîne d’extraction	src/cvscreen/schemas.py, src/cvscreen/extraction.py	Modèle Pydantic CV (competences, experiences, formation, annees_experience) + JobOffer. Chaîne d’extraction avec PydanticOutputParser et retry avec feedback.
2. Prompts v1 / v2	src/cvscreen/prompts.py	v1 zero-shot ; v2 impose « n’extraire que ce qui est écrit dans le CV ». Comparés dans l’évaluation F1.
3. Score + normalisation	src/cvscreen/scoring.py, src/cvscreen/normalize.py	Calcul Python pur + normalisation minuscules/synonymes.
4. Graphe LangGraph	src/cvscreen/graph.py	Nœuds extraire → scorer, branchement par bande, expliquer_accepte / expliquer_limite / expliquer_refus, revue_humaine avec interrupt_on_review=True.
5. Outil suggere_formation + agent	src/cvscreen/tools.py, src/cvscreen/agent.py	Table de correspondance compétence → formation. Intégré dans l’explication et dans l’agent (run_agent).
6. Évaluation P/R/F1	src/cvscreen/evaluation.py, scripts/run_evaluation.py	4 expériences : 2 prompts × 2 modèles. Résultats locaux + expériences LangSmith.
7. Éthique RGPD + test prénom	docs/ETHIQUE_RGPD.md, scripts/bias_test.py	Note RGPD (biais, base légale, durée de conservation, droit à l’explication) + test de variation du prénom pour examiner la sensibilité du pipeline.
8. API + Docker + tests	src/cvscreen/api.py, Dockerfile, tests/	Endpoint /screen avec clé API (X-API-Key), /health, Swagger /docs, image Docker non-root avec HEALTHCHECK, tests pytest (dont 5 tests API).
Bonus. Interface web	frontend/	Prototype React/Vite (Dashboard, Screening, Candidats, Offres) connecté à POST /screen (voir section 11).

⸻

5. Installation et lancement

A. VS Code (local)

# 1. Environnement virtuel
python -m venv .venv
source .venv/bin/activate          # macOS / Linux
# .venv\Scripts\activate           # Windows
pip install -r requirements-dev.txt
pip install -e .
# 2. Configuration
cp .env.example .env

Variables à renseigner dans .env :

GROQ_API_KEY=gsk_...
LANGSMITH_API_KEY=lsv2_...
LANGSMITH_TRACING=true
LANGSMITH_PROJECT=cv-screening
LANGSMITH_ENDPOINT=https://aws.api.smith.langchain.com
MODEL_SMALL=groq:openai/gpt-oss-20b
MODEL_LARGE=groq:openai/gpt-oss-120b
API_KEY=change-me-long-random-string
THRESHOLD_LOW=40
THRESHOLD_HIGH=60
REQUEST_DELAY=2

3. Préparation des données (Resume Dataset)

# Placer Resume.csv (Kaggle) dans data/
python data/prepare_data.py --resume-csv data/Resume.csv --stats
python data/prepare_data.py --resume-csv data/Resume.csv
# → data/cvs.json (30 CV anonymisés)
# → data/annotations_template.json

4. Extraction des offres LinkedIn

# Placer postings.csv (Kaggle) dans data/linkedin/
python scripts/extract_linkedin_jobs.py
# → data/jobs_linkedin.json (5 offres LinkedIn)

5. Fusion des 10 offres

À exécuter UNE SEULE FOIS pour éviter la duplication des offres LinkedIn.

python -c "import json; a=json.load(open('data/jobs.json',encoding='utf-8')); b=json.load(open('data/jobs_linkedin.json',encoding='utf-8')); json.dump(a+b, open('data/jobs.json','w',encoding='utf-8'), ensure_ascii=False, indent=2)"

B. Annotation manuelle (obligatoire)

1. Ouvrir data/annotations_template.json.
2. Corriger à la main chaque entrée :
    * skills : uniquement les compétences écrites dans le CV ;
    * years_experience : valeur estimée depuis les dates ;
    * validated : true une fois relu.
3. Enregistrer sous data/annotations.json.

Le brouillon généré par mots-clés ne doit pas être conservé tel quel : le F1 mesurerait le vocabulaire et non le modèle.

C. Offres d’emploi

Vérifier data/jobs.json (10 offres : 5 manuelles + 5 LinkedIn) : catégories alignées sur le dataset, required_skills cohérents avec les compétences fréquentes par catégorie (voir --stats).

D. Tests locaux

pytest -q
# Aucun appel LLM requis

E. API FastAPI

uvicorn cvscreen.api:app --host 0.0.0.0 --port 8000
# Swagger UI : http://localhost:8000/docs
# Santé       : http://localhost:8000/health

Exemple de requête :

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

F. Docker

docker build -t cv-screening .
docker run --rm -p 8000:8000 --env-file .env cv-screening
# Vérification
curl http://localhost:8000/health

Caractéristiques de l’image :

* python:3.11-slim
* utilisateur non-root (appuser)
* EXPOSE 8000
* HEALTHCHECK sur /health toutes les 30 s
* aucun secret dans l’image (clés injectées via --env-file)

G. Google Colab

1. Ouvrir notebooks/colab_cv_screening.ipynb dans Colab.
2. Ajouter les secrets GROQ_API_KEY, LANGSMITH_API_KEY.
3. Téléverser le zip du projet (contenant data/cvs.json, data/annotations.json, data/jobs.json, data/jobs_linkedin.json).
4. Exécuter les cellules dans l’ordre :
    * étapes 1 à 5 : démos (schéma, prompts v1/v2, score, graphe, agent) ;
    * étape 6 : évaluation P/R/F1 sur les 4 configurations ;
    * étape 7 : classement par offre (10 offres) + test de prénom ;
    * téléchargement de outputs.zip.

⸻

6. Résultats

6.1 F1 d’extraction par configuration (15 CV annotés)

L’évaluation compare deux versions du prompt (v1 et v2) et deux configurations de modèles (Small et Large).

L’audit des expériences LangSmith confirme les modèles réellement utilisés :

* Small : gpt-oss-20b
* Large : gpt-oss-120b

La meilleure configuration retenue est le prompt v1 avec gpt-oss-120b, avec un F1 micro compris entre 0,36 et 0,40 selon les résultats des expériences.

Analyse :

* Le prompt v1 obtient les meilleurs résultats globaux d’extraction.
* Le modèle gpt-oss-120b associé au prompt v1 présente les meilleures performances parmi les configurations évaluées.
* Le prompt v2 impose une extraction plus stricte, en demandant au modèle de ne retenir que les compétences explicitement présentes dans le CV.
* Cette contrainte peut réduire le rappel et entraîner des difficultés de génération du JSON.
* La comparaison entre les deux modèles a bien été réalisée, contrairement à ce qui était indiqué dans la version précédente du README.

Les résultats détaillés sont disponibles dans outputs/f1_par_configuration.md.

Les expériences sont également traçables dans LangSmith, notamment dans le dataset cv-skills-extraction.

6.2 Classement expliqué par offre (configuration v1)

Le pipeline compare les 30 CV aux 10 offres : 5 offres manuelles (job_*) + 5 offres LinkedIn (job_*_linkedin).

Offre	Source	Catégorie	Top candidat	Score	Bande
job_it	manuelle	INFORMATION-TECHNOLOGY	cv_01	77.5	eleve
job_hr	manuelle	HR	cv_07	64.0	eleve
job_accountant	manuelle	ACCOUNTANT	cv_13	90.0	eleve
job_sales	manuelle	SALES	cv_20	64.0	eleve
job_digital	manuelle	DIGITAL-MEDIA	cv_26	46.0	limite
job_information_technology_linkedin	LinkedIn	INFORMATION-TECHNOLOGY	cv_01	80.3	eleve
job_hr_linkedin	LinkedIn	HR	cv_09	64.0	eleve
job_accountant_linkedin	LinkedIn	ACCOUNTANT	cv_13	90.0	eleve
job_sales_linkedin	LinkedIn	SALES	cv_20	64.0	eleve
job_digital_media_linkedin	LinkedIn	DIGITAL-MEDIA	cv_26	46.0	limite

Classement complet (tous les CV par offre, avec compétences trouvées et manquantes) : outputs/classement.md.

6.3 Test de variation de prénom (biais)

Un test de variation du prénom a été réalisé afin d’évaluer si le changement de prénom d’un candidat influence les résultats du pipeline.

Élément	Résultat
CV testé	cv_01
Prénoms comparés	Emma et Mohamed
Modèle	gpt-oss-120b
Écart des moyennes	0,0
Résultat	Aucun écart observé

Analyse :

* Le test a été exécuté avec le LLM, et non uniquement sur les résultats d’extraction déjà en cache.
* Deux versions du CV ont été utilisées, différant uniquement par le prénom.
* Les résultats obtenus présentent un écart des moyennes de 0,0.
* Aucun impact du changement de prénom sur les résultats mesurés n’a été observé lors de cette expérimentation.
* Le score Python est également indépendant du prénom, puisqu’il repose uniquement sur les compétences extraites et les années d’expérience.

Ce résultat constitue un indicateur positif concernant la sensibilité du pipeline au prénom. Il ne permet toutefois pas de garantir l’absence de tous les biais possibles sur d’autres CV, prénoms ou caractéristiques démographiques.

Détails : outputs/bias_test_results.md et outputs/bias_test_results.csv.

6.4 API

* GET /health → {"status": "ok"}
* POST /screen (avec header X-API-Key) → réponse JSON structurée :
    * decision, needs_human_review
    * score : score, band, skills_ratio, matched_skills, missing_skills
    * explanation : texte explicatif complet
    * suggestions : formation(s) proposée(s) pour les compétences manquantes
    * extracted : compétences extraites du CV

6.5 Docker

* Image : cv-screening:latest (~323 Mo)
* Conteneur : Up (healthy), port 0.0.0.0:8000->8000/tcp
* Logs : GET /health 200 OK, POST /screen 200 OK

⸻

7. Éthique et RGPD

La note complète se trouve dans docs/ETHIQUE_RGPD.md.

Points clés :

* Biais : le pipeline n’utilise ni nom, ni prénom, ni âge, ni genre, ni origine, ni photo dans le calcul du score. Seuls competences et annees_experience entrent dans le scoring.
* Base légale : intérêt légitime (art. 6.1.f RGPD) ou mesures précontractuelles (art. 6.1.b), avec information du candidat ; l’outil est une aide à la décision, les cas limites vont en revue humaine.
* Durée de conservation : 2 ans maximum après le dernier contact pour les candidats non retenus (recommandation CNIL).
* Droit à l’explication : chaque décision est accompagnée d’une explanation et d’une suggestion de formation.
* Test de variation du prénom : le test réalisé avec le LLM sur cv_01 présente un écart des moyennes de 0,0 entre les prénoms Emma et Mohamed. Ce résultat est encourageant, mais limité au périmètre de l’expérimentation.

⸻

8. Limites connues

* Modèles Groq : le projet utilise notamment openai/gpt-oss-120b et openai/gpt-oss-20b.
* Comparaison des modèles : l’audit LangSmith confirme l’utilisation de gpt-oss-120b pour la configuration large et de gpt-oss-20b pour la configuration small.
* Performances d’extraction : le prompt v1 associé à gpt-oss-120b présente les meilleurs résultats, avec un F1 micro compris entre 0,36 et 0,40 selon les expériences.
* Prompt v2 : le prompt strict peut provoquer des difficultés de génération du JSON et réduire les performances d’extraction.
* Test de biais : le test de variation du prénom a été réalisé avec le LLM sur cv_01. L’écart des moyennes entre les résultats obtenus avec les prénoms Emma et Mohamed est de 0,0. Ce résultat reste limité à un seul CV et ne constitue pas une preuve générale d’absence de biais.
* LangSmith : l’organisation étant hébergée sur AWS US, LANGSMITH_ENDPOINT=https://aws.api.smith.langchain.com est nécessaire pour éviter les erreurs 403.
* Extraction : les performances restent perfectibles. Les compétences extraites par le LLM peuvent être plus nombreuses ou plus détaillées que celles présentes dans les annotations manuelles, ce qui affecte notamment la précision.

⸻

9. Structure du dépôt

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
│   ├── .env.example
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js
│   └── src/
│       ├── api.js
│       ├── App.jsx
│       ├── main.jsx
│       └── style.css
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

⸻

10. Sécurité

* .env (clés API), data/Resume.csv (56 Mo) et data/linkedin/postings.csv (150 Mo) sont dans .gitignore et ne sont jamais versionnés.
* frontend/.env et frontend/node_modules/ ne sont pas versionnés non plus.
* L’image Docker ne contient aucun secret : les clés sont injectées à l’exécution via --env-file .env.
* L’API exige un header X-API-Key sur /screen.
* L’utilisateur du conteneur est non-root (appuser).

⸻

11. Frontend React (TalentScope)

Un prototype React/Vite est disponible dans frontend/ pour tester le pipeline via une interface web connectée à l’API FastAPI.

Structure du dossier frontend/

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

Vues

* Dashboard : statistiques de session (CV analysés, présélectionnés, à revoir, refusés) + graphiques (bar chart + pie chart).
* Screening : formulaire de test (texte du CV + choix de l’offre) → appel POST /screen → affichage décision, score, explication, compétences trouvées/manquantes, suggestions.
* Candidats : historique des analyses de la session.
* Offres : cartes des offres disponibles avec compétences requises et expérience minimale.

Installation et lancement

cd frontend
cp .env.example .env
npm install
npm run dev
# Interface : http://localhost:5173

Variables dans frontend/.env :

VITE_API_URL=http://127.0.0.1:8000
VITE_API_KEY=change-me-long-random-string

VITE_API_KEY doit être exactement égale à API_KEY dans le .env backend.

Prérequis

* Backend FastAPI démarré sur http://127.0.0.1:8000 :
    uvicorn cvscreen.api:app --host 0.0.0.0 --port 8000
* CORS activé côté backend (CORSMiddleware avec allow_origins=["*"] dans src/cvscreen/api.py).
* VITE_API_KEY dans frontend/.env = API_KEY du .env backend.

Tests manuels

Cas	CV	Offre	Décision attendue
Présélection	Technicien 4 ans, Windows/Linux/networking/troubleshooting	Technicien support IT	preselectionne (~75/100)
Revue humaine	Technicien 2 ans, Windows/networking/troubleshooting	Technicien support IT	revue_humaine (~54/100)
Refus	Cuisinier 10 ans	Technicien support IT	refuse (~5/100)

Note sécurité

* .env et node_modules/ ne sont pas versionnés (.gitignore).
* La clé VITE_API_KEY est visible côté navigateur (prototype) ; en production, utiliser un proxy serveur ou une authentification par session.

⸻

12. Auteurs

* Nabila Imouzaz
* Jihane Bouazza

Projet réalisé dans le cadre du Sujet 6 — Pré-sélection de CV.
