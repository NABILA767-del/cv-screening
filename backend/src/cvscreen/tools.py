"""Compatibility wrapper: tool invocations go through MCP."""
from langchain_core.tools import tool
from .training_catalog import TRAINING_MAP, lookup_training

@tool
def suggere_formation(competence_manquante: str) -> str:
    """Suggère une formation via le serveur MCP."""
    from .mcp_client import get_training
    return get_training([competence_manquante]).get(competence_manquante, "Formation indisponible")
