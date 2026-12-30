"""Évaluation de l'extraction des compétences : précision, rappel, F1 (local + LangSmith)."""
from __future__ import annotations

import json
from pathlib import Path

from . import config
from .extraction import extract_many, make_extractor
from .llm import get_llm
from .normalize import skill_key

CONFIGS = [f"{p}_{m}" for p in ("v1", "v2") for m in ("small", "large")]  # 2 prompts × 2 modèles


def parse_config(name: str) -> tuple[str, str]:
    prompt, _, model = name.partition("_")
    return prompt, model


def to_set(skills) -> set[str]:
    return {s for s in (skill_key(x) for x in (skills or [])) if s}


def prf1(pred: set[str], gold: set[str]) -> dict:
    tp, fp, fn = len(pred & gold), len(pred - gold), len(gold - pred)
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * p * r / (p + r) if p + r else 0.0
    return {"tp": tp, "fp": fp, "fn": fn, "precision": p, "recall": r, "f1": f1}


def load_gold(path: Path | None = None) -> dict[str, dict]:
    path = path or config.DATA_DIR / "annotations.json"
    if not path.exists():
        raise FileNotFoundError(
            f"{path} introuvable. Copiez data/annotations_template.json vers data/annotations.json "
            "après avoir VÉRIFIÉ et corrigé les 15 annotations à la main.")
    return {a["cv_id"]: a for a in json.loads(path.read_text(encoding="utf-8"))}


def score_config(preds: dict[str, dict], gold: dict[str, dict]) -> dict:
    """preds : cv_id -> CV (dict) ou {"error": ...}. Micro = on somme tp/fp/fn ; macro = moyenne des F1."""
    tp = fp = fn = 0
    f1s, year_errs, failures = [], [], 0
    for cid, g in gold.items():
        p = preds.get(cid, {"error": "absent"})
        if "error" in p:
            failures += 1
            pred_set = set()
        else:
            pred_set = to_set(p.get("competences"))
        m = prf1(pred_set, to_set(g["skills"]))
        tp, fp, fn = tp + m["tp"], fp + m["fp"], fn + m["fn"]
        f1s.append(m["f1"])
        if "error" not in p and p.get("annees_experience") is not None and g.get("years_experience") is not None:
            year_errs.append(abs(p["annees_experience"] - g["years_experience"]))
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * p * r / (p + r) if p + r else 0.0
    return {"precision": round(p, 3), "recall": round(r, 3), "f1_micro": round(f1, 3),
            "f1_macro": round(sum(f1s) / len(f1s), 3) if f1s else 0.0,
            "years_mae": round(sum(year_errs) / len(year_errs), 2) if year_errs else None,
            "failures": failures, "n": len(gold)}


def run_local(configs: list[str], cvs: list[dict], gold: dict[str, dict], delay: float = 0.0,
              out_dir: Path | None = None) -> list[dict]:
    """Exécute chaque configuration sur les CV annotés (cache disque) et renvoie un tableau de résultats."""
    out_dir = out_dir or config.OUTPUT_DIR
    items = [c for c in cvs if c["cv_id"] in gold]
    rows = []
    for name in configs:
        prompt, model = parse_config(name)
        extractor = make_extractor(get_llm(model), prompt, tags=[f"config:{name}"], metadata={"model": model})
        preds = extract_many(items, extractor, out_dir / "extractions" / f"{name}.json", delay)
        rows.append({"config": name, **score_config(preds, gold)})
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "f1_par_configuration.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
    return rows


def rows_to_markdown(rows: list[dict]) -> str:
    head = "| Configuration | Précision | Rappel | F1 (micro) | F1 (macro) | Erreur moy. années | Échecs |\n|---|---|---|---|---|---|---|\n"
    return head + "\n".join(
        f"| {r['config']} | {r['precision']} | {r['recall']} | {r['f1_micro']} | {r['f1_macro']} | "
        f"{r['years_mae']} | {r['failures']}/{r['n']} |" for r in rows)


