import os
import traceback
from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage

from agents import app

# At first, we load environment variables
load_dotenv()
print("Environment variables have been loaded.")

# Now, we can verify the necessary keys
if not os.getenv("TAVILY_API_KEY"):
    raise ValueError("TAVILY_API_KEY is not set in environment variables. Please set it before running the application.")
if not os.getenv("LANGCHAIN_API_KEY"):
    raise ValueError("LANGCHAIN_API_KEY is not set in environment variables. Please set it before running the application.")

# Now, we starte the interactive loop with the user
if __name__ == "__main__":
    print("Bienvenido, mi nombre es ElectroJarvis 🤖⚡")
    print("\nEstoy aquí para ayudarte a encontrar componentes electrónicos basados en tus especificaciones técnicas.")
    print("\nSi en algún momento deseas abandonar el proceso, simplemente escribe 'exit' y presiona Enter.\n")

    messages_history = []

    while True:
        try:
            user_input = input("\n👤 Usuario: ")
            if user_input.lower() in ['exit', 'quit', 'salir']:
                print("!Hasta pronto! 👋")
                break

            messages_history.append(HumanMessage(content=user_input))
            
            inputs = {"messages": messages_history}
            print("\n🤖 JarvisElectronic (pensando)...")
            
            # Variable para guardar la respuesta final
            final_response_content = None
            
            print("\n--- INICIO DEL STREAM DEL GRAFO ---")
            for event in app.stream(inputs):
                
                print(f"[DEBUG] Evento del Grafo: {event.keys()}")
                
                for node_name, node_output in event.items():
                    
                    if "messages" not in node_output:
                        continue
                    
                    last_message = node_output["messages"][-1]
                    
                    if node_name == "call_model_node":
                        print(f"[DEBUG] Nodo 'call_model_node' ha respondido.")
                        if isinstance(last_message, AIMessage):
                            print(f"[DEBUG]   Tipo de mensaje: AIMessage")
                            if last_message.tool_calls:
                                print(f"[DEBUG]   Acción: ¡Llamada a herramienta detectada! ({last_message.tool_calls[0]['name']})")
                            else:
                                print(f"[DEBUG]   Acción: ¡Respuesta final para el usuario detectada!")
                                # ESTA ES LA LÍNEA CLAVE QUE FALTABA EN EL V3
                                final_response_content = last_message.content
                        
                    elif node_name == "call_tool_node":
                        print(f"[DEBUG] Nodo 'call_tool_node' ha respondido.")
                        if isinstance(last_message, ToolMessage):
                            print(f"[DEBUG]   Tipo de mensaje: ToolMessage")
                            print(f"[DEBUG]   Contenido: {last_message.content[:100]}...")
                        
                    elif node_name == "__end__":
                        print(f"[DEBUG] Nodo '__end__' alcanzado. El ciclo ha terminado.")
            
            print("--- FIN DEL STREAM DEL GRAFO ---")
            
            if final_response_content:
                print(f"\n🤖 Ingeniero Senior: {final_response_content}\n")
                messages_history.append(AIMessage(content=final_response_content))
            else:
                print("\n🤖 Ingeniero Senior: (El agente terminó su trabajo sin una respuesta final.)\n")

        except KeyboardInterrupt:
            print("\n👋 ¡Hasta luego!")
            break
        except Exception as e:
            print(f"\n--- ❌ ERROR INESPERADO ---")
            traceback.print_exc()