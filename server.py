"""Servidor de la pantalla: página de la TV, panel /admin y su configuración.

Solo librería estándar. Guarda la configuración y las imágenes en DATA_DIR (volumen /data).
- GET  /api/config         público (la TV lo lee; no tiene nada secreto)
- PUT  /api/config         requiere ADMIN_PASSWORD
- POST /api/media          requiere ADMIN_PASSWORD; el cuerpo es la imagen tal cual
"""
import hmac
import json
import os
import re
import secrets
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = os.environ.get("DATA_DIR", "/data")
MEDIA = os.path.join(DATA, "media")
CONFIG = os.path.join(DATA, "config.json")
CLIENT_ID = os.environ.get("SPOTIFY_CLIENT_ID", "")
PASSWORD = os.environ.get("ADMIN_PASSWORD", "")
PORT = int(os.environ.get("PORT", "4245"))

STATIC = {"/": "index.html", "/index.html": "index.html", "/admin": "admin.html",
          "/admin.html": "admin.html", "/logo.png": "logo.png"}
TYPES = {"html": "text/html; charset=utf-8", "png": "image/png", "jpg": "image/jpeg",
         "webp": "image/webp", "gif": "image/gif"}
EXT = {"image/png": "png", "image/jpeg": "jpg", "image/webp": "webp", "image/gif": "gif"}
MEDIA_NAME = re.compile(r"^[a-f0-9]{16}\.(png|jpg|webp|gif)$")
MAX_UPLOAD = 15 * 1024 * 1024

DEFAULT = {"mode": "normal", "lyrics_offset_ms": 0, "screens": [], "force": None}


def load_config():
    try:
        with open(CONFIG) as f:
            return {**DEFAULT, **json.load(f)}
    except (OSError, ValueError):
        return dict(DEFAULT)


def clean_config(c):
    """Valida lo que manda el panel: solo campos conocidos, tipos correctos y tamaños acotados."""
    def num(v, lo, hi, default):
        try:
            return max(lo, min(hi, float(v)))
        except (TypeError, ValueError):
            return default

    screens = []
    for s in (c.get("screens") or [])[:50]:
        if not isinstance(s, dict):
            continue
        img = str(s.get("image") or "")
        if img and not (img.startswith("/media/") and MEDIA_NAME.match(img[7:])):
            img = ""
        screens.append({
            "id": re.sub(r"[^a-zA-Z0-9]", "", str(s.get("id") or ""))[:20] or secrets.token_hex(4),
            "name": str(s.get("name") or "")[:80],
            "enabled": bool(s.get("enabled")),
            "image": img,
            "title": str(s.get("title") or "")[:120],
            "text": str(s.get("text") or "")[:1000],
            "every_min": num(s.get("every_min"), 1, 1440, 10),
            "seconds": num(s.get("seconds"), 3, 600, 15),
        })
    force = c.get("force")
    if isinstance(force, dict) and any(s["id"] == force.get("id") for s in screens):
        force = {"id": str(force["id"]), "at": int(num(force.get("at"), 0, 1e13, 0))}
    else:
        force = None
    return {
        "mode": "karaoke" if c.get("mode") == "karaoke" else "normal",
        "lyrics_offset_ms": int(num(c.get("lyrics_offset_ms"), -5000, 5000, 0)),
        "screens": screens,
        "force": force,
    }


def save_config(c):
    os.makedirs(DATA, exist_ok=True)
    with open(CONFIG + ".tmp", "w") as f:
        json.dump(c, f, ensure_ascii=False, indent=1)
    os.replace(CONFIG + ".tmp", CONFIG)  # atómico: un corte de luz no deja el archivo a medias
    # Borra imágenes que ya no usa ninguna pantalla
    used = {s["image"][7:] for s in c["screens"] if s["image"]}
    for name in os.listdir(MEDIA) if os.path.isdir(MEDIA) else []:
        if MEDIA_NAME.match(name) and name not in used:
            os.remove(os.path.join(MEDIA, name))


class Handler(BaseHTTPRequestHandler):
    server_version = "pantalla"

    def send(self, code, body=b"", ctype="application/json", cache="no-store"):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False).encode()
        elif isinstance(body, str):
            body = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", cache)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def authorized(self):
        if not PASSWORD:
            self.send(503, {"error": "Falta la variable ADMIN_PASSWORD en el servidor"})
            return False
        given = self.headers.get("Authorization", "").removeprefix("Bearer ")
        if hmac.compare_digest(given.encode(), PASSWORD.encode()):
            return True
        time.sleep(1)  # frena intentos de adivinar la contraseña
        self.send(401, {"error": "Contraseña incorrecta"})
        return False

    def body(self, limit):
        n = int(self.headers.get("Content-Length") or 0)
        if n > limit:
            self.send(413, {"error": "Archivo demasiado grande (máx. 15 MB)"})
            return None
        return self.rfile.read(n)

    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/config.js":
            return self.send(200, "window.SPOTIFY_CLIENT_ID = %s;\n" % json.dumps(CLIENT_ID), "application/javascript")
        if path == "/api/config":
            return self.send(200, load_config())
        if path == "/api/auth":  # el panel comprueba la contraseña al entrar
            return self.authorized() and self.send(200, {"ok": True})
        if path.startswith("/media/") and MEDIA_NAME.match(path[7:]):
            try:
                with open(os.path.join(MEDIA, path[7:]), "rb") as f:
                    # El nombre es aleatorio y no cambia: se puede guardar en caché para siempre
                    return self.send(200, f.read(), TYPES[path.rsplit(".", 1)[1]], "public, max-age=31536000, immutable")
            except OSError:
                pass
        if path in STATIC:
            name = STATIC[path]
            with open(os.path.join(ROOT, name), "rb") as f:
                cache = "no-cache" if name.endswith(".html") else "public, max-age=3600"
                return self.send(200, f.read(), TYPES[name.rsplit(".", 1)[1]], cache)
        self.send(404, {"error": "No existe"})

    do_HEAD = do_GET

    def do_PUT(self):
        if self.path != "/api/config":
            return self.send(404, {"error": "No existe"})
        if not self.authorized():
            return None
        raw = self.body(1024 * 1024)
        if raw is None:
            return None
        try:
            c = clean_config(json.loads(raw))
        except (ValueError, AttributeError):
            return self.send(400, {"error": "JSON inválido"})
        save_config(c)
        self.send(200, c)

    def do_POST(self):
        if self.path != "/api/media":
            return self.send(404, {"error": "No existe"})
        if not self.authorized():
            return None
        ext = EXT.get(self.headers.get("Content-Type", "").split(";")[0].strip())
        if not ext:
            return self.send(415, {"error": "Solo imágenes PNG, JPG, WEBP o GIF"})
        raw = self.body(MAX_UPLOAD)
        if raw is None:
            return None
        os.makedirs(MEDIA, exist_ok=True)
        name = secrets.token_hex(8) + "." + ext
        with open(os.path.join(MEDIA, name), "wb") as f:
            f.write(raw)
        self.send(200, {"url": "/media/" + name})

    def log_request(self, code="-", size="-"):  # sin ruido por cada petición; solo errores
        if str(code)[:1] in ("4", "5"):
            super().log_request(code, size)


if __name__ == "__main__":
    print("Pantalla en el puerto", PORT, "| datos en", DATA, "| panel:", "activo" if PASSWORD else "SIN ADMIN_PASSWORD", flush=True)
    ThreadingHTTPServer(("", PORT), Handler).serve_forever()
