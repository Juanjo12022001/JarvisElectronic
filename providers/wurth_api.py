from typing import Any, Dict, List
from .base import normalize_item


def has_credentials() -> bool:
    # No hay una API pública documentada; este stub permite extender si se habilita
    return False


def search_by_keyword(query: str, limit: int = 5) -> List[Dict[str, Any]]:
    """
    Placeholder para Würth Elektronik. Actualmente no hay API pública documentada.
    Se puede implementar vía acuerdos B2B o scraping controlado (respetando TOS).
    """
    placeholder = normalize_item(
        distributor="Würth Elektronik",
        title=f"[SIMULADO] Resultados para '{query}'",
        url=None,
        description="No hay API pública conocida; considerar catálogos WE-Online o acuerdos B2B.",
    )
    return [placeholder]

