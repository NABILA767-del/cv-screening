"""Petit agent à outils (boucle tool-calling écrite à la main : indépendante des versions de LangChain)."""
from __future__ import annotations

import json

from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool

from . import config
from .tools import suggere_formation


@tool
def liste_competences_requises(job_id: str) -> str:
    """Retourne les compétences obligatoires d'une offre (job_id lu dans data/jobs.json)."""
    path = config.DATA_DIR / "jobs.json"
    if not path.exists():
        return "Fichier data/jobs.json introuvable."
    for job in json.loads(path.read_text(encoding="utf-8")):
        if job["job_id"] == job_id:
            return f"{job['title']} : " + ", ".join(job["required_skills"])
    return f"Offre inconnue : {job_id}"


TOOLS = [suggere_formation, liste_competences_requises]
SYSTEM = ("Tu es un assistant RH. Pour proposer des formations, appelle l'outil suggere_formation "
          "pour chaque compétence manquante. Réponds en français, de façon concise, sans jamais "
          "mentionner de caractéristique personnelle du candidat.")


def run_agent(llm, question: str, max_steps: int = 5) -> str:
    tool_map = {t.name: t for t in TOOLS}
    llm_t = llm.bind_tools(TOOLS)
    messages = [SystemMessage(SYSTEM), HumanMessage(question)]
    for _ in range(max_steps):
        ai = llm_t.invoke(messages)
        messages.append(ai)
        if not ai.tool_calls:
            return ai.content
        for call in ai.tool_calls:
            result = tool_map[call["name"]].invoke(call["args"])
            messages.append(ToolMessage(content=str(result), tool_call_id=call["id"]))
    return "Limite d'étapes atteinte sans réponse finale."
