"""Pruebas sin claves ni internet:  python tests/run_checks.py

Verifica herramientas, RAG (modo local), el grafo de LangGraph con un LLM simulado
y el endpoint HTTP /api/chat.
"""
import json
import os
import sys
import threading
import urllib.request
from datetime import timedelta
from http.server import HTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.pop("PINECONE_API_KEY", None)

from langchain_core.messages import AIMessage  # noqa: E402

from andes_agent import tools as T  # noqa: E402
from andes_agent.graph import construir_grafo, responder  # noqa: E402
from andes_agent.rag import recuperar  # noqa: E402

ok = 0


def check(nombre, condicion, detalle=""):
    global ok
    print(("  OK   " if condicion else "  FALLA"), nombre, ("" if condicion else f"-> {detalle}"))
    if not condicion:
        sys.exit(1)
    ok += 1


print("== Herramientas de consulta")
r = T.consultar_servicios.invoke({"consulta": "suelos"})
check("consultar_servicios encuentra EMS", "EMS" in r and "2,800.00" in r, r)
r = T.consultar_servicios.invoke({"consulta": ""})
check("consultar_servicios sin filtro lista los 8", r.count("[") >= 8, r[:200])
r = T.consultar_servicios.invoke({"consulta": "supervisión"})
check("consultar_servicios acepta tildes", "SUP-OBRA" in r, r)

print("== Herramientas de cálculo")
r = T.cotizar_servicio.invoke({"codigo_servicio": "DIS-EST", "cantidad": 120})
check("120 m2 diseño -> mínimo S/ 2,500", "2,500.00" in r and "2,950.00" in r, r)
r = T.cotizar_servicio.invoke({"codigo_servicio": "DIS-EST", "cantidad": 400})
check("400 m2 diseño -> S/ 7,200 (8,496 con IGV)", "7,200.00" in r and "8,496.00" in r, r)
r = T.cotizar_servicio.invoke({"codigo_servicio": "EMS", "cantidad": 5})
check("EMS 5 calicatas -> 3,700 (4,366 con IGV)", "3,700.00" in r and "4,366.00" in r, r)
r = T.cotizar_servicio.invoke({"codigo_servicio": "SUP-OBRA", "cantidad": 4})
check("Supervisión 4 meses -> 16,520", "16,520.00" in r, r)
r = T.calcular_concreto.invoke({"largo_m": 5, "ancho_m": 4, "espesor_m": 0.2})
check("losa 5x4x0.20 = 4.00 m3 neto; 4.20 con 5 %", "4.00 m³" in r and "4.20 m³" in r and "41 bolsas" in r, r)
r = T.calcular_concreto.invoke({"largo_m": 0.3, "ancho_m": 0.3, "espesor_m": 3, "cantidad_elementos": 4, "resistencia_fc": 280})
check("4 columnas f'c 280", "1.08 m³" in r and "f'c = 280" in r, r)
r = T.estimar_costo_construccion.invoke({"area_m2": 120, "calidad": "estandar", "region": "lima"})
check("120 m2 estándar Lima = 252,000", "252,000.00" in r and "6 a 9 meses" in r, r)
r = T.estimar_costo_construccion.invoke({"area_m2": 100, "calidad": "premium", "region": "selva"})
check("100 m2 premium selva = 342,200", "342,200.00" in r and "4 a 6 meses" in r, r)

print("== Visitas (consulta + acción)")
hoy = T.ahora().date()
r = T.consultar_disponibilidad_visitas.invoke({"fecha": (hoy + timedelta(days=(6 - hoy.weekday()) % 7 or 7)).isoformat()})
check("domingo sin visitas", "domingo" in r.lower(), r)
fecha_libre = hora_libre = None
for d in range(2, 20):
    f = hoy + timedelta(days=d)
    libres = T._turnos_libres(f)
    if libres:
        fecha_libre, hora_libre = f.isoformat(), libres[0]
        break
r = T.consultar_disponibilidad_visitas.invoke({"fecha": fecha_libre})
check("disponibilidad lista turnos", hora_libre in r, r)
args = dict(nombre="Ana Pérez", contacto="987654321", fecha=fecha_libre, hora=hora_libre,
            distrito="Miraflores", servicio_interes="diseño estructural")
