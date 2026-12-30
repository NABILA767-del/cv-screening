"""Anonymisation par règles (regex). Supprime : e-mails, téléphones, URL, adresses postales,
âge / date de naissance, champs d'identité (nom, genre, état civil, nationalité...).
Optionnel : masquage des noms de personnes avec spaCy (PERSON) si le modèle est installé."""
from __future__ import annotations

import re

_FLAGS = re.I

RULES: list[tuple[re.Pattern, str]] = [
    (re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"), "[EMAIL]"),
    (re.compile(r"(?:https?://|www\.)\S+|linkedin\.com/\S+", _FLAGS), "[URL]"),
    # téléphones : +33 6 12 34 56 78, 06 12 34 56 78, (555) 123-4567, 555-123-4567
    (re.compile(r"\+\d[\d\s().-]{8,}\d"), "[TEL]"),
    (re.compile(r"(?<!\d)0\d(?:[ .-]?\d{2}){4}(?!\d)"), "[TEL]"),
    (re.compile(r"(?<!\d)\(?\d{3}\)?[\s.-]\d{3}[\s.-]\d{4}(?!\d)"), "[TEL]"),
    # âge / date de naissance
    (re.compile(r"\b(?:age|âge)\s*[:\-]?\s*\d{2}\b", _FLAGS), "[AGE]"),
    (re.compile(r"\b\d{2}\s*(?:years?[ -]old|yrs old)\b", _FLAGS), "[AGE]"),
    (re.compile(r"\b(?:date of birth|dob|born on|born|date de naissance|née? le)\b\s*[:\-]?\s*"
                r"(?:\d{1,2}[/.\-]\d{1,2}[/.\-]\d{2,4}|\d{1,2}\s+[A-Za-zéû]+\s+\d{4}|[A-Za-z]+\s+\d{1,2},?\s+\d{4}|\d{4})?", _FLAGS), "[NAISSANCE]"),
    # champs d'identité explicites
    (re.compile(r"(?<!company )(?<!school )(?<!file )\b(?:full name|first name|last name|name|nom|prénom|prenom|gender|sex|sexe|marital status|"
                r"nationality|nationalité|religion)\s*:\s*[A-Za-zÀ-ÿ'’ -]{1,40}", _FLAGS), "[IDENTITE]"),
    # adresses postales (US/FR simples)
    (re.compile(r"\b\d{1,5}\s+(?:[A-Z][\w'-]+\s+){1,3}(?:Street|St|Avenue|Ave|Road|Rd|Boulevard|Blvd|Lane|Ln|Drive|Dr|"
                r"Court|Ct|Way|Place|Pl)\b\.?"), "[ADRESSE]"),
    (re.compile(r"\b\d{1,3}\s*(?:bis\s+)?(?:rue|avenue|av\.|boulevard|bd|chemin|impasse|allée)\s+[\wÀ-ÿ' -]{2,40}", _FLAGS), "[ADRESSE]"),
    (re.compile(r"\b[A-Z]{2}\s+\d{5}(?:-\d{4})?\b"), "[CP]"),
]

_nlp = None


def mask_person_names(text: str) -> str:
    """Optionnel : remplace les entités PERSON (spaCy, modèle en_core_web_sm). Sans effet si absent."""
    global _nlp
    try:
        if _nlp is None:
            import spacy
            _nlp = spacy.load("en_core_web_sm", disable=["parser", "lemmatizer"])
    except Exception:  # spaCy ou modèle absent
        return text
    doc = _nlp(text)
    out, last = [], 0
    for ent in doc.ents:
        if ent.label_ == "PERSON":
            out.append(text[last:ent.start_char])
            out.append("[NOM]")
            last = ent.end_char
    out.append(text[last:])
    return "".join(out)


def anonymize(text: str, use_ner: bool = False) -> str:
    for pattern, repl in RULES:
        text = pattern.sub(repl, text)
    if use_ner:
        text = mask_person_names(text)
    return re.sub(r"[ \t]{2,}", " ", text).strip()
