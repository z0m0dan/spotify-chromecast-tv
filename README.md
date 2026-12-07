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
