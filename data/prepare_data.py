"""Prépare les 30 CV anonymisés (+ brouillon d'annotation de 15 CV) à partir de Resume.csv (Kaggle).

Usage :
    python data/prepare_data.py --resume-csv data/Resume.csv
    python data/prepare_data.py --resume-csv data/Resume.csv --stats      # compétences fréquentes par catégorie
Sorties : data/cvs.json, data/annotations_template.json
"""
import argparse
import csv
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from cvscreen.anonymize import anonymize  # noqa: E402
from cvscreen.vocab import draft_skills, draft_years  # noqa: E402

DATA = Path(__file__).resolve().parent
# 5 catégories × 6 CV = 30 CV (dataset « Resume Dataset » de Snehaan Bhawal). Les catégories
# correspondent aux 5 offres de data/jobs.json. Autre dataset : adaptez --categories ET jobs.json.
DEFAULT_CATEGORIES = ["INFORMATION-TECHNOLOGY", "HR", "ACCOUNTANT", "SALES", "DIGITAL-MEDIA"]


def read_rows(path: Path) -> list[dict]:
    csv.field_size_limit(10**8)
    with open(path, newline="", encoding="utf-8", errors="replace") as f:
        rows = list(csv.DictReader(f))
    text_col = "Resume_str" if "Resume_str" in rows[0] else "Resume"
    out = []
    for i, r in enumerate(rows):
        out.append({"source_id": r.get("ID") or str(i), "category": (r.get("Category") or "").strip().upper(),
                    "text": (r.get(text_col) or "").strip()})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--resume-csv", required=True, type=Path)
    ap.add_argument("--categories", default=",".join(DEFAULT_CATEGORIES))
    ap.add_argument("--per-category", type=int, default=6)
    ap.add_argument("--annotated-per-category", type=int, default=3)
    ap.add_argument("--min-chars", type=int, default=1200)
    ap.add_argument("--max-chars", type=int, default=6000)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--ner", action="store_true", help="masquer aussi les noms de personnes (spaCy en_core_web_sm)")
    ap.add_argument("--stats", action="store_true")
    a = ap.parse_args()

    rows = read_rows(a.resume_csv)
    cats = [c.strip().upper() for c in a.categories.split(",")]
    pool = defaultdict(list)
    for r in rows:
        if a.min_chars <= len(r["text"]) <= a.max_chars:
            pool[r["category"]].append(r)
    print("Catégories disponibles :", {k: len(v) for k, v in sorted(pool.items())})

    if a.stats:
        for c in cats:
            cnt = Counter(s for r in pool.get(c, []) for s in draft_skills(r["text"]))
            print(f"\n{c} — compétences les plus fréquentes (à utiliser pour choisir required_skills) :")
            print(", ".join(f"{s} ({n})" for s, n in cnt.most_common(15)))
        return

    rng = random.Random(a.seed)
    chosen = []
    for c in cats:
        if len(pool.get(c, [])) < a.per_category:
            sys.exit(f"Catégorie {c!r} : {len(pool.get(c, []))} CV disponibles (< {a.per_category}). "
                     "Vérifiez le nom exact de la catégorie ou changez --categories.")
        chosen += [{**r, "category": c} for r in rng.sample(pool[c], a.per_category)]

    cvs, annotations = [], []
    per_cat_annot = Counter()
    for i, r in enumerate(chosen, 1):
        cid = f"cv_{i:02d}"
        text = anonymize(r["text"], use_ner=a.ner)
        annotated = per_cat_annot[r["category"]] < a.annotated_per_category
        per_cat_annot[r["category"]] += annotated
        cvs.append({"cv_id": cid, "source_id": r["source_id"], "category": r["category"],
                    "annotated": annotated, "text": text})
        if annotated:
            annotations.append({"cv_id": cid, "skills": draft_skills(text), "years_experience": draft_years(text),
                                "validated": False})

    (DATA / "cvs.json").write_text(json.dumps(cvs, ensure_ascii=False, indent=1), encoding="utf-8")
    (DATA / "annotations_template.json").write_text(json.dumps(annotations, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(cvs)} CV écrits dans data/cvs.json ; {len(annotations)} brouillons d'annotation dans "
          "data/annotations_template.json")
    print("ÉTAPE MANUELLE : corrigez le brouillon, puis enregistrez-le sous data/annotations.json.")


if __name__ == "__main__":
    main()
