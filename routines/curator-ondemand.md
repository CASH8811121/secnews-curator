# Rutina bajo demanda (trigger: API)

Se dispara cuando escribes `noticias` al bot. Todo el ciclo ocurre en esta sesion: curar, notificar,
esperar tu seleccion y publicar. Trabajas en el repo `secnews-curator`. Sigue `CLAUDE.md`.

## Fase 0 - preflight

Verifica que existan `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`, `LINKEDIN_ACCESS_TOKEN` y
`LINKEDIN_AUTHOR_URN` (comprueba que esten definidas, **nunca** imprimas sus valores). Si falta
alguna, termina indicando cual falta. Comprueba egress:
`curl -s -o /dev/null -w "%{http_code}" https://api.telegram.org`.

## Fase 1 - curar

0. **Drena la cola de Telegram antes de nada.** Ejecuta `python3 scripts/telegram_poll.py` y
   **descarta** todo lo que devuelva sin actuar sobre ello: son mensajes de sesiones anteriores y
   no corresponden al top que estas por armar. Si no haces esto, una respuesta vieja se aplicaria
   a la numeracion nueva y publicarias algo que el usuario no eligio.
1. `python3 scripts/fetch_feeds.py 24`. Si devuelve `[]`, avisa por Telegram que no hay nada nuevo
   y termina.
2. Puntua cada item de 0 a 100:
   - **Relevancia** (60): impacto real para un equipo de seguridad; explotacion activa o KEV pesa
     mas que un CVE teorico. Aplica el criterio editorial de `CLAUDE.md`.
   - **Frescura** (25): `age_h` bajo manda. Penaliza fuerte por encima de 24 h.
   - **Fuente** (15): usa `weight`.
3. Colapsa duplicados: si dos fuentes cubren el mismo hecho, deja la de mayor `weight`.
4. Top 10, cada uno clasificado en: `explotacion-activa`, `brecha`, `vulnerabilidad`, `amenaza-apt`,
   `herramienta`, `regulacion`.
5. Manten el top **en memoria de esta sesion**. No escribas `pending.json`: la numeracion solo vive
   mientras dure esta conversacion, asi que no puede desincronizarse.
6. Notifica por Telegram: `1. [explotacion-activa] Titulo en espanol - Fuente (3h)` y cierra con
   `Responde: publicar 1,4,7  ·  ninguno para descartar`.

## Fase 2 - esperar seleccion

Haz el sondeo **en primer plano y de a un ciclo por vez**: `sleep 30` seguido de
`python3 scripts/telegram_poll.py`, y evalua el resultado antes del siguiente ciclo. Hasta 40
ciclos (20 min). **No delegues esto a una tarea en segundo plano ni a un monitor**: introduce
minutos de retraso entre que llega el mensaje y lo procesas.

- Si llega `publicar N,M` -> valida que cada numero exista en **tu** top de esta sesion; los que no,
  reportalos y siguelos ignorando. Si el top de esta sesion tiene menos de N items, **nunca**
  interpretes el numero contra otra lista: es un error del usuario, no un item a publicar.
  Pasa a la Fase 3 con los validos.
- Si llega `ninguno` o `paso` -> confirma por Telegram y ve al Cierre.
- Si el mensaje no se entiende -> pide aclaracion y sigue esperando.
- Si pasan los 20 min sin respuesta -> avisa que la sesion expiro y que escriba `noticias` de nuevo.
  Ve al Cierre.

## Fase 3 - publicar

Para cada seleccionado:

