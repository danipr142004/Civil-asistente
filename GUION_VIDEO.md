# Guion del video (objetivo: 12–13 minutos)

Requisito del curso: 10 a 15 minutos, con micrófono, mostrando el sitio **publicado en Vercel**. Ensaya una vez antes de grabar: el modelo decide qué herramienta usar, así que si alguna pregunta no activa la herramienta esperada, ajusta la redacción hasta que lo haga. Ten abiertas estas pestañas: el sitio en Vercel, el repositorio de GitHub, `docs/Catalogo_Andes_Civil.pdf` y (opcional) el archivo `andes_agent/graph.py`.

| Tiempo | Bloque | Qué mostrar |
|---|---|---|
| 0:00–1:00 | 1. Presentación | Tú + el negocio |
| 1:00–3:00 | 2. Recorrido del sitio | Menús y pestañas |
| 3:00–6:00 | 3. Cómo funciona por dentro | Diagrama del README y código |
| 6:00–10:30 | 4. Demo de herramientas | 4 consultas en el chat |
| 10:30–13:00 | 5. Demo del RAG | Pregunta + fuente + PDF |
| 13:00–13:30 | 6. Cierre | Resumen |

---

## 1. Presentación (1 min)

> "Hola, soy [tu nombre]. Mi proyecto es el sitio web de **Andes Civil Ingeniería**, una consultora de ingeniería civil en Lima. Ofrece ocho servicios: diseño estructural, estudios de suelos, topografía, presupuestos, expediente técnico, supervisión, evaluación estructural y licencias. Le agregué un asistente virtual llamado Andi, que atiende consultas de los clientes y puede ejecutar acciones, como calcular materiales o agendar una visita técnica. La empresa y los datos son ficticios."

## 2. Recorrido del sitio (2 min)

Muestra la URL de Vercel y navega con el mouse:

1. **Inicio**: propuesta de valor, cifras y las seis etapas de trabajo.
2. **Servicios**: las ocho tarjetas con precio, plazo y entregables. Di que salen de un único archivo de datos (`data.py`), así que el sitio, el agente y el PDF muestran los mismos precios.
3. **Preguntas frecuentes** y **Contacto** (rápido).
4. **Asistente virtual**: "aquí está el chat. A la izquierda hay preguntas de ejemplo y bajo cada respuesta se ve qué herramientas usó el agente y qué página del PDF lo respalda".

## 3. Cómo funciona por dentro (3 min)

Explica con el diagrama del README (o dibújalo):

> "Cuando el visitante escribe, el navegador manda el historial de la conversación por POST a `/api/chat`, una función serverless de Python en Vercel. Esa función ejecuta un **agente construido con LangGraph**."

Los cuatro conceptos, en palabras simples:

- **LLM (Claude)**: es el cerebro. Entiende la pregunta en español y decide qué hacer: responder directo o llamar a una herramienta. No sabe nuestros precios; por eso se los damos mediante herramientas.
- **Herramientas (tools)**: funciones de Python que el LLM puede invocar. Tengo seis:
  - *Consulta*: `consultar_servicios` y `consultar_disponibilidad_visitas`.
  - *Cálculo*: `cotizar_servicio`, `calcular_concreto` y `estimar_costo_construccion`.
  - *Acción*: `agendar_visita_tecnica`.
  - Más una séptima, `buscar_en_documentos`, que es el RAG.
- **RAG**: el PDF del catálogo (24 páginas) se parte en fragmentos, cada uno se convierte en un vector numérico (*embedding*) y se guarda en **Pinecone**. Cuando alguien pregunta por una política, la pregunta también se convierte en vector, Pinecone devuelve los fragmentos más parecidos, y Claude responde **solo con esa información**, citando la página.
- **LangGraph**: define el flujo como un grafo de dos nodos. El nodo *agente* llama al LLM; si el LLM pide herramientas, el grafo pasa al nodo *tools*, las ejecuta y vuelve al agente con los resultados; cuando ya no pide más, termina. Es un ciclo "pensar → usar herramienta → pensar" hasta tener la respuesta.

Código para mostrar (abre `andes_agent/graph.py`, función `construir_grafo`): las líneas `add_node("agente")`, `add_node("tools")`, `add_conditional_edges` y `add_edge("tools", "agente")`. Luego una herramienta corta, por ejemplo `calcular_concreto` en `tools.py`, señalando la descripción: "el LLM lee esta descripción para saber cuándo usarla".

## 4. Demo de las herramientas (4.5 min)

Escribe estas consultas en el chat publicado. Después de cada una, señala las **insignias de herramientas** bajo la respuesta.

