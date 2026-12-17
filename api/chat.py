"""Función serverless de Vercel: POST /api/chat

Entrada : {"messages": [{"role": "user"|"assistant", "content": "..."}]}
Salida  : {"reply": str, "tools": [...], "sources": [...]}
"""
import json
import os
import sys
import traceback
from http.server import BaseHTTPRequestHandler

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

MAX_MENSAJES = 20
MAX_CARACTERES = 2000

_grafo = None


def _get_grafo():
    global _grafo
    if _grafo is None:
        from andes_agent import construir_grafo

        _grafo = construir_grafo()
    return _grafo


def validar(cuerpo):
    msgs = cuerpo.get("messages") if isinstance(cuerpo, dict) else None
    if not isinstance(msgs, list) or not msgs:
        raise ValueError("Falta la lista 'messages'.")
    limpios = []
    for m in msgs[-MAX_MENSAJES:]:
        if not isinstance(m, dict) or m.get("role") not in ("user", "assistant"):
            raise ValueError("Cada mensaje necesita 'role' (user o assistant).")
        contenido = str(m.get("content", "")).strip()
        if not contenido:
            continue
        limpios.append({"role": m["role"], "content": contenido[:MAX_CARACTERES]})
    if not limpios or limpios[-1]["role"] != "user":
        raise ValueError("El último mensaje debe ser del usuario.")
    while limpios[0]["role"] != "user":  # el historial debe empezar con el usuario
        limpios.pop(0)
    return limpios


class handler(BaseHTTPRequestHandler):
    def _enviar(self, codigo, payload):
        cuerpo = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(cuerpo)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Allow", "POST, OPTIONS")
        self.end_headers()

    def do_GET(self):
        self._enviar(200, {"status": "ok", "mensaje": "Usa POST /api/chat"})

    def do_POST(self):
        try:
            largo = int(self.headers.get("Content-Length", 0))
            if largo <= 0 or largo > 100_000:
                return self._enviar(400, {"error": "Solicitud vacía o demasiado grande."})
            historial = validar(json.loads(self.rfile.read(largo).decode("utf-8")))
        except (ValueError, json.JSONDecodeError) as e:
            return self._enviar(400, {"error": str(e)})

        if not (os.environ.get("GOOGLE_API_KEY") or os.environ.get("GEMINI_API_KEY")):
            return self._enviar(500, {"error": "El servidor no tiene configurada la GOOGLE_API_KEY."})
        try:
            from andes_agent import responder

            self._enviar(200, responder(_get_grafo(), historial))
        except Exception:
            traceback.print_exc(file=sys.stderr)  # queda en los logs de Vercel
            self._enviar(500, {"error": "Tuve un problema procesando tu consulta. Inténtalo de nuevo en unos segundos."})
