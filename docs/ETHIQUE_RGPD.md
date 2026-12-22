## Note éthique et RGPD (relue et recoupée avec des sources) — à copier dans `docs/ETHIQUE_RGPD.md`

**Biais possibles.** (1) Le LLM d'extraction peut réagir à des indices indirects (prénom, école, intitulés genrés, trous de carrière) : test de prénom ci-dessus, structurel + avec extraction LLM. (2) Jeu de données : CV américains en anglais, un seul site, non représentatifs. (3) Les compétences obligatoires et leurs synonymes sont des choix humains ; pour LinkedIn, la liste de la catégorie peut s'écarter de la description réelle (voir `outputs/linkedin_coherence.md`). (4) Échantillon petit (30 CV, 15 annotés) : aucune conclusion statistique.

**Base légale (RGPD).** Mesures précontractuelles à la demande de la personne (art. 6.1.b) ou intérêt légitime de l'employeur (art. 6.1.f) ; information des candidats (art. 13). Au Maroc : loi 09-08 et CNDP (finalité, proportionnalité, information, durée limitée).

**Décision automatisée (art. 22 RGPD).** Une décision produisant des effets significatifs ne doit pas reposer *uniquement* sur un traitement automatisé : le candidat peut demander une intervention humaine, exprimer son point de vue et contester. Ici : score calculé en Python et décomposé, explication en langage clair, revue humaine des cas limites et des échecs d'extraction. **Point faible** : un score < 40 aboutit à un refus sans relecture ; en production, prévoir une validation humaine des refus (ou au minimum un recours simple).

**Conservation.** Recommandation de la CNIL : dossier d'un candidat non retenu conservé au plus **2 ans après le dernier contact**, le candidat devant en être informé et pouvant demander la suppression ; au-delà, accord du candidat (par exemple pour un vivier). À adapter au cadre marocain (CNDP) si le projet est déployé au Maroc.

**AI Act (UE).** Les systèmes d'IA de recrutement et de sélection de candidats figurent à l'annexe III (haut risque). L'omnibus numérique sur l'IA (en vigueur depuis le 27 juillet 2026) a reporté l'application de ces obligations du 2 août 2026 au **2 décembre 2027**.

Sources : CNIL (conservation du dossier d'un candidat) ; Lewis Silkin, « The Digital Omnibus on AI enters into force today » (27/07/2026) ; texte du RGPD (art. 6, 13, 22).