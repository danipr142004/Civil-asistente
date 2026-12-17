"""RAG: búsqueda semántica en el PDF del negocio con Pinecone.

Flujo:
  1. scripts/ingest_pinecone.py parte el PDF en fragmentos y guarda sus vectores en Pinecone
     (embeddings multilingual-e5-large de Pinecone Inference, 1024 dimensiones).
  2. En cada consulta, la pregunta se convierte en vector y Pinecone devuelve los fragmentos
     más parecidos, con su página y capítulo.

Si no hay PINECONE_API_KEY (por ejemplo, pruebas locales), se usa una búsqueda por palabras
sobre data/chunks.json para que el proyecto siga funcionando.
"""
from __future__ import annotations

import json
import math
import os
import re
import unicodedata
from collections import Counter
from functools import lru_cache
from pathlib import Path

from langchain_core.tools import tool

RAIZ = Path(__file__).resolve().parent.parent
CHUNKS_PATH = RAIZ / "data" / "chunks.json"
EMBED_MODEL = "multilingual-e5-large"
DOCUMENTO = "Catalogo_Andes_Civil.pdf"


def _indice_nombre() -> str:
    return os.environ.get("PINECONE_INDEX", "andes-civil")


def _namespace() -> str:
    return os.environ.get("PINECONE_NAMESPACE", "catalogo")


@lru_cache(maxsize=1)
def _pinecone():
    from pinecone import Pinecone

    return Pinecone(api_key=os.environ["PINECONE_API_KEY"])


def embed(textos: list[str], tipo: str) -> list[list[float]]:
    """tipo: 'passage' para documentos, 'query' para preguntas."""
    pc = _pinecone()
    res = pc.inference.embed(
        model=EMBED_MODEL,
        inputs=textos,
        parameters={"input_type": tipo, "truncate": "END"},
    )
    return [list(e["values"]) if isinstance(e, dict) else list(e.values) for e in res]


def _campo(obj, nombre):
    """Lee un campo de la respuesta de Pinecone (soporta objetos y diccionarios según la versión del SDK)."""
    try:
        return obj[nombre]
    except (KeyError, TypeError):
        return getattr(obj, nombre)


def _buscar_pinecone(pregunta: str, k: int) -> list[dict]:
    vector = embed([pregunta], "query")[0]
    index = _pinecone().Index(_indice_nombre())
    r = index.query(vector=vector, top_k=k, include_metadata=True, namespace=_namespace())
    out = []
    for m in _campo(r, "matches"):
        md = _campo(m, "metadata")
        out.append(
            {
                "texto": md["texto"],
                "pagina": int(md["pagina"]),
                "capitulo": md.get("capitulo", ""),
                "score": round(float(_campo(m, "score")), 3),
            }
        )
    return out


# ------------------------------------------------------- respaldo sin Pinecone
def _tokens(s: str) -> list[str]:
    s = unicodedata.normalize("NFD", s.lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return [t for t in re.findall(r"[a-z0-9]+", s) if len(t) > 2]


@lru_cache(maxsize=1)
def _cargar_chunks() -> list[dict]:
    if not CHUNKS_PATH.exists():
        return []
    return json.loads(CHUNKS_PATH.read_text(encoding="utf-8"))


def _buscar_local(pregunta: str, k: int) -> list[dict]:
    chunks = _cargar_chunks()
    q = Counter(_tokens(pregunta))
    if not chunks or not q:
        return []
    n = len(chunks)
    docs = [Counter(_tokens(c["texto"])) for c in chunks]
    df = Counter(t for d in docs for t in d)
    puntajes = []
    for c, d in zip(chunks, docs):
        s = sum((1 + math.log(d[t])) * math.log(1 + n / df[t]) for t in q if t in d)
        puntajes.append((s, c))
    puntajes.sort(key=lambda x: x[0], reverse=True)
    return [
        {"texto": c["texto"], "pagina": c["pagina"], "capitulo": c.get("capitulo", ""), "score": round(s, 3)}
        for s, c in puntajes[:k]
        if s > 0
    ]


def recuperar(pregunta: str, k: int = 4) -> tuple[list[dict], str]:
    """Devuelve (fragmentos, motor) donde motor es 'pinecone' o 'local'."""
    if os.environ.get("PINECONE_API_KEY"):
        try:
            return _buscar_pinecone(pregunta, k), "pinecone"
        except Exception as e:  # índice sin crear, red caída, etc.
            print(f"[rag] Pinecone falló ({type(e).__name__}): usando respaldo local")
    return _buscar_local(pregunta, k), "local"


@tool(response_format="content_and_artifact")
def buscar_en_documentos(pregunta: str):
    """Busca en el catálogo oficial de la empresa (PDF) políticas, condiciones de atención,
    garantías, formas de pago, reprogramaciones, normativa, preguntas frecuentes y detalles
    de los servicios. Úsala para cualquier duda sobre reglas o condiciones de la empresa.
    Cita siempre la página que respalda tu respuesta.

    Args:
        pregunta: la duda del cliente escrita como frase completa, en español.
    """
    fragmentos, motor = recuperar(pregunta)
    if not fragmentos:
        return "No encontré información sobre eso en el catálogo.", []
    contenido = "\n\n".join(
        f"[Página {f['pagina']} - {f['capitulo']}]\n{f['texto']}" for f in fragmentos
    )
    fuentes = [
        {
            "documento": DOCUMENTO,
            "pagina": f["pagina"],
            "capitulo": f["capitulo"],
            "extracto": f["texto"][:280].replace("\n", " ") + ("..." if len(f["texto"]) > 280 else ""),
            "score": f["score"],
            "motor": motor,
        }
        for f in fragmentos
    ]
    return contenido, fuentes
