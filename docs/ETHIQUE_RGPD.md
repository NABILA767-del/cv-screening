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
complètes).

### Test de variation de prénom

Résultat : `outputs/bias_test_results.md`
- Configuration : `v1_small`
- CV testé : `cv_01` (offre `job_it`)
- Prénoms comparés : `Emma`, `Mohamed`
- **Écart maximum de score : 0.0** → le prénom n'influence pas le score.
- Commande : `python scripts/bias_test.py --config v1_small --n 1 --names Emma Mohamed --delay 2`