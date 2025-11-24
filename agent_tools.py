import httpx
import asyncio
import os 
from typing import List, Dict, Any, Optional, Union
from langchain_core.tools import tool
from pydantic import BaseModel, Field
from langsmith import traceable

# 1. Definimos Pydantic Model (Argumentos)
class SearchToolArgs(BaseModel):
    query_tecnico: str = Field(
        description = (
            "Términos técnicos y especificaciones claves a buscar"
            "Solo debe ser el query técnico"
            "Ejemplo: 'MOSFET N-CH 60V 30A TO-220"
        )
    )


# 2. Búsqueda Asíncrona de las APIS

client = httpx.AsyncClient(timeout=10.0)

DIGIKEY_TOKEN_CACHE = {"token": None, "expiración": 0} # Variable global para no pedir el token en cada búsqueda

async def get_digikey_token(client_id:str, client_secret: str) -> str:
    """
    Obtiene un Token de Acceso OAuth2 válido usando Client ID y Secret.
    """
    token_url = "https://api.digikey.com/v1/oauth2/token"

    # Datos del formulario
    data = {
    "client_id": client_id,
    "client_secret": client_secret,
    "grant_type": "client_credentials"
    }

    try:
        print("[Herramienta Asíncrona] Renovando Token de DigiKey...")
        async with httpx.AsyncClient() as client:
            response = await client.post(token_url, data = data)
            response.raise_for_status()
            token_data = response.json()
            return token_data["access_token"]
    except Exception as e:
        print(f"Error obteniendo token de DigiKey: {e}")
        return None 

@traceable
async def search_digikey_api(query: str, limit: int = 5) -> List[Dict[str, Any]]:
    "Función para la API de DigiKey"
    client_id = os.getenv("DIGIKEY_CLIENT_ID")
    client_secret = os.getenv("DIGIKEY_CLIENT_SECRET")

    if not client_id or not client_secret:
        return [{"Proveedor": "DigiKey", "Error": "Faltan credenciales en .env"}]
    
    # 1. Obtener token
    access_token = await get_digikey_token(client_id, client_secret)

    if not access_token:
        return [{"Proveedor": "DigiKey", "Error": "Fallo de Autenticación (OAuth2)"}]
    
    # 2. Configurar la búsqueda
    # Endpoint de búsqueda por palabra clave
    search_url = "https://api.digikey.com/products/v4/search/keyword"

    headers = {
        "Authorization": f"Bearer {access_token}",
        "X-DIGIKEY-Client-ID": client_id,
        "Content-Type": "application/json"
    }

    payload = {
        "Keywords": query,
        "Limit": limit
    }

    try:
        print(f"[Herramienta Asíncrona] Contactando con DigiKey para: {query}...")

        # Llámada de búsqueda real
        response = await client.post(search_url, json = payload, headers = headers)
        response.raise_for_status()

        data = response.json()

        # Normalización de resultados
        normalized_results = []
        products = data.get("Products", [])

        if not products:
            return []
        
        for prod in products:
            price_str = "N/A"
            if prod.get("ProductVariations"):
                variations = prod["ProductVariations"][0]
                if variations.get("StandardPricing"):
                    price_str = str(variations["StandardPricing"][0].get("UnitPrice", "N/A"))

            item = {
                "Proveedor": "DigiKey",
                "MPN": prod.get("ManufacturerProductNumber"),
                "Fabricante": prod.get("Manufacturer", {}).get("Name"),
                "Descripción": prod.get("ProductDescription"),
                "Precio": price_str,
                "Stock": prod.get("QuantityAvailable"),
                "URL": prod.get("ProductUrl"),
                "Datasheet": prod.get("DataSheetUrl")
                }
            normalized_results.append(item)

        return normalized_results
    
    except Exception as e:
        print(f"Error real en API DigiKey: {e}")
        return [{"Proveedor": "DigiKey", "Error":str(e)}]

@traceable
async def search_mouser_api(query: str, limit: int=5) -> List[Dict[str, Any]]:
    """Función para la búsqueda de componentes con la API de Mouser"""
    api_key = os.getenv("MOUSER_API_KEY")
    if not api_key:
        return [{"Proveedor": "Mouser", "Error": "Falta API KEY en .env"}]
    
    # 1. Búsqueda por Keyword
    url = f"https://api.mouser.com/api/v1/search/keyword?apiKey={api_key}"

    # 2. Estructura para documentación de Mouser
    payload = {
        "SearchByKeyowrdRequest": {
            "keyword": query,
            "records": limit,
            "startingRecord": 0,
            "searchOptions": None,
            "searchWithYourSignUpLanguage": "Spanish"
        }
    }

    try:
        print(f"[Herramienta Asíncrona] Contactando con Mouser para: {query}...")

        # Llamada a HTTP Asíncrona
        response = await client.post(url, json = payload)
        response.raise_for_status() # Lanza error si es 404, 500...

        data = response.json()

        # 4. Normalización (Convertir JSON complejo de Mouser a mi formato simple)
        normalized_results = []

        # Navegamos por la respuesta de Mouser
        search_results = data.get("SearchResults", {})
        if not search_results:
            return []
        parts = search_results.get("Parts", [])
        if not parts:
            return []


        if not parts:
            return []
        
        for part in parts:
            item = {
                "Proveedor": "Mouser",
                "MPN": part.get("ManufacturerPartNumber"),
                "Fabricante": part.get("Manufacturer"),
                "Descripción": part.get("Description"),
                "Precio": part.get("PriceBreaks", [{}])[0].get("Price"), #Precio 1 unidad aprox
                "Stock": part.get("FactoryStock"),
                "URL": part.get("ProductDetailUrl"),
                "Datasheet": part.get("DataSheetUrl")
                }
            
            normalized_results.append(item)

        return normalized_results
    
    except Exception as e:
        print(f"Error real en API Mouser: {e}")
        return [{"Proveedor": "Mouser", "Error": str(e)}]
    

@tool(args_schema=SearchToolArgs)
@traceable
async def search_parallel_apis(query_tecnico:str) -> Union[List[Dict[str, Any]], str]:
    """
    Búsqueda de componentes simultánea haciendo uso de todas las APIS
    Esta herramienta se utiliza como método de búsqueda principal
    """

    print(f"\n ---[Herramienta Asíncrona] Ejecutando Búsqueda Paralela en APIs---")
    tasks = [search_digikey_api(query_tecnico), search_mouser_api(query_tecnico)]
    results_list_of_lists = await asyncio.gather(*tasks, return_exceptions=True)

    all_results = []
    for item in results_list_of_lists:
        if isinstance(item, list):
            all_results.extend(item)
        elif isinstance(item, Exception):
            all_results.append({"Proveedor":"Desconocido", "Error": f"Tarea errada: {item}"})

    print(f"---[Herramienta Asíncrona] Búsqueda Paralela Completada---")
    if not all_results:
        return "No se encontraron resultados"
    
    return all_results

tool_list = [search_parallel_apis]