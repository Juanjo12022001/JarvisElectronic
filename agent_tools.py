# Starting importing necessary libraries
from dotenv import load_dotenv
import os
import requests
from bs4 import BeautifulSoup
from langchain_tavily import TavilySearch
from langchain_core.tools import tool
from pydantic import BaseModel, Field
from typing import List, Dict, Any

from providers import base  # noqa: F401
from providers import digikey_api, mouser_api, wurth_api

# We started loading environment variables from a .env file
load_dotenv()
# Getting the Tavily API KEY and LangChain API KEY 

class BuscadorComponentesArgs(BaseModel):
    query_tecnico: str = Field(
        description=(
            "Los términos técnicos y especificaciones clave a buscar. "
            "NUNCA incluyas 'necesito', 'busca', 'quiero', 'dame', etc. "
            "DEBE ser solo el query técnico."
            "Ejemplo: 'MOSFET N-CH 60V 30A TO-220' o 'capacitor cerámico 0.1uF 25V X7R'"
        )
    )

# STEP 1: DEFINE TOOL 1 (SEARCHER - AGENT 2)

@tool(args_schema=BuscadorComponentesArgs)
def search_component(query_tecnico: str):
    """
    Busca páginas de producto de componentes electrónicos en distribuidores clave (DigiKey, Mouser) 
    basado en especificaciones técnicas.

    Usa esta herramienta cuando necesites encontrar un componente específico.
    El 'query' DEBE ser una cadena de búsqueda técnica, NO una pregunta.
    
    Ejemplo de buen 'query': 'MOSFET N-CH 60V 30A TO-220'
    Ejemplo de buen 'query': 'capacitor cerámico 10uF 25V X7R 0805'
    Ejemplo de mal 'query': '¿Puedes buscarme un MOSFET?'
    
    Devuelve una lista de resultados de búsqueda, cada uno con una URL a la página 
    del producto y un resumen (snippet).
    """

    print("Executing Search Component Tool, please wait...")
    print(f"Query received: {query_tecnico}")

    optimized_query = query_tecnico
    print(f"Optimized Query for Tavily: {optimized_query}")

    # STEP 2. Creating the search tool (limitamos dominios a Digi-Key y Mouser)
    search_tool = TavilySearch(
        max_results=5,
        search_depth="advanced",
        include_domains=["digikey.com", "www.digikey.com", "digi-key.com", "mouser.com", "www.mouser.com"],
    )
    
    # STEP 3. We execute the search
    try:
        results = search_tool.invoke(optimized_query)

        if not results:
            return "Results were not found for the specified query."
        
        return results
    except Exception as e:
        return f"An error occurred with the search tool"


# Nuevas herramientas específicas por distribuidor (búsqueda web con Tavily)
@tool(args_schema=BuscadorComponentesArgs)
def search_digikey(query_tecnico: str):
    """
    Busca componentes exclusivamente en DigiKey (búsqueda web).
    """
    print("Executing DigiKey Search Tool (web)...")
    print(f"Query received: {query_tecnico}")
    optimized_query = query_tecnico
    print(f"Optimized Query for Tavily (DigiKey): {optimized_query}")

    search_tool = TavilySearch(
        max_results=5,
        search_depth="advanced",
        include_domains=["digikey.com", "www.digikey.com", "digi-key.com"],
    )
    try:
        results = search_tool.invoke(optimized_query)
        if not results:
            return "No se encontraron resultados en DigiKey para el query especificado."
        return results
    except Exception as e:
        return f"Ocurrió un error al buscar en DigiKey"


@tool(args_schema=BuscadorComponentesArgs)
def search_mouser(query_tecnico: str):
    """
    Busca componentes exclusivamente en Mouser (búsqueda web).
    """
    print("Executing Mouser Search Tool (web)...")
    print(f"Query received: {query_tecnico}")
    optimized_query = query_tecnico
    print(f"Optimized Query for Tavily (Mouser): {optimized_query}")

    search_tool = TavilySearch(
        max_results=5,
        search_depth="advanced",
        include_domains=["mouser.com", "www.mouser.com"],
    )
    try:
        results = search_tool.invoke(optimized_query)
        if not results:
            return "No se encontraron resultados en Mouser para el query especificado."
        return results
    except Exception as e:
        return f"Ocurrió un error al buscar en Mouser"


