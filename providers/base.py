from typing import Any, Dict, List, Optional


NormalizedItem = Dict[str, Any]


def normalize_item(
    distributor: str,
    title: Optional[str],
    url: Optional[str],
    mpn: Optional[str] = None,
    manufacturer: Optional[str] = None,
    description: Optional[str] = None,
    datasheet_url: Optional[str] = None,
    stock: Optional[int] = None,
    currency: Optional[str] = None,
    price_tiers: Optional[List[Dict[str, Any]]] = None,
) -> NormalizedItem:
    return {
        "distributor": distributor,
        "title": title,
        "url": url,
        "mpn": mpn,
        "manufacturer": manufacturer,
        "description": description,
        "datasheet_url": datasheet_url,
        "stock": stock,
        "currency": currency,
        "price_tiers": price_tiers or [],
    }
