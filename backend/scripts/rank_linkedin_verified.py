"""Rank the 30 academic CVs against five manually approved LinkedIn offers.

Each CV is extracted at most once per cached version. A rate limit pauses the
job before producing a possibly incomplete final ranking. Failed parsing is
retained as an unscored human-review case, not a score of zero.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def write_json(path: Path, value) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def sanitized_error(exc: Exception) -> tuple[str, int | None]:
    cur = exc
    seen = set()
    while cur.__cause__ is not None and id(cur) not in seen:
        seen.add(id(cur))
        cur = cur.__cause__
    return type(cur).__name__, getattr(cur, "status_code", None)


def markdown_cell(value) -> str:
    if value is None or value == "":
        return "—"
    return str(value).replace("|", "\\|").replace("\n", " ")


def rank_records(rows):
    rows.sort(key=lambda r: (r["score"] is None,
                             -r["score"] if r["score"] is not None else 0,
                             r["cv_id"]))
    previous_score = None
    previous_rank = None
    for idx, row in enumerate(rows, start=1):
        score = row["score"]
        if score is None:
            row["rank"] = None
        else:
            row["rank"] = previous_rank if score == previous_score else idx
            previous_score, previous_rank = score, row["rank"]
    return rows


def render_outputs(out, jobs, rows_by_job, run_label):
    rows_all = []
    md = [
        "# Classement expliqué des CV — TalentScope",
        f"Configuration d’extraction : **{run_label}**.",
        "Données : 30 CV anonymisés et 5 offres LinkedIn annotées et approuvées.",
        "Score déterministe sur 100 ; les dossiers non calculables sont hors classement.",
        "Les scores égaux reçoivent le même rang. Les explications utilisent les faits calculés "
        "et le catalogue de formation via MCP ; aucun appel LLM supplémentaire par offre.",
        "",
    ]
    for job in jobs:
        rows = rows_by_job[job.job_id]
        rows_all.extend(rows)
        md.extend([
            f"## {job.title}",
            f"Référence académique : `{job.job_id}`",
            "Compétences requises : " + ", ".join(job.required_skills),
            f"Minimum numérique utilisé : {job.min_years_experience:g} an(s).",
            "",
            "| Rang | CV | Score /100 | Compétences | Années | Recommandation | Compétences non trouvées |",
            "|---:|---|---:|---|---:|---|---|",
        ])
        for r in rows:
            cols = [r["rank"], r["cv_id"], r["score"],
                    f'{r["matched"]}/{r["required"]}' if r["matched"] is not None else None,
                    r["years"], r["decision"], r["missing"]]
            md.append("| " + " | ".join(markdown_cell(c) for c in cols) + " |")
        md.append("")
        md.append("### Explications détaillées — trois premiers et revue humaine")
        for r in rows:
            if (r["rank"] is not None and r["rank"] <= 3) or r["decision"] == "revue_humaine":
                md.append(f"**{r['cv_id']} — rang {markdown_cell(r['rank'])}**")
                md.append(str(r["explanation"]).replace("\n", "  \n"))
                md.append("")
    md_path = out / "classement_linkedin.md"
    csv_path = out / "classement_linkedin.csv"
    md_path.write_text("\n".join(md), encoding="utf-8")
    fields=["job_id","job_title","cv_id","category","rank","score","matched",
            "required","years","decision","missing","extraction_status","training_source","explanation"]
    with csv_path.open("w", encoding="utf-8-sig", newline="") as file:
        writer=csv.DictWriter(file,fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows_all)
    return md_path, csv_path


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--delay",type=float,default=5,help="Seconds between new model calls")
    parser.add_argument("--retry-failed",action="store_true",help="Retry saved parsing failures")
    args=parser.parse_args()
    if args.delay < 0:
        parser.error("delay must be nonnegative")

    from cvscreen import config
    from cvscreen.anonymize import anonymize
    from cvscreen.extraction import ExtractionError, make_extractor
    from cvscreen.graph import build_graph, screen
    from cvscreen.llm import get_llm
    from cvscreen.mcp_client import get_training
    from cvscreen.normalize import normalize_skill
    from cvscreen.schemas import CV, JobOffer

    cvs=json.loads((config.DATA_DIR/"cvs.json").read_text(encoding="utf-8-sig"))
    raw_jobs=json.loads((config.DATA_DIR/"jobs_linkedin_verified.json").read_text(encoding="utf-8-sig"))
    if len(cvs)!=30 or len({c["cv_id"] for c in cvs})!=30:
        raise RuntimeError("Expected 30 uniquely identified CVs")
    if len(raw_jobs)!=5 or len({j["job_id"] for j in raw_jobs})!=5 or not all(j.get("validated") is True for j in raw_jobs):
        raise RuntimeError("Expected five approved LinkedIn offers. Run the annotation import first.")
    jobs=[JobOffer(**{k:j[k] for k in ("job_id","title","required_skills","description","min_years_experience","category")})
          for j in raw_jobs]
    out=config.OUTPUT_DIR/"ranking_linkedin"
    out.mkdir(parents=True, exist_ok=True)
    cache_path=out/"extractions_v1_large.json"
    cache=json.loads(cache_path.read_text(encoding="utf-8")) if cache_path.exists() else {}
    model_spec=config.MODELS["large"]
    prompt_key="v1"
    extractor=None
    for i, cv in enumerate(cvs,1):
        cid=cv["cv_id"]
        text=anonymize(cv["text"])
        fingerprint=hashlib.sha256((model_spec+"\n"+prompt_key+"\n"+text).encode()).hexdigest()
        entry=cache.get(cid)
        if entry and entry.get("fingerprint")==fingerprint and ("cv" in entry or not args.retry_failed):
            print(f"[{i}/30] {cid} : cache",flush=True)
            continue
        if extractor is None:
            extractor=make_extractor(get_llm("large"), prompt_key,
                                     max_parse_retries=2, max_rate_retries=0)
        print(f"[{i}/30] {cid} : extraction V1 Large",flush=True)
        try:
            extracted=extractor(text)
            # Keep only the fields needed for scoring, not raw text or full employment history.
            cache[cid]={"fingerprint":fingerprint,"cv":{
                "competences":extracted.competences,
                "annees_experience":extracted.annees_experience,
            }}
            print(f"  OK : {len(extracted.competences)} compétences",flush=True)
        except ExtractionError as exc:
            error,status=sanitized_error(exc)
            if status in (401,403,429,500,502,503,504) or "RateLimit" in error:
                print(f"  Interruption {error} / {status}. Les extractions réussies sont sauvegardées.")
                print("Relancez la même commande après résolution du problème ou réinitialisation du quota.")
                return 2
            cache[cid]={"fingerprint":fingerprint,"error":error}
            print(f"  Échec : {error}; revue humaine sans score",flush=True)
        write_json(cache_path,cache)
        if args.delay and i<len(cvs):
            time.sleep(args.delay)

    print("Préparation du catalogue MCP…",flush=True)
    all_skills=sorted({normalize_skill(s) for job in jobs for s in job.required_skills if normalize_skill(s)})
    try:
        training=get_training(all_skills)
        def provide(skills):
            return {s:training[s] for s in skills if s in training},"mcp"
    except Exception:
        def provide(skills):
            raise RuntimeError("Catalogue MCP indisponible")

    def cached_cv(cid):
        entry=cache[cid]
        if "cv" not in entry:
            raise ExtractionError(entry.get("error","Extraction indisponible"))
        return CV(**entry["cv"])

    graph=build_graph(cached_cv, training_provider=provide)
    rows_by_job={}
    for job in jobs:
        rows=[]
        for c in cvs:
            st=screen(graph,c["cv_id"],job)
            score=st.get("score")
            aid=st.get("analysis") or {}
            rows.append({
                "job_id":job.job_id,"job_title":job.title,
                "cv_id":c["cv_id"],"category":c.get("category"),
                "score":score["score"] if score else None,
                "matched":len(score["matched_skills"]) if score else None,
                "required":len(job.required_skills),
                "years":score["years_experience"] if score else None,
                "decision":st["decision"],
                "missing":", ".join(score["missing_skills"]) if score else None,
                "extraction_status":"ok" if score else "failed",
                "training_source":aid.get("training_source","not_needed"),
                "explanation":st["explanation"],
            })
        rows_by_job[job.job_id]=rank_records(rows)
        print(f"{job.title} : {len(rows)} analyses, {sum(r['score'] is not None for r in rows)} scores calculés",flush=True)
    md,csv_out=render_outputs(out,jobs,rows_by_job,model_spec+" / "+prompt_key)
    print("Classement Markdown :",md)
    print("Classement CSV :",csv_out)
    print("150 comparaisons; aucun dossier sans score n’est classé.")
    return 0


if __name__=="__main__":
    raise SystemExit(main())
