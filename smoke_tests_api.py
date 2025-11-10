import os
from typing import Any, Dict, List
from agent_tools import (
    search_component,
    search_digikey,
    search_mouser,
    search_wurth,
    search_digikey_api,
    search_mouser_api,
    search_wurth_api,
)


def print_results(title: str, results: Any, limit: int = 3) -> None:
    print(f"\n=== {title} ===")
    if not results:
        print("Sin resultados.")
        return
    if isinstance(results, list):
        for i, item in enumerate(results[:limit], start=1):
            if isinstance(item, dict):
                name = item.get("title") or item.get("name") or "Sin título"
                url = item.get("url") or item.get("link") or ""
                desc = item.get("description") or item.get("content") or item.get("snippet") or ""
                print(f"{i}. {name}\n   {url}\n   {str(desc)[:160]}...")
            else:
                print(f"{i}. {str(item)[:200]}")
    else:
        print(str(results)[:500])


if __name__ == "__main__":
    query = os.environ.get("SMOKE_QUERY", "MOSFET N-CH 60V 30A TO-220")

    # Web search versions (Tavily)
    print_results("Web - General (DigiKey+Mouser)", search_component.invoke(query))
    print_results("Web - DigiKey", search_digikey.invoke(query))
    print_results("Web - Mouser", search_mouser.invoke(query))
    print_results("Web - Würth", search_wurth.invoke(query))

    # API versions
    print_results("API - Digi-Key", search_digikey_api.invoke(query))
    print_results("API - Mouser", search_mouser_api.invoke(query))
    print_results("API - Würth (placeholder)", search_wurth_api.invoke(query))

