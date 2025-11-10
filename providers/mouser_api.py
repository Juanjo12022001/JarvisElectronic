import os
from typing import Any, Dict, List
import requests
from .base import normalize_item


def has_credentials() -> bool:
    return bool(os.getenv("MOUSER_API_KEY"))


def search_by_keyword(query: str, limit: int = 5) -> List[Dict[str, Any]]:
    """
    Búsqueda por palabra clave en Mouser API.
    Requiere solicitar 'MOUSER_API_KEY' (API de búsqueda).
    Esta implementación es un stub que valida credenciales y describe el siguiente paso.
    """
    if not has_credentials():
        return [{
            "error": "Falta MOUSER_API_KEY en .env",
            "action": "Solicita la clave de búsqueda en Mouser y agrégala al .env",
        }]

    # Nota: La implementación real requiere llamar al endpoint de búsqueda de Mouser con la API key.
    placeholder = normalize_item(
        distributor="Mouser",
        title=f"[SIMULADO] Resultados para '{query}'",
        url=None,
        description="Llama al endpoint de búsqueda de Mouser con la API key y mapea campos.",
    )
    return [placeholder]

