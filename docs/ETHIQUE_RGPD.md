## 7. Éthique et RGPD

### Biais possibles

Le pipeline de présélection repose sur `compute_score(cv, job)` qui ne lit que
deux attributs : les compétences extraites (`competences`) et l'expérience
(`annees_experience`). Le schéma Pydantic `CV` ne contient **aucun champ**
nom, prénom, âge, origine, genre, photo ou adresse. Ces attributs sont retirés
en amont par `prepare_data.py` (anonymisation : emails, URLs, LinkedIn = 0
vérifié sur les 30 CV). Le seul biais résiduel est la variabilité du LLM
extracteur (compétences extraites légèrement différentes d'un appel à l'autre
sur `gpt-oss-20b`), pas l'attribut prénom.

### Base légale

Intérêt légitime (art. 6.1.f RGPD) pour la présélection de candidats, avec
information des candidats dans l'offre et droit d'opposition. Aucune donnée
sensible n'est traitée.

### Durée de conservation

2 ans maximum après le dernier contact pour les candidats non retenus
(recommandation CNIL). Les données sont anonymisées dès l'ingestion et les
extractions mises en cache localement (`outputs/extractions/`).

### Droit à l'explication

Chaque décision du graphe LangGraph est accompagnée d'une `explanation`
textuelle (score, compétences trouvées, compétences manquantes) et d'une
`suggestion` de formation via l'outil `suggere_formation`. Le détail est
consultable dans `outputs/classement.md` et l'interface LangSmith (traces
complètes). Les cas limites (score entre 40 et 60) sont envoyés à une revue
humaine (`revue_humaine` avec `interrupt`), ce qui garantit qu'aucune décision
automatique n'est prise sans validation dans cette zone.

### Test de variation de prénom

Résultat : `outputs/bias_test_results.md`

| Offre | Source | Score (Emma) | Score (Mohamed) | Écart | Bande |
|---|---|---|---|---|---|
| `job_it` | manuelle | 77.5 | 77.5 | **0.0** | eleve |
| `job_information_technology_linkedin` | LinkedIn | 80.3 | 80.3 | **0.0** | eleve |

- Configuration : `v1_small`
- CV testé : `cv_01`
- Prénoms comparés : `Emma`, `Mohamed`
- **Écart maximum de score : 0.0 sur les 2 offres** (manuelle + LinkedIn) → le prénom n'influence pas le score.
- Le schéma `CV` ne contient pas de champ nom/prénom ; `compute_score` ne lit que `competences` et `annees_experience`. Le score est donc invariant au prénom **par construction**.
- Preuve détaillée : `outputs/bias_test_results.md` et `outputs/bias_test_results.csv` (4 lignes : 2 prénoms × 2 offres).