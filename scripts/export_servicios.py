"""Exporta los servicios de andes_agent/data.py a public/data/servicios.json
para que la página de Servicios muestre exactamente los mismos precios que el agente.

    python scripts/export_servicios.py
"""
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from andes_agent.data import EMPRESA, SERVICIOS  # noqa: E402

salida = RAIZ / "public" / "data" / "servicios.json"
salida.parent.mkdir(parents=True, exist_ok=True)
campos = ["codigo", "nombre", "descripcion", "unidad", "precio_unitario", "precio_minimo", "plazo", "entregables", "requisitos", "nota"]
salida.write_text(
    json.dumps({"empresa": EMPRESA, "servicios": [{k: s.get(k) for k in campos} for s in SERVICIOS]}, ensure_ascii=False, indent=1),
    encoding="utf-8",
)
print("Exportado", salida)
