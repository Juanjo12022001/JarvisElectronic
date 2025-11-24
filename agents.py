import operator
import asyncio
from typing import TypedDict, Sequence, Annotated, List, Dict, Any, Optional

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage, BaseMessage, SystemMessage
from langgraph.graph import StateGraph, END
from langsmith import traceable

@traceable
def manage_smart_history(
        existing_messages: Sequence[BaseMessage],
        new_messages: Sequence[BaseMessage]
) -> List[BaseMessage]:
    """
    Gestiona historial de forma inteligente:
     1. Mantiene siempre el mensaje del sistema
     2. Mantiene las conversaciones más recientes (mantener contexto actual)
     3. Mantiene las conclusiones (respuestas finales de IA) de conversaciones antiguas
     4. Descarta los mensajes antiguos irrelevantes (peticiones de herramientras, resultados de herramientas)
    
     """
    
    MESSAGES_TO_KEEP = 6

    full_conversation = list(existing_messages) + list(new_messages)

    system_message = None
    other_messages = []
    for msg in full_conversation:
        if isinstance(msg, SystemMessage):
            system_message = msg
        else:
            other_messages.append(msg)

    # Separamos el contexto reciente
    recent_messages = other_messages[-MESSAGES_TO_KEEP:]


    # Analizamos mensajes antiguos para cazar las conclusiones
    older_messages = other_messages[:-MESSAGES_TO_KEEP]

    conclusiones = []
    for msg in older_messages:
        # Nos quedamos con las conclusiones
        # Conclusión es una respuesta del asistente que no es una llamada a una herramienta
        if isinstance(msg, AIMessage) and not msg.tool_calls:
            conclusiones.append(msg)

    # Construimos el historial que nos interesa
    history = []
    if system_message:
        history.append(system_message)

    history.extend(conclusiones)
    history.extend(recent_messages)

    return history


class AgentState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], manage_smart_history] # Historial del chat
    search_results: Optional[List[Dict[str, Any]]]
   

# --------------------------------------------------------------------------------------------------
# Nodos y Grafo
# ---------------------------------------------------------------------------------------------------

@traceable(run_type = "llm")
async def call_model(state:AgentState, config):
    # Llamada asíncrona al LLM (cerebro) con el historial de mensajes actual.
    print("--- [Grafo Asíncrono] Llamando al Modelo ---")

    # Pasamos 'chain' a través de la configuración
    chain = config["configurable"]["chain"]

    # Hacemos uso de ainvoke para la llamada asíncrona
    response = await chain.ainvoke({"messages": state['messages']})

    return {"messages": [response]}

@traceable
async def call_tool(state:AgentState, config):
    """
    Ejecuta las herramientas manualmente buscando en el tools_map.
    """
    last_message = state['messages'][-1]

    if not last_message.tool_calls:
        return {}
        
    print(f"--- [Grafo Asíncrono] Llamada a herramientas detectada: {[tc['name'] for tc in last_message.tool_calls]} ---")
    
    # RECUPERAMOS EL MAPA (DICCIONARIO), NO UN EXECUTOR
    tools_map = config["configurable"]["tools_map"]
    
    tasks = []
    for tool_call in last_message.tool_calls:
        tool_name = tool_call['name']
        tool_args = tool_call['args']
        
        # LÓGICA MANUAL DE RUTEO:
        if tool_name in tools_map:
            # 1. Sacamos la herramienta específica del diccionario
            selected_tool = tools_map[tool_name]
            
            # 2. Invocamos ESA herramienta específica
            # Importante: Pasamos 'tool_args', no 'tool_call' completo
            task = selected_tool.ainvoke(tool_args)
            tasks.append(task)
        else:
            print(f"--- [Error] La herramienta '{tool_name}' no existe en el mapa ---")
    
    # Ejecutamos las tareas en paralelo si hay alguna
    if tasks:
        tool_outputs_objects = await asyncio.gather(*tasks)
    else:
        tool_outputs_objects = []
    
    tool_messages = []
    latest_search_results = None 
    
    for tool_call, output_object in zip(last_message.tool_calls, tool_outputs_objects):
        # Convertimos a string para el historial
        tool_messages.append(
            ToolMessage(content=str(output_object), tool_call_id=tool_call['id'])
        )
        
        # Si es búsqueda, guardamos en estado estructurado
        if tool_call['name'] == 'search_parallel_apis' and isinstance(output_object, list):
            latest_search_results = output_object
                
    print(f"--- [Grafo Asíncrono] Herramientas ejecutadas ---")
    
    if latest_search_results:
        return {"messages": tool_messages, "search_results": latest_search_results}
    else:
        return {"messages": tool_messages}

def should_continue(state: AgentState) -> str:
    last_message = state['messages'][-1]
    
    if last_message.tool_calls:
        return "continue_to_tools"
    
    return "end"
    


    

print("---[Grafo Asíncrono] Construyendo el grafo---")
workflow = StateGraph(AgentState)
workflow.add_node("call_model_node", call_model)
workflow.add_node("call_tool_node", call_tool)
workflow.set_entry_point("call_model_node")
workflow.add_conditional_edges(
    "call_model_node",
    should_continue,
    {"end":END, "continue_to_tools": "call_tool_node"}
    )
workflow.add_edge("call_tool_node", "call_model_node")

# Compilamos el grafo
app = workflow.compile()
print("---[Grafo Asíncrono] Grafo compilado---")




