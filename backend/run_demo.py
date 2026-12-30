import os, time, json, logging

os.environ["REQUEST_DELAY"] = "6"
os.environ["LANGSMITH_TRACING"] = "false"

for n in ["langsmith", "langsmith.client", "langchain", "langchain_core"]:
    logging.getLogger(n).setLevel(logging.CRITICAL)
    logging.getLogger(n).propagate = False

from cvscreen.schemas import JobOffer
from cvscreen.llm import get_llm
from cvscreen.extraction import make_extractor
from cvscreen.graph import build_graph, screen

cvs  = json.load(open("data/cvs.json", encoding="utf-8"))
jobs = [JobOffer(**j) for j in json.load(open("data/jobs.json", encoding="utf-8"))]

extractor = make_extractor(get_llm("groq:openai/gpt-oss-120b"), "v2")
graph = build_graph(extractor)

for c in cvs[::6][:5]:
    job = next(j for j in jobs if j.category == c["category"])
    st = screen(graph, c["text"], job)
    score_val = st["score"]["score"] if isinstance(st.get("score"), dict) else st.get("score")
    print(f"{c['cv_id']} | {job.job_id:<14} | score {score_val} | {st.get('decision')} | err={st.get('extraction_error')}")
    time.sleep(6)
