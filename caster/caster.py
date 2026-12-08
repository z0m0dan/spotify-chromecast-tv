"""Mantiene la pantalla de Spotify en el Chromecast y le pasa un token de acceso fresco.

- Si el Chromecast está libre (pantalla de fondo), le manda la página.
- Si alguien más está transmitiendo, no lo interrumpe; espera a que termine.
- El refresh token vive aquí (en /data), nunca en la TV.
"""
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

import pychromecast
from pychromecast.controllers.dashcast import DashCastController

CHROMECAST_IP = os.environ["CHROMECAST_IP"]
PAGE_URL = os.environ["PAGE_URL"]  # p. ej. https://chromecast.qbendicioncoffe.com/
# Cambia en cada arranque del caster: reiniciarlo obliga a la TV a bajar la página nueva.
# Los tokens van en el #, así que renovarlos no recarga la página.
PAGE = PAGE_URL + ("&" if "?" in PAGE_URL else "?") + "v=" + str(int(time.time()))
CLIENT_ID = os.environ["SPOTIFY_CLIENT_ID"]
SEED = os.environ["SPOTIFY_REFRESH_TOKEN"]
STATE = "/data/token.json"
CHECK_SECONDS = 30


def load_state():
    try:
        with open(STATE) as f:
            s = json.load(f)
    except (OSError, ValueError):
        s = {}
    # Token nuevo en la variable de entorno (volviste a conectar) -> manda la variable
    if s.get("seed") != SEED:
        s = {"seed": SEED, "rt": SEED}
    return s


def save_state(s):
    # Escritura atómica: si se corta la luz a medias no perdemos el token
    with open(STATE + ".tmp", "w") as f:
        json.dump(s, f)
    os.replace(STATE + ".tmp", STATE)


def refresh(s):
    body = urllib.parse.urlencode(
        {"grant_type": "refresh_token", "refresh_token": s["rt"], "client_id": CLIENT_ID}
    ).encode()
    with urllib.request.urlopen("https://accounts.spotify.com/api/token", body, timeout=20) as r:
        j = json.load(r)
    if j.get("refresh_token"):  # Spotify puede rotarlo; el anterior deja de servir
        s["rt"] = j["refresh_token"]
    save_state(s)
    return j["access_token"], time.time() + j["expires_in"] - 600


def connect():
    # ponytail: conexión por IP, sin mDNS, para que funcione dentro de Docker sin red host
    casts, browser = pychromecast.get_chromecasts(known_hosts=[CHROMECAST_IP])
    browser.stop_discovery()
    cast = next((c for c in casts if c.cast_info.host == CHROMECAST_IP), None)
    if not cast:
        raise RuntimeError("No encontré el Chromecast en " + CHROMECAST_IP)
    cast.wait(timeout=30)
    print("Conectado a", cast.name, flush=True)
    return cast


def main():
    state = load_state()
    token, expires = None, 0
    cast = None
    while True:
        try:
            cast = connect()
            dash = DashCastController()
            cast.register_handler(dash)
            shown = None
            while True:
                if time.time() > expires:
                    token, expires = refresh(state)
                app = cast.app_id
                free = app in (None, pychromecast.IDLE_APP_ID)
                ours = app == dash.supporting_app_id
                if ours and shown is None:
                    # Una sesión DashCast que no abrimos nosotros (p. ej. catt cast_site, que usa force)
                    # ya no escucha mensajes: se cierra y la volvemos a abrir.
                    cast.quit_app()
                    time.sleep(5)
                    continue
                if free or (ours and shown != token):
                    dash.load_url(PAGE + "#at=" + token)
                    shown = token
                    print("Página enviada a la TV", flush=True)
                time.sleep(CHECK_SECONDS)
        except urllib.error.HTTPError as e:
            print("Spotify rechazó el token (", e.code, "): vuelve a conectar en la página "
                  "y actualiza SPOTIFY_REFRESH_TOKEN", flush=True)
            time.sleep(300)
        except Exception as e:  # sin red, Chromecast apagado, Spotify caído: reintenta
            print("Error:", repr(e), "- reintento en 60 s", flush=True)
            time.sleep(60)
        if cast:
            cast.disconnect(timeout=5)
            cast = None


if __name__ == "__main__":
    main()
