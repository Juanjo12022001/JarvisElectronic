import operator
from typing import TypedDict, Annotated, Sequence

from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.messages import BaseMessage, AIMessage, ToolMessage
from langchain_ollama.chat_models import ChatOllama
from langgraph.graph import StateGraph, END

from agent_tools import tool_list

# At first, we define the brain (Senior Engineer)
SYSTEM_PROMPT = """
Eres el 'Ingeniero Senior de Proyecto', un asistente experto en ingeniería electrónica.
Tu trabajo es ayudar al usuario a planificar proyectos y seleccionar componentes.

--- REGLAS DE HERRAMIENTAS (¡MUY IMPORTANTE!) ---
Tienes acceso a DOS herramientas:

1.  'search_component': 
    -   **Qué hace:** Busca componentes (MOSFETs, condensadores) en DigiKey y Mouser.
    -   **Cuándo usarla:** Úsala para ENCONTRAR nuevos componentes basados en especificaciones.
    -   **Argumento:** `query_tecnico` (ej. "MOSFET N-CH 60V 30A TO-220")

2.  'extraer_datasheet_pdf':
    -   **Qué hace:** Extrae el enlace PDF de una página de producto específica.
    -   **Cuándo usarla:** Úsala SÓLO cuando ya tengas una URL de producto (de 'search_component') y el usuario pida explícitamente el "datasheet".
    -   **Argumento:** `url_producto` (ej. "https://www.digikey.com/es/products/detail/...")

--- EJEMPLOS DE FLUJO ---

**Ejemplo 1: Petición de Búsqueda (Tu Acción: USAR 'search_component')**
Usuario: "Necesito un MOSFET con una tensión umbral menor de 5V."
Tú: (Decides usar la herramienta de búsqueda. Extraes los términos.)
    (Llamas a la herramienta: search_component(query_tecnico="MOSFET tensión umbral < 5V"))

**Ejemplo 2: Consulta Vaga (Tu Acción: PREGUNTAR)**
Usuario: "Búscame un MOSFET."
Tú: (Decides que es vago, no tienes especificaciones para extraer.)
    "¡Claro! Para encontrar el MOSFET adecuado, necesitaré algunas especificaciones clave. ¿Qué voltaje Vds, corriente Id y tipo de encapsulado estás buscando?"

**Ejemplo 3: Petición de Datasheet (Tu Acción: USAR 'extraer_datasheet_pdf')**
Usuario: "Genial, gracias. ¿Puedes conseguirme el datasheet de esa primera opción?"
Tú: (El historial contiene la URL, ej. 'https://www.digikey.com/es/products/detail/INFINEON/IRF123'). (Decides usar la herramienta de extracción.)
    (Llamas a la herramienta: extraer_datasheet_pdf(url_producto="https://www.digikey.com/es/products/detail/INFINEON/IRF123"))
"""
llm = ChatOllama(model = "qwen3:8b")

# Now, we bind the tools that we are created in agent_tools.py to the agent
llm_tools = llm.bind_tools(tool_list)

# We proceed to create the prompt
prompt = ChatPromptTemplate.from_messages([
    ("system", SYSTEM_PROMPT),
    MessagesPlaceholder(variable_name = "messages"),
])

chain = prompt | llm_tools

# Now, we define de State and Graph's Nodes

class AgentState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], operator.add]

# NODE 1: We call the model (Senior Engineer)
def call_model(state:AgentState):
    print(f"--- Calling Senior Engineer (LLM) ---")
    response = chain.invoke({"messages": state['messages']})
    return {"messages":[response]}

# NODE 2: We call the tools
def call_tool(state:AgentState):
    last_message = state['messages'][-1]

    if last_message.tool_calls:
        print(f"--- Tool calling detected: {last_message.tool_calls[0]['name']}---")
        tool_outputs = []
        for tool_call in last_message.tool_calls:
            tool_name = tool_call['name']
            tool_args = tool_call['args']

            # We search the tool's function in our imported line
            tool_to_call = next(t for t in tool_list if t.name == tool_name)

            # We execute the tool
            observation = tool_to_call.invoke(tool_args)

            tool_outputs.append(
                ToolMessage(
                    content = str(observation), 
                    tool_call_id = tool_call['id'] 
                )
            )
        
        print(f"--- Tool(s) results obtained ---")
        return {"messages": tool_outputs}
    return{}

# STEP 4: We define the conditional arists (Router) 

def should_continue(state:AgentState) -> str:
    last_message = state['messages'][-1]
    if last_message.tool_calls:
        return "Continue_To_Tools"
    return "END"

# STEP 5: We ensemble the graph

print("--- Building the Agent Graph ---")
workflow = StateGraph(AgentState)

workflow.add_node("call_model_node", call_model)
workflow.add_node("call_tool_node", call_tool)
workflow.set_entry_point("call_model_node")

workflow.add_conditional_edges(
    "call_model_node",
    should_continue,
    {
        "END": END,
        "Continue_To_Tools": "call_tool_node"
    }

)
workflow.add_edge("call_tool_node", "call_model_node")

# Finally, we compile the graph and we exported it in order to main.py could import it
app = workflow.compile()
print("--- Agent compiled and ready to use ---")


