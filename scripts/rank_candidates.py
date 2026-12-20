"""Classement expliqué des candidats pour chaque offre.

    python scripts/rank_candidates.py --config v2_large --delay 2
Sorties : outputs/classement.md, outputs/classement.csv
Chaque CV n'est extrait qu'une fois (cache), puis scoré face aux 5 offres via le graphe LangGraph.
"""
import argparse
import csv
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from cvscreen import config  # noqa: E402
from cvscreen.evaluation import parse_config  # noqa: E402
from cvscreen.extraction import extract_many, make_extractor  # noqa: E402
from cvscreen.graph import build_graph, screen  # noqa: E402
from cvscreen.llm import get_llm  # noqa: E402
from cvscreen.schemas import CV, JobOffer  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="v2_large")
    ap.add_argument("--delay", type=float, default=float(os.getenv("REQUEST_DELAY", 0)))
    ap.add_argument("--llm-summary", action="store_true", help="ajoute un résumé rédigé par LLM (consomme des appels)")
    a = ap.parse_args()

    cvs = json.loads((config.DATA_DIR / "cvs.json").read_text(encoding="utf-8"))
    jobs = [JobOffer(**j) for j in json.loads((config.DATA_DIR / "jobs.json").read_text(encoding="utf-8"))]
    prompt, model = parse_config(a.config)
    llm = get_llm(model)
    cache = extract_many(cvs, make_extractor(llm, prompt), config.OUTPUT_DIR / "extractions" / f"{a.config}.json", a.delay)

    by_text = {c["text"]: cache[c["cv_id"]] for c in cvs}

    def cached_extractor(text: str) -> CV:
        from cvscreen.extraction import ExtractionError
        d = by_text[text]
        if "error" in d:
            raise ExtractionError(d["error"])
        return CV(**d)

    summarizer = None
    if a.llm_summary:
        from cvscreen.explain import make_llm_summarizer
        summarizer = make_llm_summarizer(llm)
    graph = build_graph(cached_extractor, summarizer)

    md, rows = [f"# Classement expliqué des candidats (configuration {a.config})\n"], []
    for job in jobs:
        results = []
        for c in cvs:
            st = screen(graph, c["text"], job)
            sc = st.get("score") or {}
            results.append({"job_id": job.job_id, "cv_id": c["cv_id"], "category": c["category"],
                            "score": sc.get("score", 0.0), "matched": len(sc.get("matched_skills", [])),
                            "required": len(job.required_skills), "years": sc.get("years_experience", 0),
                            "decision": st["decision"], "missing": ", ".join(sc.get("missing_skills", [])),
                            "explanation": st["explanation"]})
        results.sort(key=lambda r: (-r["score"], r["cv_id"]))
        md += [f"\n## {job.title} ({job.job_id})",
               f"Compétences obligatoires : {', '.join(job.required_skills)} — expérience requise : {job.min_years_experience:g} an(s)\n",
               "| Rang | CV | Score | Compétences | Années | Décision | Manquantes |", "|---|---|---|---|---|---|---|"]
        for rank, r in enumerate(results, 1):
            r["rank"] = rank
            md.append(f"| {rank} | {r['cv_id']} | {r['score']} | {r['matched']}/{r['required']} | {r['years']:g} | "
                      f"{r['decision']} | {r['missing'] or '—'} |")
        md.append("\n**Explications (3 meilleurs et dossiers en revue humaine) :**\n")
        for r in [x for x in results if x["rank"] <= 3 or x["decision"] == "revue_humaine"]:
            md.append(f"*{r['cv_id']} (rang {r['rank']})*\n\n" + r["explanation"].replace("\n", "  \n") + "\n")
        rows += results

    config.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    (config.OUTPUT_DIR / "classement.md").write_text("\n".join(md), encoding="utf-8")
    with open(config.OUTPUT_DIR / "classement.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print("Écrit : outputs/classement.md et outputs/classement.csv")


if __name__ == "__main__":
    main()