@tool(args_schema=BuscadorComponentesArgs)
def search_wurth(query_tecnico: str):
    """
    Busca componentes exclusivamente en Würth Elektronik (búsqueda web).
    """
    print("Executing Würth Elektronik Search Tool (web)...")
    print(f"Query received: {query_tecnico}")
    optimized_query = query_tecnico
    print(f"Optimized Query for Tavily (Würth): {optimized_query}")

    search_tool = TavilySearch(
        max_results=5,
        search_depth="advanced",
        include_domains=["we-online.com", "www.we-online.com", "wurth-elektronik.com", "www.wurth-elektronik.com"],
    )
    try:
        results = search_tool.invoke(optimized_query)
        if not results:
            return "No se encontraron resultados en Würth Elektronik para el query especificado."
        return results
    except Exception as e:
        return f"Ocurrió un error al buscar en Würth Elektronik"


# Herramientas basadas en API oficiales (stubs con validación de credenciales)
@tool(args_schema=BuscadorComponentesArgs)
def search_digikey_api(query_tecnico: str) -> List[Dict[str, Any]]:
    """
    Busca usando la API oficial de Digi-Key (requiere OAuth2).
    Variables esperadas en .env: DIGIKEY_CLIENT_ID, DIGIKEY_CLIENT_SECRET.
    Devuelve resultados normalizados cuando esté implementado; por ahora devuelve placeholder si faltan credenciales.
    """
    print("Executing Digi-Key API Search Tool...")
    return digikey_api.search_by_keyword(query_tecnico, limit=5)


@tool(args_schema=BuscadorComponentesArgs)
def search_mouser_api(query_tecnico: str) -> List[Dict[str, Any]]:
    """
    Busca usando la API oficial de Mouser.
    Variable esperada en .env: MOUSER_API_KEY.
    Devuelve resultados normalizados cuando esté implementado; por ahora devuelve placeholder si faltan credenciales.
    """
    print("Executing Mouser API Search Tool...")
    return mouser_api.search_by_keyword(query_tecnico, limit=5)


@tool(args_schema=BuscadorComponentesArgs)
def search_wurth_api(query_tecnico: str) -> List[Dict[str, Any]]:
    """
    Placeholder de búsqueda vía API de Würth Elektronik.
    Actualmente no hay API pública documentada; devuelve placeholder.
    """
    print("Executing Würth API Search Tool...")
    return wurth_api.search_by_keyword(query_tecnico, limit=5)


# The second tool we are going to use is the PDF Extraction
class ExtractorPDFArgs(BaseModel):
    product_url: str = Field(
        description=(
            "La URL exacta de la página del producto a analizar. "
            "Esta URL debe ser el resultado de una búsqueda previa (ej. de 'search_component'). "
            "Ej: 'https://www.digikey.com/es/products/detail/...' "
        )
    )

# Now we proceed to define the second tool
@tool(args_schema=ExtractorPDFArgs)
def extract_datasheet_pdf(product_url: str) -> str:
    """
    Analiza el HTML de una URL de página de producto (de DigiKey o Mouser) 
    para encontrar el enlace directo al PDF de la hoja de datos (datasheet).

    **Regla de Uso Importante:** Úsala SÓLO cuando ya tengas una URL de producto (obtenida de 'search_component') 
    y el usuario pida explícitamente el "datasheet" o la "hoja de datos" de ese producto.
    
    **NO LA USES para:**
    - Buscar componentes (usa 'search_component').
    - Buscar datasheets sin tener ya una URL de producto.
    """
    print(f"\n--- Executin Tool [PDF Extractor]...---")
    print(f"URL Recibida:{product_url}")

    try:
        # STEP 1. Downloading the page
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/58.0.3029.110 Safari/537.3'
            }
        page = requests.get(product_url, headers = headers, timeout=10)

        if page.status_code != 200:
            return f"Error: Unable to access the page. Status code: {page.status_code}"
        
        # STEP 2. Analyzing the HTML
        soup = BeautifulSoup(page.content, 'html.parser')

        # STEP 3. Extraction Logic
        pdf_link = None
        for link in soup.find_all('a', href = True):
            href = link['href']
            link_text = link.get_text().lower().strip()

            is_pdf = href.lower().endswith('.pdf')
            # Text must be specific
            is_datasheet = 'datasheet' in link_text or 'hoja de datos' in link_text

            if is_pdf and is_datasheet:
                pdf_link = href
                if pdf_link.startswith('/'):
                    from urllib.parse import urlparse
                    base_url = urlparse(product_url)
                    pdf_link = f"{base_url.scheme}://{base_url.netloc}{pdf_link}"
                print(f"PDF Link found: {pdf_link}")
                break
        
        if pdf_link:
            return f"Datasheet found: {pdf_link}"
        else:
            return "Datasheet PDF link not found on the product page."
    except Exception as e:
        return f"An error occurred when trying to extract the datasheet: {e}"
    
# Tool list
tool_list = [
    search_component,
    search_digikey_api,
    search_mouser_api,
    search_wurth_api,
    extract_datasheet_pdf,
]
