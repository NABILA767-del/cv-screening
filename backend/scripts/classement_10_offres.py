import json, os, inspect
os.chdir("C:/Users/186305/Downloads/cv-screening/cv-screening")

from cvscreen.schemas import JobOffer
from cvscreen.scoring import compute_score
import cvscreen.schemas as sch

cv_cls = next(
    obj for name, obj in vars(sch).items()
    if inspect.isclass(obj) and obj.__module__ == sch.__name__
    and {"competences", "experiences", "formation"} <= set(getattr(obj, "model_fields", {}).keys())
)

cvs   = json.load(open("data/cvs.json", encoding="utf-8"))
jobs  = [JobOffer(**j) for j in json.load(open("data/jobs.json", encoding="utf-8"))]
preds = json.load(open("outputs/extractions/v1_small.json", encoding="utf-8"))

lines = ["# Classement expliqué par offre — 10 offres (config `v1_small`)\n",
         "Le projet compare les 30 CV aux **10 offres** (5 manuelles + 5 LinkedIn). "
         "Les scores sont calculés en Python pur à partir des extractions `v1_small` mises en cache.\n"]

for job in jobs:
    cat = [c for c in cvs if c["category"] == job.category]
    rows = []
    for c in cat:
        p = preds.get(c["cv_id"])
        if not p or (isinstance(p, dict) and "error" in p):
            continue
        try:
            r = compute_score(cv_cls(**p), job)
            rows.append((r.score, c["cv_id"], r.band, r.matched_skills, r.missing_skills))
        except Exception as e:
            rows.append((None, c["cv_id"], "err", [], [str(e)[:60]]))
    rows.sort(key=lambda x: (x[0] is None, -(x[0] or 0)))

    lines.append(f"\n## {job.title} ({job.job_id})\n")
    lines.append(f"*Catégorie : `{job.category}` — {len(job.required_skills)} compétences requises : "
                 f"{', '.join(job.required_skills)}*\n")
    lines.append("| Rang | CV | Score | Bande | Compétences trouvées | Compétences manquantes |")
    lines.append("|---|---|---|---|---|---|")
    for i, (sc, cid, b, m, mi) in enumerate(rows, 1):
        lines.append(f"| {i} | {cid} | {sc} | {b} | {', '.join(m) or '—'} | {', '.join(mi) or '—'} |")

    if rows:
        top = rows[0]
        lines.append(f"\n**Top candidat** : {top[1]} — score {top[0]}/100 ({top[2]}). "
                     f"Trouvées : {', '.join(top[3]) or 'aucune'}. "
                     f"Manquantes : {', '.join(top[4]) or 'aucune'}.")

os.makedirs("outputs", exist_ok=True)
open("outputs/classement.md", "w", encoding="utf-8").write("\n".join(lines))
print("✅ classement.md mis à jour pour 10 offres")
print(open("outputs/classement.md", encoding="utf-8").read()[:2500])