# ------------------------------- LangSmith ---------------------------------------------
def _ls_sets(outputs: dict, reference_outputs: dict):
    return to_set(outputs.get("skills")), to_set(reference_outputs.get("skills"))


def ls_precision(outputs: dict, reference_outputs: dict) -> dict:
    return {"key": "precision", "score": prf1(*_ls_sets(outputs, reference_outputs))["precision"]}


def ls_recall(outputs: dict, reference_outputs: dict) -> dict:
    return {"key": "recall", "score": prf1(*_ls_sets(outputs, reference_outputs))["recall"]}


def ls_f1(outputs: dict, reference_outputs: dict) -> dict:
    return {"key": "f1", "score": prf1(*_ls_sets(outputs, reference_outputs))["f1"]}


def ls_f1_micro(outputs: list[dict], reference_outputs: list[dict]) -> dict:
    """Évaluateur global (summary) : F1 micro sur tout le jeu de données."""
    tp = fp = fn = 0
    for o, r in zip(outputs, reference_outputs):
        m = prf1(to_set(o.get("skills")), to_set(r.get("skills")))
        tp, fp, fn = tp + m["tp"], fp + m["fp"], fn + m["fn"]
    p = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    return {"key": "f1_micro", "score": 2 * p * rec / (p + rec) if p + rec else 0.0}


def ensure_dataset(client, name: str, cvs: list[dict], gold: dict[str, dict]):
    if client.has_dataset(dataset_name=name):
        return
    ds = client.create_dataset(name, description="15 CV annotés (compétences, années d'expérience)")
    inputs = [{"cv_id": c["cv_id"], "cv_text": c["text"]} for c in cvs if c["cv_id"] in gold]
    outputs = [{"skills": gold[i["cv_id"]]["skills"], "years": gold[i["cv_id"]].get("years_experience")} for i in inputs]
    try:
        client.create_examples(dataset_id=ds.id, examples=[{"inputs": i, "outputs": o} for i, o in zip(inputs, outputs)])
    except TypeError:  # anciennes versions du SDK
        client.create_examples(inputs=inputs, outputs=outputs, dataset_id=ds.id)


def run_langsmith(configs: list[str], cvs: list[dict], gold: dict[str, dict],
                  dataset_name: str = "cv-skills-extraction", delay: float = 0.0):
    """Une expérience LangSmith par configuration (prompt × modèle). Résultats visibles dans l'interface."""
    import time

    from langsmith import Client, evaluate

    ensure_dataset(Client(), dataset_name, cvs, gold)
    for name in configs:
        prompt, model = parse_config(name)
        extractor = make_extractor(get_llm(model), prompt, tags=[f"config:{name}"], metadata={"model": model})

        def target(inputs: dict, _extract=extractor) -> dict:
            from .extraction import ExtractionError

            cv_id = inputs.get("cv_id", "unknown")

            print(f"[{name}] Processing {cv_id}...", flush=True)

            if delay:
                time.sleep(delay)

            try:
                cv = _extract(inputs["cv_text"])

                print(
                    f"[{name}] {cv_id} completed: "
                    f"{len(cv.competences)} skills extracted",
                    flush=True,
                )

                return {
                    "skills": cv.competences,
                    "years": cv.annees_experience,
                }

            except ExtractionError as exc:
                cause = exc.__cause__ or exc

                print(
                    f"[{name}] {cv_id} FAILED: "
                    f"{type(cause).__name__}",
                    flush=True,
                )

                return {
                    "skills": [],
                    "years": None,
                    "error": type(cause).__name__,
                }
        evaluate(target, data=dataset_name, evaluators=[ls_precision, ls_recall, ls_f1],
                 summary_evaluators=[ls_f1_micro], experiment_prefix=name,
                 metadata={"prompt": prompt, "model": config.MODELS.get(model, model)}, max_concurrency=1)
