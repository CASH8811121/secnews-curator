# Política de seguridad

## Reportar una vulnerabilidad

**No abras un issue público.** Usa el reporte privado de GitHub: pestaña *Security* del repo →
*Report a vulnerability*.

Incluye, si puedes:

- Qué archivo o rutina está afectado
- Cómo reproducirlo
- Qué podría lograr un atacante

No incluyas credenciales reales, ni tuyas ni de otras personas. Este proyecto se mantiene en tiempo
libre, así que no hay un plazo de respuesta garantizado.

## Versiones con soporte

Solo la rama `main`.

## Qué nos interesa especialmente

- Exposición de tokens en logs, errores o archivos de `state/`
- Formas de publicar en LinkedIn sin la aprobación del usuario
- *Prompt injection* desde el contenido de los feeds
- Formas de aprobar noticias desde un chat no autorizado

## Si expusiste una credencial

Revócala primero; borrar el commit no basta.

- **Telegram:** en @BotFather, usa `/revoke`.
- **LinkedIn:** revoca el token o cambia el secreto en la configuración de tu app.
