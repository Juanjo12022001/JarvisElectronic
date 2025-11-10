import os
from typing import Any, Dict, List
import requests
from .base import normalize_item


def has_credentials() -> bool:
    return bool(os.getenv("DIGIKEY_CLIENT_ID") and os.getenv("DIGIKEY_CLIENT_SECRET"))


def search_by_keyword(query: str, limit: int = 5) -> List[Dict[str, Any]]:
    """
    Búsqueda por palabra clave en Digi-Key API.
    Requiere registro en https://developer.digikey.com/ y flujo OAuth2 para token.
    Esta implementación es un stub que valida credenciales y describe el siguiente paso.
    """
    if not has_credentials():
        return [{
            "error": "Faltan credenciales DIGIKEY_CLIENT_ID/DIGIKEY_CLIENT_SECRET en .env",
            "action": "Registra una app en Digi-Key Developer Portal y agrega las variables al .env",
        }]

    # Nota: La implementación real requiere obtener un access_token OAuth2 y llamar al endpoint de búsqueda.
    # Aquí devolvemos un resultado simulado/placeholder para mantener el flujo.
    placeholder = normalize_item(
        distributor="Digi-Key",
        title=f"[SIMULADO] Resultados para '{query}'",
        url=None,
        description="Integra OAuth2, solicita token y llama al endpoint de búsqueda de Digi-Key.",
    )
    return [placeholder]
