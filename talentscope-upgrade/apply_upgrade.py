"""Run from cv-screening root: python path/to/apply_upgrade.py [--dry-run]."""
from __future__ import annotations
import argparse
import ast
from datetime import datetime
from pathlib import Path
import re
import shutil
import sys

HERE = Path(__file__).resolve().parent
ROOT = Path.cwd()
def fail(msg):
    raise RuntimeError(msg)

def read(rel):
    p = ROOT / rel
    if not p.is_file():
        fail(f"Missing {p}. Run this from your cv-screening root.")
    return p.read_text(encoding="utf-8-sig")

def once(s, old, new, label):
    if s.count(old) != 1:
        fail(f"Could not safely locate {label}; no files changed. Send the current file.")
    return s.replace(old, new, 1)

def patch_api(src):
    marker = "# Human verdicts are stored separately"
    if marker in src:
        return src
    ast.parse(src)
    required = ("class ScreenResponse", "def screen_by_job_endpoint", "def require_api_key",
                "screening_repository", "candidate_repository", "def lifespan")
    if not all(x in src for x in required):
        fail("api.py does not contain the expected SQLite version.")
    src = once(src, "from .database import init_db", "from .database import init_db\nfrom . import review as review_repository\nfrom .anonymize import anonymize", "API imports")
    src, n = re.subn(r"(?m)^(\s*)init_db\(\)\s*\n", r"\1init_db()\n\1review_repository.init_review_db()\n", src, count=1)
    if n != 1: fail("Could not locate database initialization")
    src = once(src, "class ScreenRequest(BaseModel):", (HERE/"api_provider.py.txt").read_text(encoding="utf-8")+"\nclass ScreenRequest(BaseModel):", "training provider")
    src = once(src, "    summary: Optional[str] = None", "    summary: Optional[str] = None\n    analysis: Optional[dict] = None", "response schema")
    src, n = re.subn(r"build_graph\(extractor,\s*summarizer\)", "build_graph(extractor, summarizer, training_provider=get_training_provider() if summarizer is not None else None)", src)
    if n != 2: fail("Expected two graph invocations in api.py")
    src, n = re.subn(r'req\.cv_text(?=\s*,)', 'anonymize(req.cv_text)', src)
    if n != 2: fail("Expected two CV inputs in api.py")
    src, n = re.subn(r'extracted=state\.get\("cv"\)', 'analysis=state.get("analysis"), extracted=state.get("cv")', src)
    if n != 2: fail("Expected two screening response objects")
    tree = ast.parse(src)
    endpoint = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "screen_by_job_endpoint")
    assignments = [n for n in ast.walk(endpoint) if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id=="saved_screening" for t in n.targets)]
    if len(assignments) != 1: fail("Could not locate saved screening assignment")
    assignment = assignments[0]
    lines = src.splitlines(keepends=True)
    indent = " " * assignment.col_offset
    lines.insert(assignment.end_lineno, indent + 'try:\n' + indent + '    review_repository.persist_analysis(saved_screening["id"], response.summary, response.analysis)\n' + indent + 'except Exception:\n' + indent + '    screening_repository.delete_screening(saved_screening["id"])\n' + indent + '    raise\n')
    src = "".join(lines) + "\n" + (HERE/"api_additions.py.txt").read_text(encoding="utf-8")
    ast.parse(src)
    return src

def patch_frontend(src):
    if "function HumanReview(" in src:
        return src
    if "function Result({ result: r })" not in src:
        # Accept the earlier equivalent prop name without losing the result variable.
        if "function Result({ r })" in src:
            src = src.replace("function Result({ r })", "function Result({ result: r })", 1)
            src = re.sub(r"<Result r=", "<Result result=", src)
        else:
            fail("Could not locate Result component in App.jsx")
    src = src.replace("<Result r=", "<Result result=")
    pattern = r'(import\s*\{[\s\S]*?)(\}\s*from\s*["\']\./api(?:\.js)?["\'];)'
    # Find the actual import by scanning individual imports rather than crossing imports.
    pattern = r'(import\s*\{[^{}]*)(\}\s*from\s*["\']\./api(?:\.js)?["\']\s*;)'
    def add_import(m):
        body = m.group(1).rstrip()
        if not body.endswith(","): body += ","
        return body + "\n  getScreeningReview,\n  submitScreeningReview,\n" + m.group(2)
    src, n = re.subn(pattern, add_import, src, count=1)
    if n != 1: fail("Could not locate frontend API imports")
    start = src.index("function Result(")
    before, tail = src[:start], src[start:]
    anchor = '      <p>{r.explanation || "Aucune explication fournie."}</p>'
    if anchor not in tail:
        fail("Could not locate result explanation in App.jsx")
    tail = once(tail, anchor, anchor+"\n"+(HERE/"frontend_analysis.jsx").read_text(encoding="utf-8"), "result explanation")
    return before + tail + "\n" + (HERE/"frontend_review.jsx").read_text(encoding="utf-8")

