# Spotify en la TV

Muestra en un Chromecast el logo del negocio, la canción que suena en Spotify (en otro dispositivo) y las siguientes de la cola. El audio no se mueve.

## Despliegue (Dokploy)

- Build Type: **Dockerfile**. nginx escucha en el puerto **4245**.
- Variable de entorno: `SPOTIFY_CLIENT_ID` (de developer.spotify.com/dashboard).
- Redirect URI de la app de Spotify: la URL pública exacta, con `/` final.
- Logo opcional: agrega `logo.png` en la raíz del repo.

## Uso

1. Abre la URL en una computadora → **Conectar Spotify**.
2. Ejecuta el comando `catt cast_site "..."` que muestra la página (misma red que el Chromecast).
