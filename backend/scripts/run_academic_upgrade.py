"""Fresh 2 x 2 extraction evaluation; preserves older results and uses a new LangSmith dataset."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["local","langsmith","both"], default="local")
    parser.add_argument("--delay", type=float, default=2)
    args = parser.parse_args()
    from cvscreen import config
    from cvscreen.evaluation import CONFIGS, load_gold, run_local, run_langsmith, rows_to_markdown
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    out_dir = config.OUTPUT_DIR / f"upgrade-{stamp}"
    cvs = json.loads((config.DATA_DIR/"cvs.json").read_text(encoding="utf-8"))
    gold = load_gold()
    assert len(cvs)==30 and len(gold)==15, "Expected 30 CVs and 15 annotated CVs"
    if args.mode in ("local", "both"):
        rows = run_local(CONFIGS, cvs, gold, args.delay, out_dir=out_dir)
        report = rows_to_markdown(rows)
        (out_dir/"f1_par_configuration.md").write_text(report, encoding="utf-8")
        print(report)
        print("Results:", out_dir)
    if args.mode in ("langsmith", "both"):
        if not os.getenv("LANGSMITH_API_KEY"):
            raise RuntimeError("LANGSMITH_API_KEY missing")
        name = f"cv-skills-extraction-upgrade-{stamp}"
        run_langsmith(CONFIGS, cvs, gold, dataset_name=name, delay=args.delay)
        print("LangSmith dataset:", name)
if __name__ == "__main__":
    main()
