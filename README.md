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

En una Pi la página guarda su propio refresh token y lo renueva sola, así que no necesita el servicio caster.

1. Raspberry Pi OS Lite (64-bit). Luego:
   ```bash
   sudo apt update && sudo apt install -y cage chromium   # en versiones viejas: chromium-browser
   sudo raspi-config nonint do_boot_behaviour B2          # login automático en consola
   ```
2. Al final de `~/.bash_profile`:
   ```bash
   if [ "$(tty)" = /dev/tty1 ]; then
     exec cage -- chromium --kiosk --noerrdialogs --disable-infobars --no-first-run \
       --password-store=basic https://chromecast.qbendicioncoffe.com/?pi
   fi
   ```
3. `sudo reboot`. La primera vez aparece **Conectar Spotify**: con un teclado/mouse conectado a la Pi, inicia sesión con la cuenta del negocio. Desde ahí arranca sola en cada reinicio.

No uses `--incognito`: el token se guarda en el perfil de Chromium. Si Spotify revoca el token, la pantalla vuelve a mostrar **Conectar Spotify**.
