# Andes Civil Ingeniería · Sitio web con asistente virtual (LangGraph + Gemini + Pinecone)

Proyecto final del curso **Agentes IA: de la automatización visual al código con n8n, Python y Claude**.

Negocio elegido: **consultora de ingeniería civil** (empresa y datos ficticios). El sitio informa sobre sus servicios y tiene un chat con un agente que consulta el catálogo, hace cálculos, responde con un PDF de 24 páginas (RAG) y agenda visitas técnicas.

## Cómo funciona

```
Navegador (public/asistente.html + js/chat.js)
      │  POST /api/chat  {messages:[...]}
      ▼
api/chat.py  (función serverless de Vercel, Python)
      │
      ▼
andes_agent/graph.py  ── Grafo de LangGraph ──────────────────────────┐
   START → [agente = Gemini con tools] ──¿pidió herramientas?── sí → [tools] ─┐
                  ▲                                         no → END           │
                  └───────────────────────────────────────────────────────────┘
      herramientas (andes_agent/tools.py y rag.py)
        CONSULTA : consultar_servicios · consultar_disponibilidad_visitas
        CÁLCULO  : cotizar_servicio · calcular_concreto · estimar_costo_construccion
        ACCIÓN   : agendar_visita_tecnica
        RAG      : buscar_en_documentos  →  Pinecone (embeddings multilingual-e5-large)
                                              ▲
                          scripts/ingest_pinecone.py  ←  docs/Catalogo_Andes_Civil.pdf (24 págs.)
```

| Requisito del curso | Cómo se cumple |
|---|---|
| Sitio con menús y pestañas | `public/`: Inicio, Servicios, Preguntas frecuentes, Contacto y Asistente virtual |
| Chat que funciona en la web publicada | `public/asistente.html` + `api/chat.py` desplegados en Vercel |
| LLM | Gemini (`gemini-2.5-flash`, plan gratuito) con `langchain-google-genai` |
| Agente en Python con LangGraph | `andes_agent/graph.py` (`StateGraph` + `ToolNode`) |
| 3+ herramientas de 2+ tipos | 6 herramientas: 2 de consulta, 3 de cálculo y 1 de acción |
| RAG con PDF de 20+ páginas y Pinecone | `docs/Catalogo_Andes_Civil.pdf` (24 páginas) → `scripts/ingest_pinecone.py` → `buscar_en_documentos` (herramienta aparte, no cuenta en el mínimo) |

El chat muestra, bajo cada respuesta, **qué herramientas se usaron** y la **página del PDF** que respalda la respuesta (útil para la demostración del video).

## Estructura

```
api/chat.py                    endpoint POST /api/chat (Vercel)
andes_agent/
  data.py                      datos del negocio (servicios, precios, reglas): fuente única
  tools.py                     6 herramientas
  rag.py                       búsqueda en Pinecone (+ respaldo local sin Pinecone)
  graph.py                     prompt del sistema + grafo LangGraph + función responder()
public/                        sitio estático (HTML, CSS, JS, data/servicios.json)
docs/Catalogo_Andes_Civil.pdf  documento del RAG
scripts/                       generate_pdf.py · ingest_pinecone.py · export_servicios.py
tests/run_checks.py            28 pruebas que corren sin claves ni internet
dev_server.py                  servidor local de prueba
```

## 1) Probar en tu computadora

```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env                                   # y completa las claves
python tests/run_checks.py                             # pruebas sin claves
python scripts/ingest_pinecone.py                      # sube el PDF a Pinecone (una vez)
python dev_server.py                                   # abre http://localhost:3000
```

Claves necesarias:
- `GOOGLE_API_KEY`: en <https://aistudio.google.com/apikey> (plan gratuito, sin tarjeta).
- `PINECONE_API_KEY`: en <https://app.pinecone.io> (plan gratuito). El script crea el índice `andes-civil` (1024 dimensiones, coseno, AWS us-east-1) y calcula los embeddings con Pinecone Inference, así que **no necesitas una clave de OpenAI**.

Sin `PINECONE_API_KEY` el agente usa un buscador local sobre `data/chunks.json` (solo para desarrollo; para entregar y para el video usa Pinecone).

## 2) Subir a GitHub

```bash
git init && git add . && git commit -m "Asistente virtual Andes Civil"
git branch -M main
git remote add origin https://github.com/TU_USUARIO/andes-civil-asistente.git
git push -u origin main
```

Crea antes el repositorio vacío en GitHub. El archivo `.env` está en `.gitignore`: **nunca subas tus claves**.

## 3) Publicar en Vercel

1. En <https://vercel.com> → **Add New → Project** → importa el repositorio.
2. *Framework Preset*: **Other**. No cambies nada más (Vercel sirve `public/` y detecta `api/chat.py`).
3. En **Environment Variables** agrega `GOOGLE_API_KEY` y `PINECONE_API_KEY` (y opcionalmente `WEBHOOK_URL`).
4. **Deploy**. Abre la URL, entra a *Asistente virtual* y haz una pregunta.

Si cambias variables de entorno, haz *Redeploy*. Los errores del backend aparecen en Vercel → *Logs*.

## Notas honestas (útiles para el video)

- **Datos ficticios**: empresa, precios, teléfono y correo (`.example`) son inventados.
- **Agenda simulada**: `consultar_disponibilidad_visitas` genera turnos de forma determinista (~25 % ocupados) y aplica la regla de 24 h de anticipación. Como Vercel no guarda archivos, la reserva no queda en una base de datos; si defines `WEBHOOK_URL` (por ejemplo un webhook de n8n que escriba en Google Sheets o envíe un correo), cada reserva se envía allí.
- **Cálculos referenciales**: las dosificaciones y los costos por m² son valores de referencia definidos en `andes_agent/data.py`, no tablas oficiales.
- **Sin estado en el servidor**: el navegador envía el historial en cada mensaje (últimos 16), así la función serverless no necesita memoria.
- **Límites**: el plan gratuito de Gemini tiene límites de uso por minuto y por día. Si cambia el nombre del modelo, define `GEMINI_MODEL` en las variables de entorno.

## Cambiar de negocio o de PDF

1. Edita `andes_agent/data.py` (servicios, precios, reglas) y el texto en `scripts/generate_pdf.py`.
2. `python scripts/generate_pdf.py && python scripts/export_servicios.py && python scripts/ingest_pinecone.py`
3. Ajusta el prompt en `andes_agent/graph.py` si cambian las herramientas.
