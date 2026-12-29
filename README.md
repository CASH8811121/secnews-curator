# secnews-curator

**Curador de noticias de ciberseguridad con aprobación humana.** Lee 13 fuentes, elige las 10 noticias
más relevantes, te las envía por Telegram y publica en LinkedIn **solo las que tú apruebas**.

Corre en [Claude Code Routines](https://claude.ai/code/routines), sin servidor propio.

> *English: a cybersecurity news curator built on Claude Code. It ranks RSS items, sends you a top 10
> on Telegram and posts to LinkedIn only what you approve. Prompts and docs are in Spanish.*

## Cómo se usa

El bot te envía un mensaje así (ejemplo ilustrativo):

```
1. [explotacion-activa] Título de la primera noticia - BleepingComputer (2h)
2. [brecha] Título de la segunda noticia - TheRecord (5h)
...
Responde: publicar 1,4,7
```

Tú contestas en lenguaje natural:

| Respuesta | Resultado |
|---|---|
| `publicar 1,4` o `dale al 3` | Redacta y publica esas noticias |
| `ninguno` o `paso` | Descarta la lista |
| `feeds` | Muestra el estado de las fuentes (solo en el modo por horario) |

## Cómo funciona

```mermaid
flowchart LR
    A[Feeds RSS] --> B[fetch_feeds.py<br/>descarga y deduplica]
    B --> C[Claude<br/>puntúa y arma el top 10]
    C --> D[Telegram]
    D --> E{¿Apruebas?}
    E -- Sí --> F[Claude redacta el post]
    F --> G[LinkedIn]
    E -- No --> H[Se descarta]
```

El trabajo se reparte en dos:

- **Python** hace lo que siempre debe dar el mismo resultado: descargar, deduplicar, enviar y publicar.
- **Claude** hace lo que requiere criterio: puntuar, resumir y redactar.

Cada noticia recibe de 0 a 100 puntos: relevancia (60), frescura (25) y peso de la fuente (15).

### Modos

| Rutina | Se dispara | Tiempo para responder |
|---|---|---|
| [`curator.md`](routines/curator.md) | Cada hora, por cron | Lista vigente por unas horas; la respuesta se procesa en esa corrida o en la siguiente |
| [`curator-ondemand.md`](routines/curator-ondemand.md) | Por API | 20 minutos, en la misma sesión |

`SETUP.md` explica el modo por horario, que es el recomendado para empezar. El modo por API necesita
un disparador externo que este repo no incluye.

## Instalación

Necesitas:

- Un plan de Claude con acceso a Routines
- Un bot de Telegram
- Una app de LinkedIn con el producto *Share on LinkedIn*
- Python 3.9 o superior, para las pruebas locales

Pasos:

1. Crea una **copia privada** de este repo. El sistema guarda su actividad en `state/`, y en un fork
   público quedaría a la vista.
2. Sigue [SETUP.md](SETUP.md). Toma entre 60 y 90 minutos la primera vez.

### Probar sin credenciales

```bash
pip install -r requirements.txt

# noticias de las últimas 24 horas, en JSON
python3 scripts/fetch_feeds.py 24

# ver el post que se enviaría a LinkedIn, sin publicarlo
echo '{"commentary":"Prueba","link":"https://example.com","title":"Título"}' \
  | python3 scripts/linkedin_post.py --dry-run
```

El primer comando marca las noticias como vistas. Para empezar de cero: `echo '[]' > state/seen.json`.

## Personalización

| Quiero cambiar | Archivo |
|---|---|
| Las fuentes y su peso | [`config/feeds.yaml`](config/feeds.yaml) |
| Qué noticias tienen prioridad | [`CLAUDE.md`](CLAUDE.md) |
| El tono y el formato de los posts | [`routines/`](routines) |

Con otras fuentes y otro criterio editorial, sirve para temas distintos a ciberseguridad.

## Estructura

```
CLAUDE.md               reglas del proyecto y criterio editorial
SETUP.md                instalación paso a paso
config/feeds.yaml       fuentes RSS
routines/               prompts de las rutinas
scripts/
  fetch_feeds.py        descarga, filtra por fecha y deduplica
  og_image.py           busca la imagen de portada de un artículo
  telegram_send.py      envía mensajes
  telegram_poll.py      lee tus respuestas
  telegram_api.py       cliente compartido de Telegram
  linkedin_post.py      publica en LinkedIn
state/                  memoria del sistema
```

En `state/` se guardan los enlaces ya vistos (`seen.json`), la lista pendiente (`pending.json`), el
último mensaje leído (`tg_offset.json`) y los formatos usados (`last_formats.json`).

## Seguridad

- **Credenciales:** van en variables de entorno. `.env` está en `.gitignore`; nunca lo subas.
- **Secretos en la nube:** lee la advertencia del paso 7 de [SETUP.md](SETUP.md) antes de configurarlos.
- **Quién puede aprobar:** solo se leen mensajes del chat configurado en `TELEGRAM_CHAT_ID`. Usa un
  chat privado: en un grupo, cualquier miembro podría aprobar.
- **Contenido externo:** las noticias son texto no confiable. `CLAUDE.md` indica tratarlas como datos,
  pero eso reduce el riesgo de *prompt injection*, no lo elimina.

## Limitaciones

- El token de LinkedIn vence a los 60 días y se renueva a mano.
- Apruebas la noticia, no el texto final: el post se redacta y se publica después de tu respuesta.
- La IA puede equivocarse. Revisa lo publicado, sobre todo cifras y CVE.
- Las noticias se marcan como vistas al descargarlas. Si una corrida falla después, no se repiten.

## Contribuir

Los *issues* y *pull requests* son bienvenidos: fuentes nuevas, correcciones u otros canales de salida.
Lee antes [CONTRIBUTING.md](CONTRIBUTING.md). Para reportar una vulnerabilidad, sigue [SECURITY.md](SECURITY.md).

## Licencia

[MIT](LICENSE). Puedes usarlo, modificarlo y distribuirlo, también con fines comerciales, si conservas
el aviso de licencia.

Proyecto independiente, sin afiliación con Anthropic, LinkedIn ni Telegram. Respeta los términos de
uso de esas plataformas y de los medios que enlazas.
