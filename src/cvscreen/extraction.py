"""Chaîne d'extraction : prompt | LLM | PydanticOutputParser, avec retry.

- Retry « format » : si le JSON est invalide, on relance en renvoyant l'erreur au modèle.
- Retry « quota » : back-off exponentiel sur les erreurs 429 / rate limit.
"""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Callable

from langchain_core.exceptions import OutputParserException
from langchain_core.output_parsers import PydanticOutputParser

from . import config
from .prompts import get_prompt
from .schemas import CV


class ExtractionError(RuntimeError):
    """L'extraction a échoué après tous les essais (le dossier ira en revue humaine)."""


def _is_rate_limit(exc: Exception) -> bool:
    text = f"{type(exc).__name__} {exc}".lower()
    return "ratelimit" in text or "rate limit" in text or "429" in text or "rate_limit" in text


def make_extractor(llm, prompt_version: str = "v2", max_parse_retries: int = 2,
                   max_rate_retries: int = 5, tags: list[str] | None = None,
                   metadata: dict | None = None) -> Callable[[str], CV]:
    parser = PydanticOutputParser(pydantic_object=CV)
    prompt = get_prompt(prompt_version).partial(format_instructions=parser.get_format_instructions())
    chain = prompt | llm | parser
    run_cfg = {"tags": tags or [f"prompt:{prompt_version}"],
               "metadata": {"prompt_version": prompt_version, **(metadata or {})}}

    def extract(cv_text: str) -> CV:
        text = cv_text[: config.MAX_CV_CHARS]
        feedback, parse_fail, rate_fail = "", 0, 0
        while True:
            try:
                return chain.invoke({"cv_text": text, "feedback": feedback}, config=run_cfg)
            except OutputParserException as exc:
                parse_fail += 1
                if parse_fail > max_parse_retries:
                    raise ExtractionError(f"Sortie invalide après {parse_fail} essais : {str(exc)[:200]}") from exc
                feedback = ("\nTa réponse précédente était invalide (" + str(exc)[:300].replace("\n", " ") +
                            "). Réponds UNIQUEMENT avec un JSON valide conforme au schéma.")
            except Exception as exc:  # noqa: BLE001
                if _is_rate_limit(exc) and rate_fail < max_rate_retries:
                    time.sleep(min(60, 5 * 2 ** rate_fail))
                    rate_fail += 1
                    continue
                raise ExtractionError(f"Erreur LLM : {type(exc).__name__}: {str(exc)[:200]}") from exc

    return extract


def extract_many(items: list[dict], extractor: Callable[[str], CV], cache_path: Path | None = None,
                 delay: float = 0.0) -> dict[str, dict]:
    """Extrait chaque CV (items : {cv_id, text}) ; reprend depuis le cache disque s'il existe."""
    cache: dict[str, dict] = {}
    if cache_path and cache_path.exists():
        cache = json.loads(cache_path.read_text(encoding="utf-8"))
    for it in items:
        cid = it["cv_id"]
        if cid in cache and "error" not in cache[cid]:
            continue
        try:
            cache[cid] = extractor(it["text"]).model_dump()
        except ExtractionError as exc:
            cache[cid] = {"error": str(exc)}
        if cache_path:
            cache_path.parent.mkdir(parents=True, exist_ok=True)
            cache_path.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")
        if delay:
            time.sleep(delay)
    return cache
