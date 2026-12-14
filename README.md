# Spotify en la TV

Muestra en un Chromecast el logo del negocio, la canción que suena en Spotify (en otro dispositivo) y las siguientes de la cola. El audio no se mueve.

Son dos servicios en Dokploy, los dos desde este repo:

| Servicio | Dockerfile | Qué hace |
|---|---|---|
| **web** | `Dockerfile` | La página. nginx en el puerto **4245**. Va expuesta por el túnel de Cloudflare. |
| **caster** | `caster/Dockerfile` | Vigila el Chromecast: si está libre le manda la página y cada ~50 min le pasa un token nuevo de Spotify. Sin dominio. |

## Variables de entorno

**web**
- `SPOTIFY_CLIENT_ID`

**caster**
- `SPOTIFY_CLIENT_ID`
- `SPOTIFY_REFRESH_TOKEN`: lo da la página al tocar **Conectar Spotify**.
- `CHROMECAST_IP`: IP fija del Chromecast en tu red (resérvala en el router).
- `PAGE_URL`: `https://chromecast.qbendicioncoffe.com/` (usa `https://chromecast.qbendicioncoffe.com/?lite` si el Chromecast va lento: quita blur y animaciones)
- Volumen montado en `/data` (guarda el token renovado).

## Primera vez

1. Despliega **web** y abre la URL → **Conectar Spotify** → copia el token.
2. Pon el token en `SPOTIFY_REFRESH_TOKEN` del **caster** y despliégalo.
3. En los logs del caster debe aparecer `Página enviada a la TV`.

## Raspberry Pi (sin caster)

En una Pi la página guarda su propio refresh token y lo renueva sola, así que no necesita el servicio caster. Todo se configura por SSH desde otra PC; la Pi no necesita teclado.

1. Graba **Raspberry Pi OS Lite (64-bit)** con Raspberry Pi Imager (activa SSH y el Wi-Fi ahí). Por SSH:
   ```bash
   sudo apt update && sudo apt install -y cage chromium   # en versiones viejas: chromium-browser
   sudo raspi-config nonint do_boot_behaviour B2          # login automático en consola
   ```
2. Al final de `~/.bash_profile`:
   ```bash
   if [ "$(tty)" = /dev/tty1 ]; then
     # Tras un corte de luz, que Chromium no ofrezca "restaurar páginas"
     sed -i 's/"exited_cleanly":false/"exited_cleanly":true/; s/"exit_type":"[^"]*"/"exit_type":"Normal"/' \
       ~/.config/chromium/Default/Preferences 2>/dev/null
     export XCURSOR_THEME=default
     exec cage -- chromium --kiosk --noerrdialogs --disable-infobars --no-first-run \
       --password-store=basic --lang=es --disable-features=Translate --hide-crash-restore-bubble \
       --disable-pinch --overscroll-history-navigation=0 \
       "https://chromecast.qbendicioncoffe.com/?pi#rt=$(cat ~/spotify-rt 2>/dev/null)"
   fi
   ```
3. En otra PC abre `https://chromecast.qbendicioncoffe.com/`, pulsa **Conectar Spotify** con la cuenta del negocio y copia el valor que aparece. Luego:
   ```bash
   ssh usuario@raspberrypi.local
   echo 'VALOR_COPIADO' > ~/spotify-rt && chmod 600 ~/spotify-rt && sudo reboot
   ```

**Puntero invisible.** La página oculta el puntero, pero cage dibuja el suyo al arrancar si hay un mouse conectado. Para que nunca se vea, instala un cursor transparente (una sola vez):
```bash
python3 -c '
import os, struct
d = os.path.expanduser("~/.icons/default/cursors"); os.makedirs(d, exist_ok=True)
img = struct.pack("<9I", 36, 0xfffd0002, 24, 1, 1, 1, 0, 0, 0) + b"\0" * 4
data = b"Xcur" + struct.pack("<3I", 16, 0x10000, 1) + struct.pack("<3I", 0xfffd0002, 24, 28) + img
for n in ["default", "left_ptr", "text", "pointer", "hand2", "xterm"]:
    open(os.path.join(d, n), "wb").write(data)
'
```

El token va después del `#`, así que nunca sale de la Pi. Solo se usa cuando cambia; si Spotify lo renueva, la página guarda el nuevo. No uses `--incognito`: el token vive en el perfil de Chromium. Si Spotify lo revoca, la pantalla lo indica: repite el paso 3.

También se puede conectar con teclado en la propia Pi abriendo `/?pi` (sin `#rt=`) y pulsando **Conectar Spotify**.
