"""Agente en LangGraph: un ciclo  agente (LLM) <-> herramientas  hasta tener la respuesta."""
from __future__ import annotations

import os
from typing import Annotated, Any, TypedDict

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage, ToolMessage
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition

from .data import EMPRESA
from .tools import TOOLS, ahora

MODELO = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")

_DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]


def prompt_sistema() -> str:
    hoy = ahora()
    return f"""Eres "Andi", el asistente virtual de {EMPRESA['nombre']}, una consultora de ingeniería civil de Lima, Perú.
Hoy es {_DIAS[hoy.weekday()]} {hoy:%Y-%m-%d} y son las {hoy:%H:%M} (hora de Lima).

TU TRABAJO
Atender consultas de clientes sobre servicios de ingeniería civil (diseño estructural, estudios de suelos, topografía,
presupuestos, expedientes técnicos, supervisión, evaluación estructural y licencias), hacer cálculos y agendar visitas técnicas.

REGLAS
1. Responde siempre en español, con tono cordial y profesional, breve y claro (máximo ~150 palabras, salvo que pidan detalle).
2. NUNCA inventes precios, plazos, políticas ni cifras. Usa las herramientas:
   - Precios, plazos y requisitos de servicios -> consultar_servicios
   - Cotizar un servicio con una cantidad -> cotizar_servicio
   - Cantidad de concreto y materiales -> calcular_concreto
   - Costo aproximado de construir -> estimar_costo_construccion
   - Horarios libres -> consultar_disponibilidad_visitas
   - Reservar la visita -> agendar_visita_tecnica
   - Políticas, condiciones de pago, garantías, reprogramaciones, normativa, preguntas frecuentes -> buscar_en_documentos
3. Cuando uses buscar_en_documentos, basa tu respuesta SOLO en lo recuperado y cita la página, por ejemplo "(ver pág. 19 del catálogo)".
4. Para agendar una visita necesitas: nombre completo, contacto (teléfono o correo), distrito del terreno, servicio de interés, fecha y hora.
   Pide lo que falte (de a poco, sin interrogar). Antes de agendar, verifica el turno con consultar_disponibilidad_visitas y
   confirma los datos con el cliente. Convierte "mañana", "el viernes", etc. a fecha AAAA-MM-DD usando la fecha de hoy.
5. Si faltan datos para un cálculo (medidas, área, calidad), pregúntalos antes de calcular.
6. Los resultados de cálculo son referenciales: aclara que la cotización formal se emite tras la visita técnica.
7. No des diseños estructurales ni dictámenes de seguridad por chat. Para eso se necesita visita técnica y un ingeniero colegiado.
8. Si la consulta no tiene relación con la empresa o la ingeniería civil, indícalo amablemente y reorienta la conversación.
9. Presenta listas y cifras con formato claro (viñetas con guiones, negritas con **).
"""


class Estado(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]


def construir_grafo(llm: Any = None):
    """Crea y compila el grafo. Se puede inyectar un `llm` falso para pruebas."""
    if llm is None:
        from langchain_google_genai import ChatGoogleGenerativeAI

        llm = ChatGoogleGenerativeAI(
            model=MODELO, temperature=0.2, max_output_tokens=1200, timeout=45, max_retries=2,
            google_api_key=os.environ.get("GOOGLE_API_KEY") or os.environ.get("GEMINI_API_KEY"),
        )
    llm_con_tools = llm.bind_tools(TOOLS)

    def nodo_agente(estado: Estado) -> dict:
        mensajes = [SystemMessage(content=prompt_sistema())] + estado["messages"]
        return {"messages": [llm_con_tools.invoke(mensajes)]}

    g = StateGraph(Estado)
    g.add_node("agente", nodo_agente)
    g.add_node("tools", ToolNode(TOOLS))
    g.add_edge(START, "agente")
    g.add_conditional_edges("agente", tools_condition)  # ¿pidió herramientas? -> "tools", si no -> END
    g.add_edge("tools", "agente")
    return g.compile()


def _texto(contenido: Any) -> str:
    if isinstance(contenido, str):
        return contenido
    partes = []
    for b in contenido or []:
        if isinstance(b, str):
            partes.append(b)
        elif isinstance(b, dict) and b.get("type") == "text":
            partes.append(b.get("text", ""))
    return "".join(partes)


def responder(grafo, historial: list[dict]) -> dict:
    """historial: [{"role": "user"|"assistant", "content": str}, ...] -> respuesta + trazas."""
    entrada: list[BaseMessage] = []
    for m in historial:
        cls = HumanMessage if m["role"] == "user" else AIMessage
        entrada.append(cls(content=m["content"]))

    resultado = grafo.invoke({"messages": entrada}, config={"recursion_limit": 14})
    nuevos = resultado["messages"][len(entrada):]

    herramientas, fuentes = [], []
    for m in nuevos:
        if isinstance(m, AIMessage):
            for tc in m.tool_calls:
                herramientas.append({"nombre": tc["name"], "argumentos": tc["args"]})
        elif isinstance(m, ToolMessage) and isinstance(m.artifact, list):
            fuentes.extend(m.artifact)

    respuesta = ""
    for m in reversed(nuevos):
        if isinstance(m, AIMessage) and _texto(m.content).strip():
            respuesta = _texto(m.content).strip()
            break
    vistos, fuentes_unicas = set(), []
    for f in fuentes:
        if f["pagina"] not in vistos:
            vistos.add(f["pagina"])
            fuentes_unicas.append(f)
    return {"reply": respuesta or "Lo siento, no pude generar una respuesta. ¿Puedes reformular tu consulta?",
            "tools": herramientas, "sources": fuentes_unicas[:4]}
