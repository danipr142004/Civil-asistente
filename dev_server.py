"""Servidor local para probar sin Vercel CLI:  python dev_server.py  ->  http://localhost:3000

Sirve public/ y reutiliza exactamente el mismo handler de api/chat.py.
Lee las claves desde .env si existe.
"""
import os
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ))

env = RAIZ / ".env"
if env.exists():
    for linea in env.read_text(encoding="utf-8").splitlines():
        if "=" in linea and not linea.strip().startswith("#"):
            k, v = linea.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))

from api.chat import handler as ChatHandler  # noqa: E402


class Local(SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=str(RAIZ / "public"), **kw)

    def do_POST(self):
        if self.path.split("?")[0] == "/api/chat":
            return ChatHandler.do_POST(self)
        self.send_error(404)

    _enviar = ChatHandler._enviar


if __name__ == "__main__":
    puerto = int(os.environ.get("PORT", 3000))
    print(f"Sitio local en http://localhost:{puerto}")
    ThreadingHTTPServer(("127.0.0.1", puerto), Local).serve_forever()
