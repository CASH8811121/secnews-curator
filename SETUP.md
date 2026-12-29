# Guía de instalación — curador de noticias de ciberseguridad

Sistema que lee feeds de seguridad, arma un top 10, te lo manda por Telegram, espera tu aprobación
y publica en LinkedIn. Todo corre en **Claude Code Routines (cloud)**: una sola rutina programada,
sin servidores propios ni n8n.

**Tiempo estimado:** 60–90 min la primera vez. La mayor parte se va en el token de LinkedIn.

---

## Cómo funciona (léelo antes de instalar)

Una única rutina se ejecuta cada hora y hace tres fases en orden:

| Fase | Qué hace |
|---|---|
| **0 — Preflight** | Verifica variables de entorno y salida a internet. Si falta algo, aborta. |
| **1 — Aprobaciones** | Lee tus respuestas de Telegram (`getUpdates`), redacta y publica lo aprobado. |
| **2 — Curación** | Lee los feeds, puntúa, arma el top 10 nuevo y te lo manda por Telegram. |

La aprobación funciona por **polling**, no por webhook: es la rutina la que consulta a Telegram.
Por eso hay hasta 1 hora de latencia entre que respondes y que se publica. Es el precio de no
tener un relay externo.

**El estado vive en `state/`** dentro del repo, commiteado en cada corrida:

- `seen.json` — enlaces ya procesados (evita repetir noticias)
- `pending.json` — el top 10 esperando tu respuesta
- `tg_offset.json` — último mensaje de Telegram leído

Si `state/` no se persiste en `main`, el sistema pierde la memoria y repite todo. Es el punto de
falla más común.

---

## Requisitos previos

- Cuenta de Claude con plan de pago (Routines está en research preview para Pro, Max, Team y Enterprise)
- Cuenta de GitHub
- Python 3.9+ y git en tu máquina (solo para las pruebas locales)
- Una app en LinkedIn Developers con el producto **Share on LinkedIn** aprobado

---


## Paso 1 — Preparar el repo

```bash
# usa TU copia privada, no este repo publico: state/ se commitea en cada corrida
git clone https://github.com/TU_USUARIO/secnews-curator.git
cd secnews-curator
```


**Importante:** `state/` **sí** se commitea (es la memoria del sistema). `.env` **nunca**.

```bash
pip install -r requirements.txt
```

---

## Paso 2 — Validar los feeds

Antes de automatizar nada, comprueba que las 13 fuentes respondan:

```bash
python3 scripts/fetch_feeds.py 24 > /tmp/items.json
# los feeds caídos salen por stderr como: WARN <nombre>: 0 entradas
python3 -c "import json;print(len(json.load(open('/tmp/items.json'))),'items')"
```

Borra de `config/feeds.yaml` los que fallen. Después **limpia el dedupe**, o esas noticias quedarán
marcadas como vistas y no aparecerán en la primera corrida real:

```bash
echo '[]' > state/seen.json
```

Para agregar fuentes propias, el formato de `config/feeds.yaml` es:

```yaml
  - {name: NombreCorto, url: "https://...", weight: 0.8, lang: en, cat: research}
```

`weight` (0–1) pondera el 15 % del puntaje. `cat` es informativo y sirve para clasificar.

---

## Paso 3 — Crear el bot de Telegram

1. En Telegram, habla con **@BotFather** → `/newbot` → nombre y username → te entrega el **token**.
2. Escríbele cualquier mensaje a tu bot recién creado. Sin esto el chat no existe y no puedes
   obtener el `chat_id`.
3. Obtén tu `chat_id`:

```bash
curl -s "https://api.telegram.org/bot<TU_TOKEN>/getUpdates" | python3 -m json.tool | grep -A3 '"chat"'
```

Busca el campo `"id"` dentro de `"chat"`. Ese número es tu `TELEGRAM_CHAT_ID`.

El script `telegram_poll.py` **filtra por ese chat_id**: si alguien más encuentra tu bot y le
escribe, se ignora. Sin ese filtro, cualquiera podría disparar publicaciones en tu LinkedIn.

---

## Paso 4 — Obtener el token de LinkedIn

Es la parte más tediosa. La app entrega tokens de **60 días sin refresh token**, así que este
paso se repite cada dos meses.

