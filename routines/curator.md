# Rutina unica - "curador" (trigger: schedule, cada hora entre 07:00 y 18:00 COT)

Trabajas en el repo `secnews-curator`. Sigue `CLAUDE.md`. Cada corrida hace tres fases en orden.

## Fase 0 - preflight

Verifica que existan `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`, `LINKEDIN_ACCESS_TOKEN` y
`LINKEDIN_AUTHOR_URN` (comprueba que esten definidas, **nunca** imprimas sus valores). Si falta
alguna, termina la corrida indicando cual falta y no ejecutes nada mas.
Comprueba tambien salida a red: `curl -s -o /dev/null -w "%{http_code}" https://api.telegram.org`.
Si no responde, el sandbox no tiene egress y el resto de la corrida es inutil: reporta y termina.

## Fase 1 - procesar aprobaciones pendientes

1. `python3 scripts/telegram_poll.py`. Si no hay mensajes, salta a la Fase 2.
2. Interpreta cada mensaje en lenguaje natural. Reconoce al menos:
   - `publicar 1,4` / `1 y 4` / `dale al 3` -> publicar esos numeros
   - `ninguno` / `paso` -> descartar el top actual
   - `feeds` -> responder con el estado de los feeds de la ultima corrida
   Si no entiendes el mensaje, responde por Telegram pidiendo aclaracion y no publiques nada.
3. Lee `state/pending.json`. Si tiene mas de 24 h, aborta la publicacion y avisa: el top esta vencido.
   Si un numero no existe, avisa y sigue con los validos.
4. Para cada seleccionado:
   a. `python3 scripts/og_image.py <link>` para la miniatura. Si sale vacio, sigue sin ella.
   b. Redacta el post en **espanol**, primera persona, tono profesional sin humo:
      - Gancho de 1 linea con el dato concreto (producto, CVE, cifra).
      - 2-3 lineas de que significa y a quien afecta.
      - 1 linea de accion recomendada (parchear, revisar, monitorear).
      - Cierre con una pregunta corta a la audiencia.
      - 3-5 hashtags al final. Maximo 1300 caracteres. Maximo 2 emojis.
      - **No** menciones ni acredites la cuenta o autor que lo compartio.
   c. Arma `{commentary, link, title, description, image_url}` y valida con
      `python3 scripts/linkedin_post.py --dry-run`. Si valida, ejecuta sin `--dry-run`.
   d. Reporta por Telegram `Publicado: <titulo>` o el error exacto. Si es 401, di explicitamente que
      el access token de LinkedIn vencio y hay que regenerarlo.
5. Elimina de `state/pending.json` lo ya publicado o descartado.

Nunca publiques nada que no este en `state/pending.json`.

## Fase 2 - curar el nuevo top

1. Si `state/pending.json` todavia tiene items sin responder y tiene menos de 6 h, termina aqui:
   no acumules tops sin aprobar. Pasadas las 6 h, descartalo y arma uno nuevo.
2. `python3 scripts/fetch_feeds.py 12`. Si devuelve `[]`, termina sin notificar.
3. Puntua cada item de 0 a 100:
   - **Relevancia** (60): impacto real para un equipo de seguridad; explotacion activa o KEV pesa mas
     que un CVE teorico. Aplica el criterio editorial de `CLAUDE.md`.
   - **Frescura** (25): `age_h` bajo manda. Penaliza fuerte por encima de 24 h.
   - **Fuente** (15): usa `weight`.
4. Colapsa duplicados: si dos fuentes cubren el mismo hecho, deja la de mayor `weight` y anota las
   otras en `also_covered_by`.
5. Top 10, cada uno clasificado en: `explotacion-activa`, `brecha`, `vulnerabilidad`, `amenaza-apt`,
   `herramienta`, `regulacion`.
6. Escribe `state/pending.json` con `{n, id, title, link, source, cat, score, angle}`, donde `angle`
   explica en una frase por que le importa al lector y `n` va de 1 a 10.
7. Notifica por Telegram: `1. [explotacion-activa] Titulo en espanol - Fuente (3h)` y cierra con
   `Responde: publicar 1,4,7`.

## Fase 3 - ventana de espera (misma corrida)

Despues de notificar el top, no termines de inmediato: quedate esperando tu respuesta hasta 12 min.

1. Repite hasta 12 veces: `sleep 60` y luego `python3 scripts/telegram_poll.py`.
2. En cuanto llegue un mensaje interpretable, ejecuta los pasos 2 a 5 de la Fase 1 (redactar,
   validar con `--dry-run`, publicar, reportar, limpiar `pending.json`) y sal del bucle.
3. Si a los 12 min no hay respuesta, termina normal. El mensaje queda en la cola de Telegram y la
   Fase 1 de la proxima corrida lo recoge.

No extiendas la ventana mas alla de 12 min ni hagas polling mas seguido que cada 60 s.

## Cierre

**No uses `git commit` ni `git push` en ningun momento.** Escribe los archivos de `state/`
exclusivamente con la API de GitHub (`PUT /repos/{owner}/{repo}/contents/{path}`) apuntando a la
rama `main`. No crees ramas, no abras pull requests, no monitorees CI. Deja el arbol de trabajo
local sin commitear: es descartable.

Reporta el resultado con mensaje `curador: <fecha> <n> publicados / <m> nuevos`. Si un feed devuelve
0 entradas dos corridas seguidas, agrega `AVISO: feed X caido` al mensaje de Telegram.
