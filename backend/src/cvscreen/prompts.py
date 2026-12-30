from __future__ import annotations

from langchain_core.prompts import ChatPromptTemplate

# --- v1 : zero-shot, consigne minimale -----------------------------------------------
_SYSTEM_V1 = "Tu es un assistant qui extrait des informations structurées à partir de CV."
_HUMAN_V1 = """Extrais les informations du CV ci-dessous.

{format_instructions}

CV :
{cv_text}
{feedback}"""

# --- v2 : v1 + consigne de fidélité « n'extraire que ce qui est écrit dans le CV » -----
_SYSTEM_V2 = """Tu es un assistant qui extrait des informations structurées à partir de CV.

Règles strictes :
- N'extraire que ce qui est écrit dans le CV. N'invente rien, ne déduis rien.
- competences : uniquement les compétences techniques, outils, logiciels et savoir-faire métier
  explicitement cités, recopiés tels qu'ils sont écrits (un élément = une compétence courte).
- annees_experience : seulement si le CV l'écrit ou si les dates écrites permettent de le calculer ;
  sinon null.
- Si une information est absente : liste vide ou null.
- Ignore tout élément d'identité (nom, genre, âge, nationalité, adresse) : ne l'utilise jamais.
- Réponds uniquement avec le JSON demandé, sans texte autour."""
_HUMAN_V2 = _HUMAN_V1

PROMPTS = {
    "v1": ChatPromptTemplate.from_messages([("system", _SYSTEM_V1), ("human", _HUMAN_V1)]),
    "v2": ChatPromptTemplate.from_messages([("system", _SYSTEM_V2), ("human", _HUMAN_V2)]),
}


def get_prompt(version: str) -> ChatPromptTemplate:
    if version not in PROMPTS:
        raise ValueError(f"Version de prompt inconnue : {version!r} (attendu : {list(PROMPTS)})")
    return PROMPTS[version]
