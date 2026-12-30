"""Check the academic inputs; do not silently manufacture missing gold annotations."""
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1] / "data"
def load(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))
def main():
    cvs, gold, jobs, linkedin = [load(x) for x in ("cvs.json","annotations.json","jobs.json","jobs_linkedin.json")]
    ids = {c["cv_id"] for c in cvs}
    gold_ids = {a["cv_id"] for a in gold}
    assert len(cvs)==len(ids)==30, "Expected 30 unique CVs"
    assert len(gold)==len(gold_ids)==15 and gold_ids <= ids, "Expected 15 valid references"
    assert all(isinstance(a["skills"], list) and "years_experience" in a for a in gold)
    print("30 CV ; 15 annotations ;", sum(a.get("validated") is True for a in gold), "marquées validées dans le fichier.")
    print(len(jobs), "offres dans jobs.json ;", len(linkedin), "extraits LinkedIn.")
    print("ATTENTION : les drapeaux validated ne remplacent pas une vérification humaine.")
    print("Les extraits LinkedIn doivent être vérifiés avec les descriptions complètes.")
    for j in linkedin:
        print(j["job_id"], j["title"].strip(), len(j["description"]), "caractères")
    print("Anomalie connue : Service Technician décrit du HVAC, mais les compétences enregistrées sont IT.")
    print("Ne pas utiliser les cinq offres LinkedIn comme référence validée avant correction.")
if __name__ == "__main__":
    main()
