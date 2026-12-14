# Spotify en la TV

Muestra en un Chromecast el logo del negocio, la canción que suena en Spotify (en otro dispositivo) y las siguientes de la cola. El audio no se mueve.

Son dos servicios en Dokploy, los dos desde este repo:

| Servicio | Dockerfile | Qué hace |
|---|---|---|
| **web** | `Dockerfile` | La página de la TV y el panel `/admin`. Servidor Python (sin dependencias) en el puerto **4245**. Va expuesta por el túnel de Cloudflare. |
| **caster** | `caster/Dockerfile` | Vigila el Chromecast: si está libre le manda la página y cada ~50 min le pasa un token nuevo de Spotify. Sin dominio. |

## Variables de entorno

**web**
- `SPOTIFY_CLIENT_ID`
- `ADMIN_PASSWORD`: contraseña del panel `/admin`. Usa una larga: el panel está en internet.
- Volumen montado en `/data` (guarda la configuración del panel y las imágenes). Usa un volumen distinto al del caster, p. ej. `spotify-web-data`.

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

## Panel `/admin`

En `https://chromecast.qbendicioncoffe.com/admin`, con la contraseña `ADMIN_PASSWORD`:

- **Modo de la TV**
  - *Normal*: carátula grande y las 3 siguientes.
  - *Karaoke*: la letra sincronizada (de [LRCLIB](https://lrclib.net), gratis y sin clave) marcando la línea que suena, y solo la canción siguiente. Si una canción no tiene letra sincronizada, se ve como en modo normal. Si la letra va desfasada, ajusta los milisegundos.
- **Pantallas**: menú, promociones o avisos con imagen y/o texto. Cada una aparece cada *X* minutos durante *Y* segundos. **Mostrar ahora en la TV** la lanza al momento para probarla.

La TV lee los cambios cada 20 segundos, sin recargar.

Prueba del servidor: `python3 test_server.py`.

## Raspberry Pi (sin caster)

En una Pi la página guarda su propio refresh token y lo renueva sola, así que no necesita el servicio caster. Todo se configura por SSH desde otra PC; la Pi no necesita teclado.

1. Graba **Raspberry Pi OS Lite (64-bit)** con Raspberry Pi Imager (activa SSH y el Wi-Fi ahí). Por SSH:
   ```bash
   sudo apt update && sudo apt install -y cage chromium   # en versiones viejas: chromium-browser
   sudo raspi-config nonint do_boot_behaviour B2          # login automático en consola
   ```
2. En `~/.bash_profile`:
   ```bash
   [ -f ~/.profile ] && . ~/.profile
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

**Puntero invisible.** Chromium dibuja la flecha del tema Adwaita al arrancar, aunque no haya mouse (el `cursor: none` de la página solo aplica cuando el puntero se mueve). Para que nunca se vea, crea copias transparentes de los cursores de Adwaita en tu carpeta (una sola vez; no toca los del sistema):
```bash
python3 - <<"FIN"
import os, struct
src = "/usr/share/icons/Adwaita/cursors"
for theme in ["Adwaita", "default"]:
    dst = os.path.expanduser("~/.icons/%s/cursors" % theme); os.makedirs(dst, exist_ok=True)
    for name in os.listdir(src):
        d = bytearray(open(os.path.join(src, name), "rb").read())
        if d[:4] != b"Xcur": continue
        hdr, ver, ntoc = struct.unpack_from("<3I", d, 4)
        for i in range(ntoc):
            typ, sub, pos = struct.unpack_from("<3I", d, hdr + i * 12)
            if typ == 0xfffd0002:
                w, h = struct.unpack_from("<2I", d, pos + 16)
                d[pos + 36:pos + 36 + w * h * 4] = bytes(w * h * 4)  # píxeles transparentes
        open(os.path.join(dst, name), "wb").write(d)
FIN
```

**Ojo:** el bloque del kiosko va en `~/.bash_profile`, no en `~/.bashrc`. Si `~/.bash_profile` existe, bash ya no lee `.profile` ni `.bashrc` al iniciar sesión; por eso empieza cargando `~/.profile`.

El token va después del `#`, así que nunca sale de la Pi. Solo se usa cuando cambia; si Spotify lo renueva, la página guarda el nuevo. No uses `--incognito`: el token vive en el perfil de Chromium. Si Spotify lo revoca, la pantalla lo indica: repite el paso 3.

También se puede conectar con teclado en la propia Pi abriendo `/?pi` (sin `#rt=`) y pulsando **Conectar Spotify**.
