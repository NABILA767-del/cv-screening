# TalentScope — Pré-sélection explicable de CV

**Sujet 6 · Intelligence artificielle · Master Data & IA — INPT**

**Réalisé par : Jihane Bouazza et Nabila Imouzaz**

TalentScope est une application web d'aide à la présélection de candidatures. Elle extrait les compétences et l'expérience d'un CV à l'aide d'un LLM, compare ces informations aux exigences d'une offre, calcule un score explicable et soumet les dossiers limites à une revue humaine.

Le projet combine une extraction probabiliste par LLM avec un **scoring déterministe en Python** : le modèle ne décide pas seul du résultat. Les critères de comparaison, les compétences détectées et les motifs de la recommandation sont présentés au recruteur.

![Tableau de bord de TalentScope](images/01-dashboard.png)

| Données et résultats | Valeur |
| --- | ---: |
| CV anonymisés dans le corpus | 30 |
| CV de référence annotés | 15 |
| Offres LinkedIn annotées et validées pour le classement | 5 |
| Comparaisons CV–offre réalisées | 150 |
| Configurations évaluées avec LangSmith | 4 |
| Meilleur F1 macro d'extraction | 37,94 % |
| Test de variation du prénom : recommandations identiques | 5/5 |

## Sommaire

- [Fonctionnalités](#1-fonctionnalités)
- [Architecture et technologies](#2-architecture-et-technologies)
- [Données et préparation](#3-données-et-préparation)
- [Chaîne d'extraction LangChain](#4-chaîne-dextraction-langchain)
- [Scoring et décisions](#5-scoring-et-décisions)
- [Workflow LangGraph](#6-workflow-langgraph)
- [MCP et explicabilité](#7-mcp-et-explicabilité)
- [Base de données SQLite](#8-base-de-données-sqlite)
- [Démonstration de l'application](#9-démonstration-de-lapplication)
- [Évaluation des LLM](#10-évaluation-des-llm)
- [Classement des candidats](#11-classement-des-candidats)
- [Test de variation du prénom](#12-test-de-variation-du-prénom)
- [Installation et exécution](#13-installation-et-exécution)
- [API, Docker et tests](#14-api-docker-et-tests)
- [Structure du projet](#15-structure-du-projet)
- [Éthique, confidentialité et limites](#16-éthique-confidentialité-et-limites)

---

## 1. Fonctionnalités

- Tableau de bord : indicateurs et visualisation de la répartition des recommandations.
- Gestion des offres d'emploi : création, consultation, modification et suppression.
- Analyse d'un CV saisi sous forme de texte pour une offre sélectionnée.
- Extraction structurée des compétences, expériences, formations et années d'expérience.
- Calcul d'un score de correspondance sur 100 et affichage des critères de calcul.
- Trois recommandations : présélection, revue humaine et refus motivé.
- Suggestions de formation pour les compétences non détectées, via MCP.
- Synthèse générée par IA, complémentaire à l'explication déterministe.
- Validation humaine des cas à examiner, avec avis motivé enregistré séparément.
- Historique des analyses et classement des candidats par offre.
- Évaluation de deux prompts et deux modèles avec LangSmith.

## 2. Architecture et technologies

### 2.1 Architecture globale

L'application est organisée en deux parties indépendantes : un frontend React et un backend Python/FastAPI. Le backend héberge le pipeline de présélection, dialogue avec Groq pour les traitements LLM, avec un serveur MCP pour les outils et avec SQLite pour la persistance. Les expérimentations sont exécutées séparément depuis les scripts académiques.

```mermaid
flowchart LR
    U["Recruteur"] --> UI["React / Vite<br/>Dashboard, offres, screening, classement"]
    UI <-->|"HTTP / JSON · X-API-Key"| API["FastAPI<br/>API REST"]
    API --> ANON["Anonymisation<br/>Regex"]
    ANON --> LG["LangGraph<br/>Orchestration"]
    LG --> LC["LangChain + Pydantic<br/>Extraction et synthèse"]
    LC <-->|"API LLM"| GROQ["Groq<br/>GPT-OSS 20B / 120B"]
    LG --> SCORE["Python<br/>Normalisation et scoring"]
    LG --> MC["Client MCP / agent"]
    MC <-->|"MCP · stdio"| MS["Serveur FastMCP<br/>Outils en lecture"]
    MS --> CAT["Catalogue de formations"]
    API <-->|"Repositories"| DB[("SQLite<br/>Offres, candidats, analyses, avis")]
    MS --> DB
    DATA["Corpus CV + annotations + offres"] --> EVAL["Scripts d'évaluation<br/>2 prompts × 2 modèles"]
    EVAL --> LC
    EVAL --> LS["LangSmith<br/>Précision, rappel, F1"]
    EVAL --> OUT["Exports académiques"]
```

### 2.2 Stack technique

| Couche | Technologies | Rôle |
| --- | --- | --- |
| Interface | React 18, Vite, JavaScript, CSS | Interface et navigation |
| Visualisation | Recharts, Lucide React | Graphiques et icônes |
| Communication HTTP | Axios | Appels à l'API REST |
| Backend | Python, FastAPI, Uvicorn | Services et endpoints |
| Validation | Pydantic v2 | Schémas de données, parsing et validation |
| Chaînes LLM | LangChain, LangChain-Groq | Extraction JSON et résumé |
| Modèles | Groq — `openai/gpt-oss-20b`, `openai/gpt-oss-120b` | Comparaison petit/grand modèle |
| Orchestration | LangGraph | État, nœuds et branches conditionnelles |
| Outils | MCP (Model Context Protocol), FastMCP | Découverte et invocation des outils |
| Persistance | SQLite, module Python `sqlite3` | Données applicatives locales |
| Évaluation | LangSmith, scripts Python | Mesures d'extraction et comparaison |
| Qualité et exécution | pytest, Docker, Git | Tests, conteneurisation et versionnement |

## 3. Données et préparation

### 3.1 Corpus de CV

Le corpus est issu du **Resume Dataset (Kaggle, Snehaan Bhawal)**. Il contient 30 CV, répartis entre cinq catégories professionnelles : informatique, ressources humaines, comptabilité, vente et communication digitale. Les textes sont préparés hors de l'interface web ; le pipeline applique aussi un masquage des champs d'identité à l'entrée de l'API.

Parmi les 30 CV, **15 disposent d'annotations de référence** pour les compétences et les années d'expérience. Ces annotations servent à l'évaluation de l'extraction, et non à l'entraînement ou au fine-tuning du LLM. La qualité et l'exhaustivité du référentiel doivent rester vérifiables par relecture humaine.

### 3.2 Offres d'emploi

Les offres proviennent du **LinkedIn Job Postings 2023–2024 (Kaggle, Arsh Koneru)**. Cinq annonces réelles ont été sélectionnées à partir du fichier brut `postings.csv`. Les descriptions complètes ont été utilisées pour annoter les exigences sans compléter artificiellement les compétences manquantes.

| Offre LinkedIn | Catégorie | Compétences retenues | Minimum numérique d'expérience |
| --- | --- | ---: | ---: |
| IT Support Specialist | INFORMATION-TECHNOLOGY | 9 | Non précisé |
| Manager of Human Resources | HR | 6 | 5 ans |
| Accountant | ACCOUNTANT | 6 | Non précisé |
| Business Development Specialist | SALES | 5 | Non précisé |
| Social Media Account Coordinator | DIGITAL-MEDIA | 7 | 1 an |

Lorsque l'annonce ne fixe pas de minimum chiffré, la valeur technique enregistrée est `0`. Elle signifie « aucun minimum numérique précisé », et non « aucune expérience nécessaire ».

Les offres de démonstration créées manuellement peuvent coexister dans SQLite ; le classement académique utilise spécifiquement les cinq offres du fichier vérifié.

### 3.3 Fichiers de données

| Fichier dans `backend/data/` | Contenu |
| --- | --- |
| `cvs.json` | 30 CV et leurs références |
| `annotations.json` | 15 références pour l'évaluation |
| `jobs.json` | Offres historiques et pédagogiques |
| `jobs_linkedin_candidates.json` | Annonces présélectionnées, descriptions complètes |
| `jobs_linkedin_annotated.json` | Exigences proposées, à vérifier par lecture des annonces |
| `jobs_linkedin_verified.json` | Cinq offres approuvées, utilisées pour le classement final |
| `recruitment.db` | Base SQLite de l'application (locale, non versionnée) |

Les fichiers bruts Kaggle volumineux ne doivent pas être poussés sur GitHub.

## 4. Chaîne d'extraction LangChain

Le texte du CV est nettoyé avant l'analyse. La chaîne utilise un prompt, le modèle Groq et un parseur Pydantic :

```text
CV anonymisé → ChatPromptTemplate → LLM → PydanticOutputParser → CV structuré
```

Le schéma `CV` comporte quatre champs principaux :

| Champ | Rôle |
| --- | --- |
| `competences` | Liste des compétences et savoir-faire extraits |
| `experiences` | Postes, entreprises et durées lorsqu'elles sont disponibles |
| `formation` | Diplômes et certifications |
| `annees_experience` | Total d'années extrait ou calculable, sinon valeur nulle |

**Exemple de résultat structuré :**

```json
{
  "competences": ["Python", "SQL"],
  "experiences": [
    {
      "poste": "Data Engineer",
      "entreprise": null,
      "duree_annees": 2
    }
  ],
  "formation": [],
  "annees_experience": 2
}
```

Deux versions de prompt sont testées :

| V1 — Zero-shot | V2 — Consignes strictes |
| --- | --- |
| Instruction générale d'extraction, avec format attendu. | Informations explicitement écrites, compétences courtes, pas d'invention et valeurs nulles si les données manquent. |
| Sortie validée par Pydantic. | Même schéma Pydantic, consignes de fidélité renforcées. |

En cas de sortie JSON invalide, une nouvelle tentative transmet au modèle un retour de correction. Les erreurs de quota HTTP 429 disposent également d'une gestion de reprise ; les scripts expérimentaux peuvent enregistrer leur progression et être relancés. Si l'extraction échoue définitivement dans l'application, le dossier est orienté vers une revue humaine **sans score**, plutôt que d'être automatiquement rejeté.

## 5. Scoring et décisions

Le score est calculé dans `scoring.py` après normalisation des compétences (casse, synonymes simples, dédoublonnage et correspondance de termes). Les diplômes et postes extraits ne constituent pas des composantes supplémentaires du score.

### 5.1 Formule

$$
S = 90 \times \frac{C_{\text{trouvées}}}{C_{\text{requises}}}
+ 10 \times \min\left(\frac{A_{\text{CV}}}{A_{\text{requis}}}, 1\right)
$$

- **90 points** : proportion des compétences obligatoires détectées dans le CV.
- **10 points** : bonus d'expérience, plafonné à 10.
- En l'absence de minimum d'expérience (minimum égal à zéro), le bonus vaut 10 points.
- Si la durée d'expérience extraite est inconnue et qu'un minimum est exigé, le calcul utilise zéro année ; l'incertitude doit être prise en compte par le recruteur.

Exemple : Data Engineer, cinq compétences requises et deux ans d'expérience minimum. Avec Python et SQL trouvés et deux années d'expérience, le score vaut **90 × 2/5 + 10 × 2/2 = 46/100**.

### 5.2 Seuils de recommandation

| Score | Recommandation | Suite |
| --- | --- | --- |
| 60 à 100 | `preselectionne` | Présélection recommandée |
| 40 à moins de 60 | `revue_humaine` | Vérification et avis d'un recruteur |
| Moins de 40 | `refuse` | Recommandation de non-présélection motivée |
| Score indisponible | `revue_humaine` | Extraction à vérifier ; dossier non classé |

Les seuils sont configurables dans le fichier `.env`. Le score mesure une correspondance avec une offre donnée selon des règles définies ; il ne mesure pas la valeur professionnelle globale d'une personne.

## 6. Workflow LangGraph

![Workflow de présélection LangGraph](images/13-langgraph-workflow.png)

Le graphe conserve un état partagé (`ScreeningState`) et exécute les étapes suivantes :

1. `extraire` : génération puis validation du CV structuré.
2. `scorer` : calcul des points et des compétences correspondantes.
3. Routage conditionnel selon le résultat du calcul.
4. `expliquer_accepte`, `expliquer_refus` ou `expliquer_limite` : justification, suggestions MCP, synthèse LLM facultative.
5. `revue_humaine` : marqueur de revue si le score est limite ou si l'extraction a échoué.
6. Fin du graphe et retour du résultat à l'API.

Le backend utilise le marqueur de revue pour déclencher l'intervention humaine dans l'interface web ; l'avis est enregistré via un endpoint distinct. Le graphe prévoit également un mode `interrupt` / reprise avec checkpointer pour les démonstrations pédagogiques.

## 7. MCP et explicabilité

### 7.1 Serveur et outils MCP

Le serveur `mcp_server.py`, basé sur FastMCP, expose des outils en lecture seule. Le client `mcp_client.py` établit une session locale par transport **stdio**. Un agent LLM peut découvrir les outils, proposer des appels, puis recevoir leurs résultats structurés.

| Outil | Entrée | Utilité |
| --- | --- | --- |
| `suggere_formation` | `competence_manquante` | Recherche une piste de formation dans un catalogue illustratif |
| `liste_competences_requises` | `job_id` | Récupère les exigences d'une offre SQLite ou du référentiel académique historique |

Dans le pipeline, les recherches de pistes de formation sont limitées aux compétences manquantes déjà calculées. En mode agent, les appels réels passent par MCP ; si l'agent ne complète pas les recherches, le client effectue les appels restants. Si MCP est indisponible, cette indisponibilité est signalée. Aucun outil ne modifie le score ou le verdict.

### 7.2 Deux niveaux d'explication

- **Explication déterministe** : ventilation du score, compétences requises trouvées/non trouvées, expérience prise en compte et seuil appliqué. C'est la source de référence.
- **Synthèse IA facultative** : reformulation en français, à partir des faits déjà calculés et des suggestions issues du catalogue. Elle n'autorise ni nouveau critère ni changement de décision.

Les correspondances indiquent quels termes extraits soutiennent le score. Elles ne sont pas nécessairement des citations vérifiées du CV. Une compétence non trouvée peut simplement être absente du document ou avoir été manquée par l'extracteur.

## 8. Base de données SQLite

![Modèle relationnel SQLite](images/14-sqlite-erd.png)

Le modèle relationnel est organisé autour de cinq tables métier. Le diagramme présente leurs principaux champs et relations.

| Table | Rôle |
| --- | --- |
| `job_offers` | Offres : titre, description, minimum d'expérience et métadonnées |
| `job_skills` | Compétences obligatoires liées à chaque offre |
| `candidates` | Références pseudonymes des candidats |
| `screening_results` | Score, recommandation, explication, données dérivées, référence à l'offre |
| `screening_reviews` | Verdict humain, référence du relecteur, justification et date |

Une offre contient plusieurs compétences et peut donner lieu à plusieurs analyses. Un candidat peut être associé à plusieurs analyses. Chaque analyse peut recevoir au maximum un avis humain enregistré, distinct de sa recommandation initiale.

Le texte brut des CV soumis à l'interface n'est pas conservé dans les résultats de la base ; les jeux de données académiques restent des fichiers distincts. Le verdict humain ne remplace pas le score automatique historique. Le tableau de bord et le classement automatique reflètent les recommandations calculées.

## 9. Démonstration de l'application

### 9.1 Gestion des offres

L'utilisateur consulte les offres et les critères de recrutement, puis crée ou modifie une offre en définissant notamment les compétences obligatoires et le minimum d'expérience.

![Liste des offres](images/02-job-offers.png)

![Création d'une offre](images/03-create-job.png)

### 9.2 Soumission du CV

Le recruteur sélectionne une offre, saisit le texte d'un CV et lance son analyse.

![Formulaire de screening](images/04-screening-input.png)

### 9.3 Présélection

Le résultat affiche la recommandation, le score, le détail des critères et l'explication. Une présélection constitue une recommandation de poursuivre le processus de recrutement.

![Résultat présélectionné](images/05-preselected.png)

### 9.4 Dossier transmis à la revue humaine

Pour un score intermédiaire, l'interface présente les compétences détectées, celles qui n'ont pas été retrouvées, les recommandations de formation et le formulaire de revue.

![Résultat nécessitant une revue humaine](images/06-human-review1.png)

![Formulaire de revue humaine](images/06-human-review2.png)

### 9.5 Non-présélection motivée

Lorsque le score est inférieur au seuil bas, l'application fournit un motif lié aux critères de l'offre, ainsi que des pistes de progression.

![Résultat de non-présélection](images/07-refused.png)

### 9.6 Historique des candidatures et validation humaine

L'historique permet de retrouver les analyses stockées. Pour les dossiers signalés, le recruteur peut enregistrer une validation ou une non-présélection motivée, avec une référence de relecteur et un commentaire. Le résultat calculé reste distinct du verdict humain enregistré.

![Historique des candidats et analyses](images/08-candidates.png)

![Synthèse IA et avis humain enregistré](images/09-review-validation.png)

### 9.7 Classement par offre

L'interface permet de consulter les analyses associées à une offre et leurs scores. Ce classement aide à organiser une revue des dossiers ; il ne constitue pas une décision d'embauche.

![Classement des candidats](images/12-ranking.png)

## 10. Évaluation des LLM

### 10.1 Protocole

Les 15 CV annotés sont utilisés comme référence commune pour quatre expériences (deux prompts × deux modèles). L'évaluation mesure l'extraction des compétences après normalisation, en comparant les ensembles de compétences prédites et annotées.

- **Précision** : part des compétences extraites retrouvées dans l'annotation.
- **Rappel** : part des compétences annotées retrouvées par le modèle.
- **F1** : moyenne harmonique de la précision et du rappel.

Les valeurs ci-dessous proviennent des statistiques LangSmith de l'exécution finale rapportée le 30 décembre 2026. Ce sont des moyennes par CV (macro) calculées sur les 15 exemples, et non des scores de classement ou une mesure de qualité de recrutement.

### 10.2 Résultats expérimentaux

| Configuration | Précision macro | Rappel macro | F1 macro | Extractions réussies |
| --- | ---: | ---: | ---: | ---: |
| V1 Small — GPT-OSS 20B | 26,30 % | 57,85 % | 35,21 % | 15/15 |
| **V1 Large — GPT-OSS 120B** | **27,70 %** | **64,18 %** | **37,94 %** | **15/15** |
| V2 Small — GPT-OSS 20B | 15,43 % | 29,86 % | 19,84 % | 8/15 |
| V2 Large — GPT-OSS 120B | 22,56 % | 59,85 % | 32,13 % | 15/15 |

![Comparaison des quatre configurations LangSmith](images/15-langsmith-evaluation.png)

**Configuration retenue : V1 Large**, qui obtient le meilleur F1 macro et le meilleur rappel dans cette expérience. V2 Small présente sept échecs de parsing observés dans les journaux, ce qui pénalise ses métriques. Les échecs sont inclus dans le calcul des résultats et ne sont pas comptés comme des extractions réussies.

La précision reste modeste, même pour V1 Large. Des listes de compétences différentes, des synonymes non reconnus, des extractions trop larges ou des annotations incomplètes peuvent expliquer une partie des désaccords. Le corpus de 15 exemples est trop réduit pour généraliser les résultats à tous les CV. Les scores ci-dessus ne démontrent pas la fiabilité d'un recrutement automatique.

## 11. Classement des candidats

Après sélection de V1 Large, un script utilise les cinq offres LinkedIn vérifiées. Il extrait les informations des 30 CV puis réutilise ces résultats pour comparer chaque CV à chaque offre, sans effectuer une nouvelle extraction LLM pour les 150 couples.

```text
30 CV × 5 offres = 150 comparaisons
```

**Résultats de l'exécution :**

| Offre | Analyses | Scores calculés |
| --- | ---: | ---: |
| Business Development Specialist | 30 | 30 |
| Social Media Account Coordinator | 30 | 30 |
| Accountant | 30 | 30 |
| Manager of Human Resources | 30 | 30 |
| IT Support Specialist | 30 | 30 |
| **Total** | **150** | **150** |

Le classement trie les candidats par score décroissant pour une même offre. Les égalités partagent le même rang ; les analyses sans score sont exclues du classement et nécessitent une vérification.

Exports générés dans `backend/outputs/ranking_linkedin/` :

- `classement_linkedin.md` : classements et explications détaillées.
- `classement_linkedin.csv` : résultats tabulaires, exploitables pour les analyses.
- `extractions_v1_large.json` : cache des informations nécessaires au calcul.

Ces exports académiques sont indépendants de l'historique des analyses créées depuis l'interface web.

## 12. Test de variation du prénom

Le test compare cinq CV (un par catégorie), chacun avec deux prénoms fictifs : Emma et Mohamed. Les prénoms sont masqués avant l'appel au LLM ; les deux variantes sont ensuite extraites indépendamment avec V1 Large. Les autres informations et l'offre restent inchangées.

| CV | Score Emma | Score Mohamed | Écart absolu | Recommandation identique |
| --- | ---: | ---: | ---: | --- |
| cv_01 | 60 | 60 | 0 | Oui — présélection |
| cv_07 | 25 | 25 | 0 | Oui — refus recommandé |
| cv_13 | 70 | 70 | 0 | Oui — présélection |
| cv_19 | 10 | 10 | 0 | Oui — refus recommandé |
| cv_25 | 22,9 | 35,7 | 12,8 | Oui — refus recommandé |

**Bilan :**

| Indicateur | Résultat |
| --- | ---: |
| Entrées anonymisées identiques | 5/5 (100 %) |
| Scores identiques | 4/5 (80 %) |
| Recommandations identiques | 5/5 (100 %) |
| Écart absolu moyen | 2,56 points |
| Écart absolu maximal | 12,8 points |
| Dossiers incomplets | 0 |

Le critère strict « même CV, même score » est respecté dans quatre cas sur cinq, et non dans tous les cas. L'écart de 12,8 points est observé malgré des entrées anonymisées identiques ; la variabilité de l'extraction par le LLM est une explication possible. Le test ne démontre ni l'absence globale de biais, ni un effet causal du prénom sur cet écart.

Résultats dans `backend/outputs/bias_linkedin/bias_test_results.md` et `bias_test_results.csv`.

## 13. Installation et exécution

### 13.1 Prérequis

- Python 3.10 ou supérieur (développement effectué sous Python 3.13).
- Node.js et npm (Node.js 22 utilisé pour le développement).
- Une clé API Groq pour l'extraction LLM.
- Une clé LangSmith pour les expérimentations et les traces.
- Docker, facultatif pour l'exécution conteneurisée.

Depuis la racine du dépôt (après clonage ou téléchargement), ouvrir un terminal PowerShell.

### 13.2 Installer le backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip install -r requirements-dev.txt
python -m pip install -e .
```

Créer `backend/.env` localement avec les variables suivantes. Remplacer les valeurs fictives par les clés appropriées.

```dotenv
GROQ_API_KEY=YOUR_GROQ_API_KEY
LANGSMITH_TRACING=true
LANGSMITH_API_KEY=YOUR_LANGSMITH_API_KEY
LANGSMITH_PROJECT=cv-screening
LANGSMITH_ENDPOINT=https://aws.api.smith.langchain.com
LANGSMITH_HIDE_INPUTS=true
LANGSMITH_HIDE_OUTPUTS=true

MODEL_SMALL=groq:openai/gpt-oss-20b
MODEL_LARGE=groq:openai/gpt-oss-120b
API_MODEL=large
API_PROMPT=v1
API_LLM_SUMMARY=1
API_MCP_AGENT=1

API_KEY=YOUR_LOCAL_APPLICATION_KEY
THRESHOLD_LOW=40
THRESHOLD_HIGH=60
REQUEST_DELAY=2
```

La clé d'une organisation LangSmith doit correspondre à l'espace de travail consulté. Pour une exécution sans traces, utiliser `LANGSMITH_TRACING=false`.

Initialiser SQLite et, si nécessaire, créer des offres pédagogiques :

```powershell
python -m cvscreen.database
python scripts/seed_demo_jobs.py
```

Lancer l'API :

```powershell
python -m uvicorn cvscreen.api:app --reload --host 127.0.0.1 --port 8000
```

### 13.3 Installer le frontend

Ouvrir un deuxième terminal depuis la racine du projet.

```powershell
cd frontend
npm install
```

Créer `frontend/.env` :

```dotenv
VITE_API_URL=http://127.0.0.1:8000
VITE_API_KEY=YOUR_LOCAL_APPLICATION_KEY
```

La valeur de `VITE_API_KEY` doit correspondre exactement à celle de `API_KEY` dans le backend. Elle ne doit jamais être la clé Groq ou LangSmith.

```powershell
npm run dev
```

| Service | URL locale |
| --- | --- |
| TalentScope | [http://localhost:5173](http://localhost:5173) |
| Swagger UI | [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) |
| Health check | [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health) |

### 13.4 Reproduire les expériences académiques

Toutes les commandes suivantes sont à exécuter depuis `backend/`, avec l'environnement virtuel activé.

**Audit des données :**

```powershell
python scripts/audit_datasets.py
```

**Préparation optionnelle des offres :** si les fichiers préparés ne sont pas disponibles, placer `postings.csv` dans `data/linkedin/` puis relancer la sélection.

```powershell
python scripts/extract_linkedin_jobs.py
```

La sélection produit des annonces candidates. Vérifier et annoter leurs descriptions complètes avant de les enregistrer dans `data/jobs_linkedin_annotated.json`.

```powershell
python scripts/import_linkedin_jobs.py
# Après relecture et validation humaine des exigences uniquement :
python scripts/import_linkedin_jobs.py --confirm-reviewed
```

**Évaluation LangSmith :**

```powershell
python scripts/run_academic_upgrade.py --mode langsmith --delay 2
```

L'option `--mode local` permet une évaluation locale ; `--mode both` effectue les deux évaluations et entraîne des appels supplémentaires. Ne téléverser que les données autorisées.

**Classement et test de variation du prénom :**

```powershell
python scripts/rank_linkedin_verified.py --delay 5
python scripts/bias_test_verified.py --delay 3
```

En cas de limitation de quota Groq, attendre la réinitialisation du quota et relancer la commande. Les scripts de classement et de test du prénom conservent les résultats réussis en cache. Les détails de reprise figurent dans les scripts.

Un notebook pédagogique est également disponible dans `backend/notebooks/colab_cv_screening.ipynb` pour présenter le pipeline et ses concepts. Les commandes ci-dessus correspondent à l'exécution finale rapportée.

## 14. API, Docker et tests

### 14.1 API REST

Les opérations métier sont protégées par l'en-tête `X-API-Key`. `/health` permet de vérifier que le service fonctionne. Swagger UI fournit les schémas précis des requêtes et des réponses.

![Documentation des endpoints FastAPI](images/11-endpointds.png)

| Méthode | Endpoint | Usage |
| --- | --- | --- |
| GET | `/health` | Vérification du service |
| POST | `/screen` | Analyse stateless à partir d'un CV et d'une offre |
| POST | `/screen/job` | Analyse d'un CV pour une offre SQLite, avec persistance |
| GET / POST | `/jobs` | Lister ou créer les offres |
| GET / PUT / DELETE | `/jobs/{job_id}` | Consulter, modifier ou supprimer une offre |
| GET | `/candidates` | Lister les références des candidats |
| GET / DELETE | `/candidates/{candidate_id}` | Consulter ou supprimer un candidat |
| GET | `/candidates/{candidate_id}/screenings` | Historique d'un candidat |
| GET | `/screenings` | Lister les analyses |
| GET / DELETE | `/screenings/{screening_id}` | Consulter ou supprimer une analyse |
| GET | `/jobs/{job_id}/ranking` | Classer les analyses d'une offre |
| GET / POST | `/screenings/{screening_id}/review` | Consulter ou enregistrer un avis humain |

Exemple de requête JSON pour `POST /screen/job` (remplacer `2` par l'identifiant d'une offre existante) :

```json
{
  "job_id": 2,
  "cv_text": "Data Engineer with 2 years of professional experience in Python and SQL. Experience developing data pipelines and relational database queries."
}
```

Les réponses de screening contiennent notamment la recommandation, le score et son détail, l'explication, les suggestions et, si disponible, la synthèse IA. Une analyse persistée possède aussi une référence de candidat et un identifiant de screening.

### 14.2 Docker

Le Dockerfile du backend permet de conteneuriser l'API. Depuis `backend/` :

```powershell
docker build -t talentscope-api .
docker run --rm -p 8000:8000 --env-file .env -v talentscope-data:/app/data talentscope-api
```

Le volume nommé conserve les données créées dans le conteneur ; il ne contient pas automatiquement la base SQLite de l'installation locale. Les offres doivent être créées ou importées dans l'environnement utilisé. Le frontend se lance séparément.

Les clés ne sont pas intégrées à l'image Docker.

### 14.3 Tests automatisés

```powershell
python -m pytest tests/ -v
```

Les tests couvrent notamment la validation des requêtes et de la clé API, les seuils de décision et le scoring, les outils de normalisation/anonymisation, les branches LangGraph, les échanges MCP et la persistance de l'avis humain. La suite a été exécutée avec succès après l'intégration de la mise à niveau.

## 15. Structure du projet

Arborescence des principaux fichiers de la version actuelle :

```text
cv-screening/
├── README.md
├── images/                              # Captures et diagrammes
├── backend/
│   ├── data/                            # Corpus, annotations, offres, SQLite locale
│   ├── notebooks/
│   │   └── colab_cv_screening.ipynb
│   ├── outputs/                         # Résultats et caches des expériences
│   ├── scripts/
│   │   ├── audit_datasets.py
│   │   ├── seed_demo_jobs.py
│   │   ├── extract_linkedin_jobs.py
│   │   ├── import_linkedin_jobs.py
│   │   ├── run_academic_upgrade.py
│   │   ├── rank_linkedin_verified.py
│   │   └── bias_test_verified.py
│   ├── src/
│   │   └── cvscreen/
│   │       ├── api.py                   # Endpoints FastAPI
│   │       ├── config.py                # Configuration et seuils
│   │       ├── schemas.py               # Modèles Pydantic
│   │       ├── anonymize.py             # Masquage des données d'identité
│   │       ├── llm.py                   # Configuration des modèles
│   │       ├── prompts.py               # Prompts V1 et V2
│   │       ├── extraction.py            # Chaîne et retry
│   │       ├── normalize.py / vocab.py  # Normalisation / synonymes
│   │       ├── scoring.py               # Score déterministe
│   │       ├── graph.py                 # Orchestration LangGraph
│   │       ├── explain.py               # Justification et synthèse
│   │       ├── agent.py                 # Agent utilisant les outils
│   │       ├── mcp_client.py            # Client MCP
│   │       ├── mcp_server.py            # Serveur FastMCP
│   │       ├── tools.py
│   │       ├── training_catalog.py
│   │       ├── evaluation.py            # Évaluateurs LangSmith
│   │       ├── database.py              # Accès et initialisation SQLite
│   │       ├── review.py                # Stockage des avis humains
│   │       └── repositories/            # Accès aux données métier
│   ├── tests/
│   ├── requirements.txt
│   ├── requirements-dev.txt
│   ├── pyproject.toml
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── App.jsx                      # Pages et composants
│   │   ├── api.js                       # Client REST
│   │   ├── main.jsx
│   │   └── style.css
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
├── docs/
└── .gitignore
```

## 16. Éthique, confidentialité et limites

TalentScope est un **prototype académique d'aide à la décision**, non un système autonome d'embauche. L'anonymisation limite l'exposition aux données directement identifiantes : nom, prénom, âge, coordonnées et autres champs d'identité explicites. Elle ne garantit pas l'anonymat complet ; employeurs, parcours, dates ou contenu du CV peuvent permettre une réidentification ou introduire des biais indirects. Le LLM peut aussi omettre ou interpréter différemment une compétence. Les exigences d'une offre et les seuils de décision doivent être définis selon des critères professionnels pertinents et vérifiés par une personne.

Dans un déploiement réel, l'organisation devrait définir la finalité et une base légale adaptée au traitement des candidatures (par exemple les mesures précontractuelles lorsque les conditions sont réunies), informer les candidats, vérifier les conditions de transfert vers les fournisseurs LLM et définir une politique de conservation proportionnée. Une durée interne limitée, par exemple six mois après clôture d'une campagne, pourrait être étudiée et validée selon le contexte applicable ; elle n'est ni une durée légale universelle ni un mécanisme de purge déjà implémenté. Les candidats devraient pouvoir demander une explication intelligible, une correction des données et un réexamen humain effectif. Une validation systématique des décisions défavorables serait nécessaire avant une mise en production.

### Mesures intégrées au prototype

- Masquage des champs d'identité et minimisation du schéma Pydantic.
- Scoring transparent, déterministe sur des données extraites identiques.
- Explications détaillées et revue humaine des cas limites ou sans score.
- Avis humain conservé séparément de la recommandation automatique.
- Test de variation du prénom documentant aussi l'écart constaté.
- Clés API configurées hors du code source, base SQLite et données brutes locales.

### Limites et perspectives

- Étendre le corpus annoté et vérifier les annotations avec plusieurs relecteurs.
- Améliorer la normalisation des compétences, la fidélité de l'extraction et son format JSON.
- Étudier la stabilité du LLM par plusieurs répétitions sur des entrées identiques ; afficher les incertitudes.
- Vérifier les critères des offres, l'évaluation par sous-groupes et les biais indirects.
- Mettre en place une authentification individuelle, des rôles et une journalisation adaptée : la clé `VITE_API_KEY` est visible dans le navigateur et n'est pas une protection suffisante en production.
- Automatiser la suppression des données et encadrer leur conservation ; ne pas confondre le masquage de traces LangSmith avec l'anonymisation des datasets transmis.
- Soumettre les recommandations défavorables à un contrôle humain effectif.

**Sécurité :** ne jamais publier les fichiers `.env`, clés Groq/LangSmith, bases SQLite locales, fichiers bruts Kaggle ni caches contenant des informations de CV. Vérifier également les captures et les exports avant de les versionner.

---

### Auteurs

**Jihane Bouazza & Nabila Imouzaz**  
Master Data & IA — INPT  
Projet académique : Sujet 6 — Pré-sélection de CV explicable.
>>>>>>> origin/main
