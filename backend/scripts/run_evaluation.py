"""Évalue l'extraction des compétences : 2 prompts × 2 modèles = 4 expériences.

    python scripts/run_evaluation.py --mode local        # tableau F1 local (cache disque)
    python scripts/run_evaluation.py --mode langsmith    # 4 expériences dans LangSmith
    python scripts/run_evaluation.py --mode both --delay 2
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from cvscreen import config  # noqa: E402
from cvscreen.evaluation import CONFIGS, load_gold, rows_to_markdown, run_langsmith, run_local  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["local", "langsmith", "both"], default="local")
    ap.add_argument("--configs", nargs="+", default=CONFIGS)
    ap.add_argument("--delay", type=float, default=float(__import__("os").getenv("REQUEST_DELAY", 0)))
    a = ap.parse_args()

    cvs = json.loads((config.DATA_DIR / "cvs.json").read_text(encoding="utf-8"))
    gold = load_gold()
    if a.mode in ("local", "both"):
        rows = run_local(a.configs, cvs, gold, a.delay)
        md = rows_to_markdown(rows)
        (config.OUTPUT_DIR / "f1_par_configuration.md").write_text(md, encoding="utf-8")
        print(md)
    if a.mode in ("langsmith", "both"):
        run_langsmith(a.configs, cvs, gold, delay=a.delay)
        print("Expériences créées : ouvrez LangSmith > Datasets & Experiments > cv-skills-extraction")


if __name__ == "__main__":
    main()
