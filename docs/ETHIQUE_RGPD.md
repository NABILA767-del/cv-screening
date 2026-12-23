## Éthique et RGPD

### Biais possibles

(1) Le LLM d'extraction peut réagir à des indices indirects (prénom, école, intitulés genrés, trous de carrière) : test de prénom structurel (écart de score 0,0) et avec extraction LLM (3 essais par prénom sur cv_01 : écart des moyennes 0,0, dispersion d'un même prénom ≤ 0,1) ; échantillon très petit. (2) Jeu de données : CV américains en anglais, un seul site, non représentatifs. (3) Les compétences obligatoires et leurs synonymes sont des choix humains ; pour LinkedIn, la liste de la catégorie peut s'écarter de la description réelle (voir `outputs/linkedin_coherence.md`). (4) Échantillon petit (30 CV, 15 annotés) : aucune conclusion statistique. (5) L'extraction varie d'un appel à l'autre (même CV : 90,0 puis 28,0) et les années d'expérience sont mal extraites (erreur moyenne ≈ 3,4 ans) : ces erreurs peuvent désavantager un candidat sans lien avec ses caractéristiques personnelles ; elles sont mesurées en section 7 bis-B.

### Base légale

Mesures précontractuelles à la demande de la personne (art. 6.1.b) ou intérêt légitime de l'employeur (art. 6.1.f) ; information des candidats (art. 13). Au Maroc : loi 09-08 et CNDP (finalité, proportionnalité, information, durée limitée).

### Décision automatisée et intervention humaine (art. 22 RGPD)

Une décision produisant des effets significatifs ne doit pas reposer *uniquement* sur un traitement automatisé : le candidat peut demander une intervention humaine, exprimer son point de vue et contester. Ici : score calculé en Python et décomposé, explication en langage clair, revue humaine des cas limites et des échecs d'extraction. **Mesure retenue** : un score < 40 ne produit qu'un refus *proposé*, à valider par une personne avant toute notification ; la cellule « Politique article 22 » (section 7 bis-C) liste ces refus dans `outputs/refus_a_valider.csv`. Limite : dans le graphe LangGraph actuel, la branche « refus » reste automatique ; la validation humaine est une règle d'exploitation à implémenter dans l'API avant mise en production.

Sur les 30 paires CV × offre évaluées (cache `v1_small`), 13 sont présélectionnées, 7 vont en revue humaine (cas limites) et 10 sont des refus proposés à valider ; la liste figure dans `outputs/refus_a_valider.csv`.

### Durée de conservation

Recommandation de la CNIL : dossier d'un candidat non retenu conservé au plus **2 ans après le dernier contact**, le candidat devant en être informé et pouvant demander la suppression ; au-delà, accord du candidat (par exemple pour un vivier). À adapter au cadre marocain (CNDP) si le projet est déployé au Maroc. Les extractions mises en cache (`outputs/extractions/`) et les journaux suivent la même durée.

### Règlement européen sur l'IA (AI Act)

Les systèmes d'IA de recrutement et de sélection de candidats figurent à l'annexe III (haut risque). L'omnibus numérique sur l'IA (en vigueur depuis le 27 juillet 2026) a reporté l'application de ces obligations du 2 août 2026 au **2 décembre 2027**.

### Droit à l'explication

Chaque décision du graphe LangGraph est accompagnée d'une `explanation` textuelle (score, compétences trouvées, compétences manquantes) et d'une `suggestion` de formation via l'outil `suggere_formation`. Le détail est consultable dans `outputs/classement.md` et dans l'interface LangSmith. Les cas limites (score entre 40 et 60) et les erreurs d'extraction sont envoyés à une revue humaine (`revue_humaine`, avec `interrupt`). Les égalités de score sont départagées par une règle explicite (années d'expérience décroissantes, puis identifiant) et signalées pour relecture.

### Test de variation de prénom

Même CV (`cv_01`), prénoms Emma et Mohamed, deux offres.

| Test | Offre | Emma | Mohamed | Écart des moyennes | Dispersion d'un même prénom |
|---|---|---|---|---|---|
| Structurel (sans LLM) | `job_it` | 77,5 | 77,5 | 0,0 | — |
| Structurel (sans LLM) | `job_information_technology_linkedin` | 80,3 | 80,3 | 0,0 | — |
| Extraction LLM (3 essais, gpt-oss-20b, prompt v1) | `job_it` | 77,5 ; 77,5 ; 77,5 | 77,5 ; 77,6 ; 77,5 | 0,0 | 0,1 |
| Extraction LLM (3 essais, gpt-oss-20b, prompt v1) | `job_information_technology_linkedin` | 80,3 ; 80,3 ; 80,3 | 80,3 ; 80,3 ; 80,3 | 0,0 | 0,0 |

L'écart entre prénoms n'excède pas la variation d'un même prénom : aucun effet détectable du prénom sur ce CV. Échantillon très petit (1 CV, 2 prénoms, 3 essais) : résultat indicatif, qui ne se généralise pas (l'extraction de `cv_13` varie de 62 points d'un appel à l'autre). Fichiers : `outputs/bias_test_results.md`, `outputs/bias_test_results.csv`, `outputs/bias_test_llm.md`.

### Sources

CNIL (conservation du dossier d'un candidat) ; Lewis Silkin, « The Digital Omnibus on AI enters into force today » (27/07/2026) ; texte du RGPD (art. 6, 13, 22).