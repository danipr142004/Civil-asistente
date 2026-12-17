"""Ingesta del PDF al RAG.  Ejecutar UNA VEZ (y de nuevo cada vez que cambies el PDF):

    python scripts/ingest_pinecone.py

Pasos:
  1. Lee el PDF página por página (pypdf).
  2. Parte cada página en fragmentos de ~900 caracteres con solape (para no cortar ideas).
  3. Guarda data/chunks.json (respaldo local, también sirve para inspeccionar los fragmentos).
  4. Si hay PINECONE_API_KEY: crea el índice (si no existe), calcula los embeddings con Pinecone
     Inference (multilingual-e5-large) y sube los vectores con su metadata (texto, página, capítulo).
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path

from pypdf import PdfReader

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

env = RAIZ / ".env"
if env.exists():
    for linea in env.read_text(encoding="utf-8").splitlines():
        if "=" in linea and not linea.strip().startswith("#"):
            k, v = linea.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))

TAM, SOLAPE = 900, 150


def limpiar(t: str) -> str:
    t = re.sub(r"Andes Civil Ingeniería S\.A\.C\.\s*", "", t, count=1)
    t = re.sub(r"Catálogo de servicios, tarifas y políticas de atención\s*Página \d+\s*", "", t)
    t = re.sub(r"[ \t]+", " ", t)
    return re.sub(r"\n{2,}", "\n", t).strip()


def partir(texto: str) -> list[str]:
    """Parte por oraciones, acumulando hasta TAM caracteres, con solape entre fragmentos."""
    frases = re.split(r"(?<=[.!?:])\s+|\n", texto)
    trozos, actual = [], ""
    for f in frases:
        if len(actual) + len(f) + 1 > TAM and actual:
            trozos.append(actual.strip())
            actual = actual[-SOLAPE:].split(" ", 1)[-1] + " "
        actual += f + " "
    if actual.strip():
        trozos.append(actual.strip())
    return [t for t in trozos if len(t) > 60]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdf", default=str(RAIZ / "docs" / "Catalogo_Andes_Civil.pdf"))
    ap.add_argument("--index", default=os.environ.get("PINECONE_INDEX", "andes-civil"))
    ap.add_argument("--namespace", default=os.environ.get("PINECONE_NAMESPACE", "catalogo"))
    a = ap.parse_args()

    mapa_path = RAIZ / "data" / "paginas_capitulos.json"
    capitulos = json.loads(mapa_path.read_text(encoding="utf-8")) if mapa_path.exists() else {}

    lector = PdfReader(a.pdf)
    chunks = []
    for n, pagina in enumerate(lector.pages, start=1):
        texto = limpiar(pagina.extract_text() or "")
        for i, trozo in enumerate(partir(texto)):
            chunks.append({"id": f"p{n:02d}-c{i}", "pagina": n, "capitulo": capitulos.get(str(n), ""), "texto": trozo})
    print(f"{len(lector.pages)} páginas -> {len(chunks)} fragmentos")

    (RAIZ / "data").mkdir(exist_ok=True)
    (RAIZ / "data" / "chunks.json").write_text(json.dumps(chunks, ensure_ascii=False, indent=1), encoding="utf-8")
    print("Guardado data/chunks.json")

    if not os.environ.get("PINECONE_API_KEY"):
        print("Sin PINECONE_API_KEY: solo se creó el respaldo local. Configura la clave y vuelve a ejecutar.")
        return

    from andes_agent.rag import EMBED_MODEL, _pinecone, embed
    from pinecone import ServerlessSpec

    pc = _pinecone()
    if not pc.has_index(a.index):
        print(f"Creando índice '{a.index}' (1024 dimensiones, coseno)...")
        pc.create_index(name=a.index, dimension=1024, metric="cosine",
                        spec=ServerlessSpec(cloud="aws", region="us-east-1"))
    index = pc.Index(a.index)
    stats = index.describe_index_stats()
    existentes = getattr(stats, "namespaces", None) or {}
    if a.namespace in existentes:  # re-ingesta limpia: borra la versión anterior del PDF
        index.delete(delete_all=True, namespace=a.namespace)

    LOTE = 48
    for i in range(0, len(chunks), LOTE):
        lote = chunks[i:i + LOTE]
        vectores = embed([c["texto"] for c in lote], "passage")
        index.upsert(
            vectors=[{"id": c["id"], "values": v,
                      "metadata": {"texto": c["texto"], "pagina": c["pagina"], "capitulo": c["capitulo"]}}
                     for c, v in zip(lote, vectores)],
            namespace=a.namespace,
        )
        print(f"  subidos {min(i + LOTE, len(chunks))}/{len(chunks)}")
    print(f"Listo: índice '{a.index}', namespace '{a.namespace}', modelo {EMBED_MODEL}.")


if __name__ == "__main__":
    main()
