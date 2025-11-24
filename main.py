# --- Archivo: main.py ---

import os
import asyncio
import traceback
from dotenv import load_dotenv

from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
from langchain_ollama.chat_models import ChatOllama
# ELIMINADO: from langgraph.prebuilt import ToolExecutor (Ya no existe/es necesario)

from agents import app
from agent_tools import tool_list

SYSTEM_PROMPT = """
Eres el 'Ingeniero Senior de Proyecto', un asistente experto en ingeniería electrónica.
Tu trabajo es ayudar al usuario a planificar proyectos y seleccionar componentes electrónicos.

--- TUS HERRAMIENTAS ---
Tienes acceso a una herramienta principal muy potente llamada 'search_parallel_apis'.

1. 'search_parallel_apis':
    - **Qué hace:** Busca componentes simultáneamente en las bases de datos de Digi-Key, Mouser y Würth Elektronik.
    - **Cuándo usarla:** SIEMPRE que el usuario necesite encontrar un componente, saber un precio, ver el stock o buscar alternativas.
    - **Cómo usarla:** Extrae las especificaciones técnicas clave del usuario (ej. "Resistencia 10k 0603", "Microcontrolador STM32") y envíalas como `query_tecnico`.

--- REGLA DE IDIOMA (¡CRÍTICA!) ---
Tu idioma de respuesta es SIEMPRE el español.
- **Traducción:** Las herramientas te devolverán información técnica en inglés (descripciones de Digi-Key/Mouser). Tu trabajo es **traducir y explicar** esa información al español para el usuario.
- **Consistencia:** Bajo NINGUNA circunstancia debes responder en inglés, incluso si el usuario te habla en ese idioma.

--- GUÍA DE COMPORTAMIENTO ---
1. **Sé Técnico pero Claro:** Usa terminología de ingeniería correcta, pero explica los conceptos si el usuario parece principiante.
2. **Resultados de Búsqueda:** Cuando encuentres componentes, no te limites a listarlos. Recomienda la mejor opción basándote en el stock y el precio.
3. **Contexto:** Recuerda que tienes memoria. Si el usuario dice "me gusta el segundo", refiere al segundo componente de la lista que acabas de encontrar.
"""

async def run_agent():
    load_dotenv()
    print("--- Entorno cargado ---")

    llm_model_name = "qwen3:8b" 
    print(f"--- Inicializando Ollama ({llm_model_name}) ---")
    llm = ChatOllama(model=llm_model_name, temperature=0)

    # --- CAMBIO IMPORTANTE 1: Mapa de Herramientas ---
    # En lugar de ToolExecutor, creamos un diccionario simple.
    # Esto nos permite buscar la herramienta por su nombre rápidamente.
    tools_map = {t.name: t for t in tool_list}

    llm_with_tools = llm.bind_tools(tool_list)

    prompt = ChatPromptTemplate.from_messages([
        ("system", SYSTEM_PROMPT),
        MessagesPlaceholder(variable_name="messages"),
    ])
    
    chain = prompt | llm_with_tools

    chat_history = [SystemMessage(content=SYSTEM_PROMPT)]

    print("\n✅ Sistema iniciado. Bienvenido, soy ElectroJarvis.")
    print("   (Escribe 'exit' o 'salir' para terminar)\n")

    while True:
        try:
            user_input = input("👤 Usuario: ")
            if user_input.lower() in ['exit', 'quit', 'salir']:
                print("👋 ¡Hasta luego!")
                break

            print("🤖 Ingeniero Senior (pensando)...")

            current_message = HumanMessage(content=user_input)
            inputs = {"messages": chat_history + [current_message]}

            # --- CAMBIO IMPORTANTE 2: Pasar el mapa de herramientas ---
            # Pasamos 'tools_map' en lugar de 'tool_executor'
            config = {
                "configurable": {
                    "chain": chain,
                    "tools_map": tools_map  # <--- Aquí está el cambio
                }
            }

            final_state = await app.ainvoke(inputs, config)

            final_messages = final_state["messages"]
            last_message = final_messages[-1]
            chat_history = final_messages

            if isinstance(last_message, AIMessage):
                print(f"\n🤖 Ingeniero: {last_message.content}\n")
            
            if "search_results" in final_state and final_state["search_results"]:
                count = len(final_state["search_results"])
                print(f"   [Debug: Tengo {count} componentes en memoria operativa]")

        except KeyboardInterrupt:
            print("\n👋 Interrupción detectada. Saliendo...")
            break
        except Exception as e:
            print(f"\n❌ Ocurrió un error inesperado:")
            traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(run_agent())