1. `python3 scripts/og_image.py <link>` para la miniatura. Si sale vacio, sigue sin ella.
2. **Elige formato antes de escribir.** Lee `state/last_formats.json` (lista de los ultimos 5
   formatos usados) y descarta esos. De los que queden, elige el que mejor le calce a la noticia:

   | Formato | Cuando usarlo | Forma |
   |---|---|---|
   | `alerta` | explotacion activa, KEV, 0-day | Que pasa - a quien afecta - que hacer hoy. Directo y corto. |
   | `patron` | la noticia es el tercer caso parecido del mes | Conecta con la tendencia; la noticia es el ejemplo, no el tema. |
   | `contraintuitivo` | el titular apunta a lo obvio y lo relevante es otra cosa | Nombra lo que todos van a leer, luego lo que de verdad importa. |
   | `criterio` | toca IAM, gestion de vulnerabilidades o SaaS security | Como se evalua o prioriza esto en general, en terminos tecnicos. Sin narrar experiencias. |
   | `dilema` | no hay respuesta clara o hay tension de criterios | Plantea la tension honestamente, sin veredicto. Invita a discutir. |
   | `desglose` | noticia densa con varias piezas | 3 puntos numerados, uno por linea. Sin parrafos largos. |

3. Redacta en **espanol**, primera persona, tono profesional sin humo. Reglas transversales:
   - **Las 2 primeras lineas son lo unico que se ve antes del "ver mas".** Que carguen el dato
     concreto o la tension. Nunca abras con contexto generico ni con "Hoy quiero hablar de".
   - **Aporta una lectura propia**, no solo el resumen: por que importa tecnicamente y como se
     prioriza. Esa lectura es lo que distingue el perfil de una cuenta que reenvia noticias.
   - **Regla de veracidad, no negociable.** No inventes nada sobre lo que el usuario hace, hizo o
     esta haciendo. Prohibido: "en mi equipo ya revisamos", "esta semana estuve analizando",
     "cuando implemente esto en un cliente", "lo vi en produccion", "nos paso algo parecido",
     y cualquier anecdota, incidente, cliente, herramienta en uso, metrica o hallazgo propio.
     Tampoco atribuyas responsabilidades ("en mi rol de...") ni des a entender que audito o
     respondio a ese caso concreto.
     Si permitido: opinion tecnica y criterio ("me parece que lo critico aqui es X",
     "yo priorizaria Y antes que Z"), analisis general de la noticia y recomendaciones abiertas
     dirigidas al lector ("vale la pena revisar...", "conviene priorizar...").
     Ante la duda entre sonar cercano e inventar un hecho, elige no inventarlo.
   - **No cierres siempre con pregunta.** Alterna: pregunta, afirmacion con postura, o dato final
     que deje pensando. Si el formato anterior cerro con pregunta, este no.
   - **Varia la apertura**: no arranques dos posts seguidos con el nombre de un producto ni con la
     misma estructura sintactica.
   - Longitud variable segun formato: `alerta` y `desglose` entre 400 y 700 caracteres;
     `criterio`, `patron` y `dilema` entre 700 y 1300. Nunca uniformes.
   - 3-5 hashtags, rotando: solo 1 o 2 fijos (#Ciberseguridad) y el resto especificos del tema.
   - Maximo 2 emojis. **No** menciones ni acredites la cuenta o autor que lo compartio.

4. Agrega el formato usado al principio de `state/last_formats.json` y deja solo los ultimos 5.
5. Arma `{commentary, link, title, description, image_url}` y valida con
   `python3 scripts/linkedin_post.py --dry-run`. Si valida, ejecuta sin `--dry-run`.
6. Reporta por Telegram `Publicado: <titulo> [formato]` o el error exacto. Si es 401, di explicitamente que
   el access token de LinkedIn vencio y hay que regenerarlo.

## Cierre

**No uses `git commit` ni `git push` en ningun momento.** Escribe `state/seen.json`, `state/tg_offset.json` y `state/last_formats.json` en la rama `main` con la API de GitHub
(`PUT /repos/{owner}/{repo}/contents/{path}`). Los dos son necesarios: `seen.json` evita repetir
noticias y `tg_offset.json` evita que mensajes viejos de Telegram se procesen en la sesion
siguiente. No crees ramas, no abras pull requests, no
monitorees CI.

Si un feed devuelve 0 entradas, agrega `AVISO: feed X caido` al mensaje de Telegram.