def patch_notebook(src):
    # Existing notebook remains compatible with the MCP-backed wrapper.
    import json
    nb = json.loads(src)
    for cell in nb.get("cells", []):
        if cell.get("cell_type") != "code":
            continue
        lines = cell.get("source", [])
        if isinstance(lines, str): lines = lines.splitlines(keepends=True)
        for i, line in enumerate(lines):
            if line.strip() == "%cd /content/cv-screening":
                lines[i] = "%cd /content/cv-screening\n%cd backend\n"
            elif ("pip install" in line or "%pip install" in line) and "langgraph" in line and "mcp" not in line:
                lines[i] = line.rstrip("\n") + ' "mcp>=1.20,<2"\n'
        cell["source"] = lines
    return json.dumps(nb, ensure_ascii=False, indent=1) + "\n"

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    changes = {}
    backend = ROOT / "backend/src/cvscreen"
    if not backend.is_dir() or not (ROOT/"frontend/src/App.jsx").is_file():
        fail("Run from cv-screening root (must contain backend and frontend).")
    # Explicitly require the existing DB/repositories. Never create or modify the SQLite file.
    for name in ("database.py", "repositories/jobs.py", "repositories/screenings.py", "repositories/candidates.py"):
        if not (backend/name).is_file(): fail(f"Missing existing backend file {name}")
    for p in sorted((HERE/"files").rglob("*")):
        if p.is_file() and p.suffix in {".py"}:
            changes[p.relative_to(HERE/"files").as_posix()] = p.read_text(encoding="utf-8")
    api_path = "backend/src/cvscreen/api.py"
    changes[api_path] = patch_api(read(api_path))
    requirements = read("backend/requirements.txt")
    if not re.search(r"(?m)^mcp\s*[<=>]", requirements):
        requirements += '\n# MCP protocol\nmcp>=1.20,<2\n'
    changes["backend/requirements.txt"] = requirements
    app_path = "frontend/src/App.jsx"
    changes[app_path] = patch_frontend(read(app_path))
    js_path = "frontend/src/api.js"
    js = read(js_path)
    if "function getScreeningReview(" not in js:
        if not re.search(r"\b(?:const|let|var)\s+api\s*=", js): fail("Could not locate axios API instance")
        js += "\n"+(HERE/"frontend_api.js.txt").read_text(encoding="utf-8")
    changes[js_path] = js
    css_path = "frontend/src/style.css"
    css = read(css_path)
    if "TalentScope explainability + reviewer panel" not in css:
        css += "\n"+(HERE/"frontend_upgrade.css").read_text(encoding="utf-8")
    changes[css_path] = css
    notebook = "backend/notebooks/colab_cv_screening.ipynb"
    if (ROOT/notebook).is_file():
        changes[notebook] = patch_notebook(read(notebook))
    anonymizer = "backend/src/cvscreen/anonymize.py"
    if (ROOT/anonymizer).is_file():
        value = read(anonymizer)
        changed = value.replace("years?[ -]old|ans|yrs old", "years?[ -]old|yrs old")
        if changed != value:
            changes[anonymizer] = changed
    # Protect the runtime database and make the Docker data directory writable.
    ignore = ROOT / ".gitignore"
    if ignore.is_file():
        value = read(".gitignore")
        if "backend/data/recruitment.db" not in value:
            value += "\n# Local SQLite data\nbackend/data/recruitment.db*\n"
        changes[".gitignore"] = value
    docker = "backend/Dockerfile"
    if (ROOT/docker).is_file():
        value = read(docker)
        if "mkdir -p /app/data" not in value and "RUN useradd --create-home appuser" in value:
            value = value.replace("RUN useradd --create-home appuser", "RUN mkdir -p /app/data && useradd --create-home appuser", 1)
            changes[docker] = value
    # Backup is in .git when present (not tracked); otherwise a sibling folder.
    backup_parent = ROOT/".git"/"talentscope-upgrades" if (ROOT/".git").is_dir() else ROOT.parent/(ROOT.name+"-backups")
    backup = backup_parent/datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    for name, content in changes.items():
        if name.endswith(".py"): ast.parse(content, filename=name)
    pending = {name: content for name, content in changes.items() if not (ROOT/name).exists() or read(name) != content}
    print("Changes:", len(pending))
    for name in pending: print(" -", name)
    if args.dry_run:
        print("Dry-run passed. No files changed.")
        return
    if not pending:
        print("Already installed.")
        return
    backup.mkdir(parents=True)
    modified, created = [], []
    try:
        for name in pending:
            path = ROOT/name
            if path.exists():
                copy = backup/name
                copy.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(path, copy)
                modified.append(name)
            else:
                created.append(name)
        (backup/"created_files.txt").write_text("\n".join(created), encoding="utf-8")
        for name, content in pending.items():
            path = ROOT/name
            path.parent.mkdir(parents=True, exist_ok=True)
            temporary = path.with_name(path.name+".upgrade-tmp")
            temporary.write_text(content, encoding="utf-8")
            temporary.replace(path)
    except Exception:
        for name in modified:
            shutil.copy2(backup/name, ROOT/name)
        for name in created:
            (ROOT/name).unlink(missing_ok=True)
        raise
    print("Upgrade installed. Backup:", backup)
    print("SQLite, .env, CV data, existing offers and original evaluation outputs unchanged.")

if __name__ == "__main__":
    try: main()
    except Exception as exc:
        print("Upgrade stopped:", exc, file=sys.stderr)
        sys.exit(1)
