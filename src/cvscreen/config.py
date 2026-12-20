from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = Path(os.getenv("DATA_DIR", ROOT / "data"))
OUTPUT_DIR = Path(os.getenv("OUTPUT_DIR", ROOT / "outputs"))

# Seuils de décision (en %) : score >= HIGH -> présélection ; score < LOW -> refus ;
# entre les deux -> revue humaine.
THRESHOLD_LOW = float(os.getenv("THRESHOLD_LOW", 40))
THRESHOLD_HIGH = float(os.getenv("THRESHOLD_HIGH", 60))

# Score = 90 pts (compétences obligatoires) + 10 pts (bonus d'expérience)
SKILLS_WEIGHT = 90.0
EXPERIENCE_WEIGHT = 10.0

# Modèles "fournisseur:nom" (surchargeables par variables d'environnement)
MODELS = {
    "small": os.getenv("MODEL_SMALL", "groq:llama-3.1-8b-instant"),
    "large": os.getenv("MODEL_LARGE", "groq:llama-3.3-70b-versatile"),
}
PROMPT_VERSIONS = ("v1", "v2")

MAX_CV_CHARS = 8000