| # | Escribe en el chat | Herramienta (tipo) | Qué comentar |
|---|---|---|---|
| 1 | `¿Qué servicios ofrecen y cuánto cuesta un estudio de suelos?` | `consultar_servicios` (**consulta**) | Lee el catálogo; el precio S/ 2,800 y el plazo no los inventa. |
| 2 | `¿Cuánto cuesta el diseño estructural de una casa de 120 m²?` | `cotizar_servicio` (**cálculo**) | 120 × S/ 18 = S/ 2,160, pero el mínimo es S/ 2,500; con IGV S/ 2,950. Muestra que aplicó la regla del mínimo. |
| 3 | `¿Cuánto concreto necesito para una losa de 5 x 4 metros con 20 cm de espesor?` | `calcular_concreto` (**cálculo**) | 4.00 m³ netos, 4.20 con 5 % de desperdicio, 41 bolsas de cemento. |
| 4 | `¿Cuánto costaría construir una casa de 150 m² con acabados estándar en Lima?` | `estimar_costo_construccion` (**cálculo**) | 150 × S/ 2,100 = S/ 315,000, con rango ±10 % y plazo de 6 a 9 meses. |
| 5 | `Quiero agendar una visita técnica` y luego responde lo que pida (nombre, teléfono, distrito, servicio, fecha y hora; por ejemplo "este sábado a las 9") | `consultar_disponibilidad_visitas` (**consulta**) y `agendar_visita_tecnica` (**acción**) | Pide los datos que faltan, verifica el turno y devuelve un código `VT-…`. Si el turno está ocupado, es parte de la demo: ofrece otro. |

Con estas consultas demuestras **más de tres herramientas y tres tipos distintos** (consulta, cálculo y acción). Di explícitamente: "esta es una herramienta de cálculo, esta de consulta, esta de acción".

> Importante: si usas la agenda, menciona que la reserva se puede enviar a un webhook (por ejemplo n8n) y que en esta versión la disponibilidad está simulada.

## 5. Demo del RAG (2.5 min)

1. Escribe: `¿Qué pasa si reprogramo una visita con menos de 24 horas?`
2. Señala la insignia morada **RAG**. La respuesta debe decir que se cobra un cargo de **S/ 80** (y que con 24 h o más es gratis), citando la **página 18**.
3. Abre el desplegable **"Fuente: Catalogo_Andes_Civil.pdf · página 18"** y muestra el fragmento recuperado.
4. Cambia a la pestaña del PDF, ve a la **página 18, sección 7.3 "Reprogramación de visitas y entregas"** y muestra que el texto coincide.
5. Segunda pregunta (rápida): `¿Cuánto dura la garantía y qué cubre?` → **página 19, sección 7.5** (doce meses; corrige errores u omisiones propias).

Explica por qué RAG: "las políticas no están en el modelo ni en una herramienta; están en el PDF. Si cambio el PDF y vuelvo a ejecutar el script de ingesta, el asistente responde con la información nueva sin tocar el código".

## 6. Cierre (30 s)

> "En resumen: un sitio publicado en Vercel, un agente en LangGraph con Claude, seis herramientas de tres tipos y un RAG sobre un PDF de 24 páginas en Pinecone. El código está en GitHub. Gracias."

---

## Preguntas que podría hacerte el profesor

- **¿Por qué usar herramientas si el LLM ya sabe calcular?** Porque los cálculos deben ser exactos y reproducibles, y los precios son del negocio; el LLM solo decide cuándo llamarlas.
- **¿Cómo sabe el LLM qué herramienta usar?** Lee el nombre, la descripción y los parámetros de cada función, y el prompt del sistema le indica cuándo usar cada una.
- **¿Qué diferencia hay entre una herramienta y el RAG?** La herramienta ejecuta una función (calcular, consultar, actuar). El RAG recupera texto de un documento para fundamentar la respuesta.
- **¿Qué es un embedding?** Un vector numérico que representa el significado de un texto; textos parecidos quedan cerca en el espacio vectorial, lo que permite buscar por significado y no solo por palabras.
- **¿Cómo evitas que invente?** El prompt le prohíbe inventar cifras y le obliga a usar herramientas o a citar la página del PDF.
- **¿Dónde se guarda la conversación?** En el navegador; en cada mensaje se reenvía el historial. El servidor no guarda estado.
- **¿Qué mejorarías?** Guardar las reservas en una base de datos o en n8n, agregar streaming de la respuesta y limitar el uso por usuario.

## Lista de verificación antes de grabar

- [ ] El sitio de Vercel abre y el chat responde (haz una prueba).
- [ ] Las variables `ANTHROPIC_API_KEY` y `PINECONE_API_KEY` están en Vercel y ya ejecutaste `python scripts/ingest_pinecone.py`.
- [ ] En la respuesta del RAG aparece la insignia **RAG** y la fuente con la página (si no aparece, Pinecone no está conectado y se usó el respaldo local).
- [ ] Cierra notificaciones, no muestres tus claves y revisa que el micrófono se escuche.
