from __future__ import annotations

from . import config


def get_llm(model_key: str, temperature: float = 0.0):
    """model_key : « small », « large » ou directement « fournisseur:modèle »."""
    spec = config.MODELS.get(model_key, model_key)
    provider, _, name = spec.partition(":")
    if provider == "groq":
        from langchain_groq import ChatGroq
        return ChatGroq(model=name, temperature=temperature, max_retries=2)
    if provider == "openai":
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(model=name, temperature=temperature)
    if provider == "google":
        from langchain_google_genai import ChatGoogleGenerativeAI
        return ChatGoogleGenerativeAI(model=name, temperature=temperature)
    raise ValueError(f"Fournisseur inconnu dans {spec!r} (attendu : groq:, openai:, google:)")
