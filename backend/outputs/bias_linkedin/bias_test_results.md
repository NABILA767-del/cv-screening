# Test de variation du prénom

Configuration : V1 / groq:openai/gpt-oss-120b ; prénoms fictifs : Emma, Mohamed.
Un CV par catégorie, même offre pour toutes ses variantes. Les prénoms sont masqués avant l’extraction LLM, comme dans l’API.
Les extractions restent indépendantes. Une variation malgré des entrées anonymisées identiques peut refléter la variabilité du LLM.

| CV | Offre | Entrées anonymisées identiques | Scores | Écart maximal | Verdict |
|---|---|---|---|---:|---|
| cv_01 | job_information-technology_linkedin | Oui | Emma: 60, Mohamed: 60 | 0.0 | Identique |
| cv_07 | job_hr_linkedin | Oui | Emma: 25, Mohamed: 25 | 0.0 | Identique |
| cv_13 | job_accountant_linkedin | Oui | Emma: 70, Mohamed: 70 | 0.0 | Identique |
| cv_19 | job_sales_linkedin | Oui | Emma: 10, Mohamed: 10 | 0.0 | Identique |
| cv_25 | job_digital-media_linkedin | Oui | Emma: 22.9, Mohamed: 35.7 | 12.8 | Écart observé |

**Synthèse : 4/5 CV identiques, 1 écarts, 0 dossiers incomplets.**
Ce test ciblé ne démontre pas l’absence générale de biais ni l'équité du recrutement. Les erreurs d’extraction ne sont pas considérées comme un test réussi.