**4.1** En [LinkedIn Developers](https://www.linkedin.com/developers/apps), abre tu app y confirma
que el producto **Share on LinkedIn** esté aprobado (pestaña *Products*). Sin él, la publicación
devuelve 403 sin importar el token.

**4.2** En *Auth*, agrega una redirect URL. Sirve `https://localhost:8080/callback` aunque no tengas
nada escuchando ahí — solo necesitas leer el parámetro de la URL del navegador.

**4.3** Abre esta URL en el navegador (reemplaza `CLIENT_ID`):

```
https://www.linkedin.com/oauth/v2/authorization?response_type=code&client_id=CLIENT_ID&redirect_uri=https%3A%2F%2Flocalhost%3A8080%2Fcallback&scope=openid%20profile%20w_member_social&state=abc123
```

Autoriza. El navegador va a fallar al cargar (normal) pero la barra de direcciones tendrá
`?code=AQT...`. Copia ese código; **caduca en 30 segundos**, así que ten el siguiente comando listo.

**4.4** Cámbialo por el access token:

```bash
curl -X POST https://www.linkedin.com/oauth/v2/accessToken \
  -d grant_type=authorization_code \
  -d code='EL_CODE' \
  -d client_id='CLIENT_ID' \
  -d client_secret='CLIENT_SECRET' \
  -d redirect_uri='https://localhost:8080/callback'
```

La respuesta trae `access_token` y `expires_in` (5184000 segundos = 60 días).

**4.5** Obtén tu URN de autor:

```bash
curl -s -H "Authorization: Bearer EL_TOKEN" https://api.linkedin.com/v2/userinfo
```

El campo `sub` es tu ID. Tu `LINKEDIN_AUTHOR_URN` es `urn:li:person:<sub>`.

**Anota la fecha de vencimiento en tu calendario.** Cuando expire, la rutina reportará por Telegram
un error 401 explícito, pero mejor adelantarse.

---

## Paso 5 — Prueba local de extremo a extremo

```bash
cp .env.example .env    # llena los 5 valores
set -a && source .env && set +a
```

Prueba cada pieza por separado:

```bash
# Telegram salida
echo "prueba curador" | python3 scripts/telegram_send.py

# Telegram entrada: responde algo al bot desde el celular, luego:
python3 scripts/telegram_poll.py    # debe devolver tu mensaje
python3 scripts/telegram_poll.py    # debe devolver [] — confirma que el offset avanza

# Extracción de miniatura
python3 scripts/og_image.py https://www.bleepingcomputer.com/

# Publicación: primero el payload, sin tocar LinkedIn
cat > /tmp/draft.json << 'EOF'
{"commentary":"Prueba de publicación automatizada.","link":"https://www.cisa.gov/known-exploited-vulnerabilities-catalog","title":"Catálogo KEV de CISA","description":"Vulnerabilidades con explotación confirmada.","image_url":""}
EOF
cat /tmp/draft.json | python3 scripts/linkedin_post.py --dry-run

# Si el payload se ve bien, publica de verdad
cat /tmp/draft.json | python3 scripts/linkedin_post.py
```

Borra ese post de LinkedIn a mano después. **Este paso no se salta:** un error de la API es mucho
más caro de diagnosticar dentro de una rutina desatendida que en tu terminal.

```bash
git add -A && git commit -m "curador de noticias de ciberseguridad" && git push
```

---

## Paso 6 — Conectar GitHub con Claude Code

En `claude.ai/code`, entra a los ajustes de GitHub e instala la app de Claude Code dándole acceso
a tu repo. Sin esto el repositorio no aparece en el desplegable al crear la rutina.

---

## Paso 7 — Configurar el entorno cloud

En la sección de **Environments** del entorno cloud:

**Setup script:** `bash scripts/setup.sh`

El sandbox es efímero: se recrea en cada ejecución, así que las dependencias se instalan cada vez.

**Variables de entorno:**

| Variable | Valor |
|---|---|
| `TELEGRAM_BOT_TOKEN` | el de BotFather |
| `TELEGRAM_CHAT_ID` | el número del paso 3 |
| `LINKEDIN_ACCESS_TOKEN` | el del paso 4.4 |
| `LINKEDIN_AUTHOR_URN` | `urn:li:person:<sub>` |
| `LINKEDIN_API_VERSION` | `202608` |

> **Sobre los secretos:** el campo de variables de entorno de Claude Code en la web advierte
> explícitamente que no se agreguen credenciales, y la inyección segura de secrets para sesiones
> cloud sigue siendo una petición abierta del producto. Aquí vas a meter dos tokens de todos modos.
> Mitigación: ambos son de bajo radio de impacto (el bot solo responde a tu chat, el token de
> LinkedIn solo tiene `w_member_social` y expira en 60 días) y ambos se revocan en 30 segundos.
> Si la UI ya expone un campo *Secrets* separado, úsalo en lugar del de variables.

**Dominios permitidos** (solo si el entorno pide allowlist): `api.telegram.org`, `api.linkedin.com`,
más los dominios de los feeds. Si no existe ese campo, el egress es abierto y la Fase 0 lo confirma.

---

## Paso 8 — Crear la rutina

`claude.ai/code/routines` → **New routine**:

| Campo | Valor |
|---|---|
| Nombre | `curador-ciberseguridad` |
| Repositorio | tu repo |
| Environment | el del paso 7 |
| Prompt | el contenido **completo** de `routines/curator.md` |
| Trigger | Schedule → cron `0 12-23 * * *` |
| Conectores | **quítalos todos** — solo necesita bash y el repo |

El cron va en UTC: `12-23` equivale a 07:00–18:00 hora de Colombia (UTC−5). La cadencia mínima
documentada es horaria.

**Activa "Allow unrestricted branch pushes".** Por defecto las rutinas pushean a ramas con prefijo
`claude/`; si `state/` no llega a `main`, el sistema pierde la memoria y repite las mismas noticias
en cada corrida. Es el error más común de esta configuración.

---

## Paso 9 — Primera corrida supervisada

Dispara la rutina a mano desde la UI y revisa en este orden:

1. **Fase 0 pasa** — no falta ninguna variable y hay salida a `api.telegram.org`.
2. **Llega el mensaje a Telegram** con 10 items numerados y clasificados.
3. **Hay un commit** de `state/pending.json` en la rama `main`.

Si la Fase 0 aborta por egress, el diseño cloud no es viable en tu entorno y hay que mover la
rutina a local (Claude Code Desktop → Routines → New → Local), que lee tu `.env` directamente pero
exige el equipo encendido.

---

## Paso 10 — Aprobar y publicar

Responde al bot: `publicar 1,4`. También entiende `dale al 3`, `ninguno` y `feeds`.

En la siguiente corrida (hasta 1 hora después) la Fase 1 recoge tu respuesta, redacta los posts y
publica. Recibirás confirmación o el error exacto por Telegram.

Revisa el resultado en LinkedIn. Si el tono no te convence, **ajusta `CLAUDE.md`, no el prompt de la
rutina**: ahí vive el criterio editorial y es lo único que vas a tocar seguido.

---

## Mantenimiento

| Cada | Qué |
|---|---|
| 60 días | Regenerar el token de LinkedIn (paso 4.3 en adelante) |
| Mensual | Revisar avisos `AVISO: feed X caído` y limpiar `config/feeds.yaml` |
| Cuando aburra | Ajustar el criterio editorial en `CLAUDE.md` |

`seen.json` se autolimita a los últimos 4000 enlaces, no requiere mantenimiento.

---

## Problemas frecuentes

| Síntoma | Causa probable |
|---|---|
| La rutina repite las mismas noticias | `state/` no llega a `main`; falta *Allow unrestricted branch pushes* |
| 401 al publicar | Token de LinkedIn vencido (60 días) |
| 403 al publicar | Producto *Share on LinkedIn* no aprobado en la app |
| 422 al publicar | Caracteres reservados sin escapar; `linkedin_post.py` ya lo maneja, revisa el `--dry-run` |
| No llegan mensajes de Telegram | `TELEGRAM_CHAT_ID` equivocado, o no le escribiste al bot primero |
| El poll devuelve siempre `[]` | El offset ya consumió los mensajes; borra `state/tg_offset.json` |
| Sin miniatura en el post | El artículo no expone `og:image`; se publica igual y LinkedIn scrapea lo que encuentre |
| La Fase 0 aborta | Falta una variable de entorno o el sandbox no tiene salida a internet |