r = T.agendar_visita_tecnica.invoke(args)
check("agendar confirma con código VT-", "Código: VT-" in r, r)
r = T.agendar_visita_tecnica.invoke({**args, "hora": "03:00"})
check("agendar rechaza turno inexistente", "no está disponible" in r, r)
r = T.agendar_visita_tecnica.invoke({**args, "contacto": "abc"})
check("agendar valida contacto", "contacto" in r.lower(), r)
manana = (T.ahora() + timedelta(hours=2)).date().isoformat()
r = T.agendar_visita_tecnica.invoke({**args, "fecha": manana, "hora": "09:00"})
check("agendar exige 24 h de anticipación", "no está disponible" in r or "Código" not in r, r)

print("== RAG (modo local)")
casos = {
    "¿Puedo reprogramar mi visita y cuánto cobran si aviso tarde?": (18, 19),
    "¿Cuánto tiempo dura la garantía?": (19,),
    "¿Qué normas regulan el diseño sismorresistente?": (16, 17),
    "¿Qué descuentos ofrecen?": (12, 13, 20, 21),
}
for pregunta, paginas in casos.items():
    frag, motor = recuperar(pregunta, 4)
    check(f"'{pregunta}' recupera pág. {paginas}", any(f["pagina"] in paginas for f in frag),
          [(f["pagina"], f["score"]) for f in frag])
r, fuentes = T.buscar_en_documentos.func("¿Cuánto cuesta reprogramar una visita?")
check("buscar_en_documentos devuelve fuentes con página", fuentes and "pagina" in fuentes[0] and "[Página" in r)

print("== Grafo LangGraph con LLM simulado")


class LLMFalso:
    """Primero pide dos herramientas; al recibir sus resultados redacta la respuesta final."""

    def __init__(self):
        self.llamadas = 0

    def bind_tools(self, tools):
        return self

    def invoke(self, mensajes):
        self.llamadas += 1
        if self.llamadas == 1:
            return AIMessage(content="", tool_calls=[
                {"name": "calcular_concreto", "args": {"largo_m": 5, "ancho_m": 4, "espesor_m": 0.2}, "id": "t1"},
                {"name": "buscar_en_documentos", "args": {"pregunta": "plazo de la garantía"}, "id": "t2"},
            ])
        return AIMessage(content=[{"type": "text", "text": "Necesitas 4.20 m³ y la garantía dura 12 meses (pág. 19)."}])


g = construir_grafo(LLMFalso())
res = responder(g, [{"role": "user", "content": "¿Cuánto concreto necesito y qué garantía dan?"}])
check("el grafo ejecuta las 2 herramientas", [t["nombre"] for t in res["tools"]] == ["calcular_concreto", "buscar_en_documentos"], res["tools"])
check("la respuesta final llega como texto", "4.20 m³" in res["reply"], res["reply"])
check("las fuentes del RAG llegan al resultado", res["sources"] and res["sources"][0]["pagina"] >= 1, res["sources"])

print("== Endpoint HTTP /api/chat")
import api.chat as chat  # noqa: E402

chat._grafo = g
os.environ["ANTHROPIC_API_KEY"] = "dummy"
g2 = construir_grafo(LLMFalso())
chat._grafo = g2
srv = HTTPServer(("127.0.0.1", 0), chat.handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
url = f"http://127.0.0.1:{srv.server_port}/api/chat"


def post(cuerpo):
    req = urllib.request.Request(url, data=json.dumps(cuerpo).encode(), headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


st, js = post({"messages": [{"role": "user", "content": "hola"}]})
check("POST válido -> 200 con reply/tools/sources", st == 200 and {"reply", "tools", "sources"} <= set(js), (st, js))
st, js = post({"messages": []})
check("lista vacía -> 400", st == 400, (st, js))
st, js = post({"messages": [{"role": "assistant", "content": "hola"}]})
check("último mensaje del asistente -> 400", st == 400, (st, js))
srv.shutdown()

print(f"\nTodas las pruebas pasaron ({ok}).")
