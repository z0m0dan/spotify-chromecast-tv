"""Prueba del servidor: python3 test_server.py (sin dependencias)."""
import json
import os
import tempfile
import threading
import urllib.error
import urllib.request

os.environ.update(DATA_DIR=tempfile.mkdtemp(), ADMIN_PASSWORD="clave", SPOTIFY_CLIENT_ID="abc'</script>")
import server  # noqa: E402

httpd = server.ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
threading.Thread(target=httpd.serve_forever, daemon=True).start()
BASE = "http://127.0.0.1:%d" % httpd.server_port


def req(method, path, body=None, pw=None, ctype=None):
    h = {}
    if pw:
        h["Authorization"] = "Bearer " + pw
    if ctype:
        h["Content-Type"] = ctype
    try:
        with urllib.request.urlopen(urllib.request.Request(BASE + path, body, h, method=method)) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


# Página, panel y client id escapado como JSON (no rompe el JS)
assert req("GET", "/")[0] == 200 and req("GET", "/admin")[0] == 200
assert req("GET", "/config.js")[1] == b'window.SPOTIFY_CLIENT_ID = "abc\'</script>";\n'
# Nada fuera de la lista blanca
for p in ["/server.py", "/../server.py", "/media/../config.json", "/%2e%2e/server.py"]:
    assert req("GET", p)[0] == 404, p

# Sin contraseña correcta no se puede cambiar nada
assert req("GET", "/api/auth", pw="mala")[0] == 401
assert req("GET", "/api/auth", pw="clave")[0] == 200
assert req("PUT", "/api/config", b"{}", pw="mala")[0] == 401
assert req("POST", "/api/media", b"x", pw="clave", ctype="text/html")[0] == 415

# Subir imagen y usarla en una pantalla
code, body = req("POST", "/api/media", b"\x89PNG fake", pw="clave", ctype="image/png")
img = json.loads(body)["url"]
assert code == 200 and req("GET", img) == (200, b"\x89PNG fake")

cfg = {"mode": "karaoke", "lyrics_offset_ms": 99999, "screens": [
    {"id": "menu", "name": "Menú", "enabled": True, "image": img, "every_min": 0, "seconds": "20"},
    {"id": "x", "image": "https://evil.example/a.png", "title": "<b>hola</b>"},
], "force": {"id": "menu", "at": 1}, "extra": "se ignora"}
code, body = req("PUT", "/api/config", json.dumps(cfg).encode(), pw="clave", ctype="application/json")
saved = json.loads(body)
assert code == 200 and saved == json.loads(req("GET", "/api/config")[1])
assert saved["mode"] == "karaoke" and saved["lyrics_offset_ms"] == 5000 and "extra" not in saved
assert saved["screens"][0]["every_min"] == 1 and saved["screens"][0]["seconds"] == 20  # acotados
assert saved["screens"][1]["image"] == ""  # solo imágenes subidas aquí
assert saved["force"] == {"id": "menu", "at": 1}

# Al quitar la imagen de la pantalla, el archivo se borra
cfg["screens"][0]["image"] = ""
req("PUT", "/api/config", json.dumps(cfg).encode(), pw="clave", ctype="application/json")
assert req("GET", img)[0] == 404

print("ok")
