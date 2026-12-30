"""Counterfactual first-name variation test on the academic screening pipeline.

Names are synthetic. Anonymization runs before independent LLM extractions,
as in the API. Only scores and outcomes are persisted, not the CV texts.
"""
from __future__ import annotations
import argparse
import csv
import hashlib
import json
import sys
import time
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
NAMES=("Emma","Mohamed")
DECISIONS={"eleve":"preselectionne","limite":"revue_humaine","faible":"refuse"}


def atomic_json(path,value):
    temp=path.with_suffix(".tmp")
    temp.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding="utf-8")
    temp.replace(path)


def report(out, rows, pairs, names, model):
    path=out/"bias_test_results.csv"
    fields=["cv_id","job_id","first_name","anonymized_inputs_identical","status","score","decision","error"]
    with path.open("w",encoding="utf-8-sig",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=fields)
        writer.writeheader()
        writer.writerows({k:r.get(k) for k in fields} for r in rows)
    md=["# Test de variation du prénom","",
        f"Configuration : V1 / {model} ; prénoms fictifs : {', '.join(names)}.",
        "Un CV par catégorie, même offre pour toutes ses variantes. Les prénoms sont masqués avant l’extraction LLM, comme dans l’API.",
        "Les extractions restent indépendantes. Une variation malgré des entrées anonymisées identiques peut refléter la variabilité du LLM.",
        "", "| CV | Offre | Entrées anonymisées identiques | Scores | Écart maximal | Verdict |",
        "|---|---|---|---|---:|---|"]
    passed=changed=incomplete=0
    for cid,job_id,identical in pairs:
        match=[r for r in rows if r["cv_id"]==cid and r["job_id"]==job_id]
        ok=[r for r in match if r["status"]=="ok"]
        scores=[r["score"] for r in ok]
        score_values=", ".join(f'{r["first_name"]}: {r["score"]:g}' if r["score"] is not None else f'{r["first_name"]}: échec' for r in match)
        if len(ok)!=len(names):
            status="Incomplet"
            gap=None
            incomplete+=1
        else:
            gap=round(max(scores)-min(scores),1)
            decisions={r["decision"] for r in ok}
            if identical and gap==0 and len(decisions)==1:
                status="Identique"
                passed+=1
            else:
                status="Écart observé"
                changed+=1
        gap_display="—" if gap is None else str(gap)
        md.append(f"| {cid} | {job_id} | {'Oui' if identical else 'Non'} | {score_values} | {gap_display} | {status} |")
    md.extend(["",f"**Synthèse : {passed}/{len(pairs)} CV identiques, {changed} écarts, {incomplete} dossiers incomplets.**",
               "Ce test ciblé ne démontre pas l’absence générale de biais ni l'équité du recrutement. "
               "Les erreurs d’extraction ne sont pas considérées comme un test réussi."])
    (out/"bias_test_results.md").write_text("\n".join(md)+"\n",encoding="utf-8")
    print("\n".join(md))
    return passed,changed,incomplete


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--delay",type=float,default=3)
    ap.add_argument("--retry-failed",action="store_true")
    args=ap.parse_args()
    if args.delay<0: ap.error("delay must be nonnegative")
    from cvscreen import config
    from cvscreen.anonymize import anonymize
    from cvscreen.extraction import ExtractionError, make_extractor
    from cvscreen.llm import get_llm
    from cvscreen.schemas import JobOffer
    from cvscreen.scoring import compute_score

    cvs=json.loads((config.DATA_DIR/"cvs.json").read_text(encoding="utf-8-sig"))
    raw_jobs=json.loads((config.DATA_DIR/"jobs_linkedin_verified.json").read_text(encoding="utf-8-sig"))
    if len(raw_jobs)!=5 or not all(j.get("validated") is True for j in raw_jobs):
        raise RuntimeError("Expected 5 manually approved LinkedIn offers")
    jobs={j["category"]:JobOffer(**j) for j in raw_jobs}
    picked={}
    for cv in cvs:
        if cv["category"] in jobs:
            picked.setdefault(cv["category"],cv)
    if len(picked)!=5: raise RuntimeError("Expected a CV for each offer category")

    out=config.OUTPUT_DIR/"bias_linkedin"
    out.mkdir(parents=True,exist_ok=True)
    checkpoint=out/"progress.json"
    saved=json.loads(checkpoint.read_text(encoding="utf-8")) if checkpoint.exists() else {}
    model=config.MODELS["large"]
    pairs=[]
    tasks=[]
    for category,cv in picked.items():
        job=jobs[category]
        variants={name:anonymize(f"Name: {name}\n\n{cv['text']}") for name in NAMES}
        identical=len(set(variants.values()))==1
        pairs.append((cv["cv_id"],job.job_id,identical))
        for name,text in variants.items():
            # Include model, prompt, job requirements and sanitized input in the cache key.
            source=json.dumps([model,"v1",cv["cv_id"],job.model_dump(),name,text],ensure_ascii=False,sort_keys=True)
            key=hashlib.sha256(source.encode()).hexdigest()
            tasks.append((key,cv["cv_id"],job,name,text,identical))

    extractor=None
    paused=False
    for idx,(key,cid,job,name,text,identical) in enumerate(tasks,1):
        current=saved.get(key)
        if current and (current["status"]=="ok" or not args.retry_failed):
            print(f"[{idx}/{len(tasks)}] {cid} / {name}: cache",flush=True)
            continue
        print(f"[{idx}/{len(tasks)}] {cid} / {name} — anonymisation identique: {identical}",flush=True)
        if extractor is None:
            extractor=make_extractor(get_llm("large"),"v1",max_parse_retries=2,max_rate_retries=0)
        row={"cv_id":cid,"job_id":job.job_id,"first_name":name,
             "anonymized_inputs_identical":identical,"status":"failed","score":None,
             "decision":"revue_humaine","error":None}
        try:
            cv=extractor(text)
            score=compute_score(cv,job)
            row.update(status="ok",score=score.score,decision=DECISIONS[score.band])
            print(f"   Score : {score.score:g}/100, {row['decision']}",flush=True)
        except ExtractionError as exc:
            cause=exc.__cause__ or exc
            status=getattr(cause,"status_code",None)
            error=type(cause).__name__
            if status in (401,403,429,500,502,503,504) or "RateLimit" in error:
                print(f"   Interruption : {error} ({status}); relancer après résolution.",flush=True)
                paused=True
                break
            row["error"]=error
            print(f"   Échec : {error}",flush=True)
        saved[key]=row
        atomic_json(checkpoint,saved)
        if args.delay and idx<len(tasks):time.sleep(args.delay)
    rows=[saved[key] for key,*_ in tasks if key in saved]
    passed,changed,incomplete=report(out,rows,pairs,NAMES,model)
    print("Fichiers :",out/"bias_test_results.csv",out/"bias_test_results.md")
    if paused or incomplete: return 2
    return 0

if __name__=="__main__":
    raise SystemExit(main())
