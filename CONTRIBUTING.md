# Cómo contribuir

Gracias por tu interés. Son bienvenidas las fuentes nuevas, las correcciones, las mejoras de
documentación y otros canales de salida.

## Proceso

1. Para cambios grandes, abre primero un *issue* y cuéntanos la idea.
2. Haz un fork y crea una rama con un solo tema.
3. Prueba tu cambio y abre un *pull request* que explique qué cambia y por qué.

Al contribuir, aceptas que tu aporte se publique bajo la licencia [MIT](LICENSE).

## Antes de enviar

- [ ] No hay tokens, `.env`, IDs de chat ni URN personales.
- [ ] No incluyes cambios en `state/`: es la memoria de cada instalación.
- [ ] Los scripts siguen funcionando:

```bash
pip install -r requirements.txt
python3 -m compileall -q scripts
python3 scripts/fetch_feeds.py 24
echo '{"commentary":"Prueba","link":"https://example.com","title":"Título"}' \
  | python3 scripts/linkedin_post.py --dry-run
git checkout -- state/
```

## Criterios

- **Python para lo determinista, prompts para el criterio.** Es la división central del proyecto.
- **La aprobación humana no se quita.** No se aceptan cambios que publiquen sin ella.
- **Pocas dependencias.** Si agregas una, explica por qué hace falta.
- **Los errores nunca muestran tokens.** Para Telegram, usa `scripts/telegram_api.py`.

Los cambios en `scripts/`, `routines/` y `CLAUDE.md` se revisan con más detalle, porque se ejecutan
con acceso a las credenciales del usuario.

## Agregar una fuente

Añade una línea en `config/feeds.yaml` e indica en el *pull request* por qué aporta. Debe tener un
feed RSS o Atom público que responda sin iniciar sesión.

## Vulnerabilidades

No las reportes en un *issue*. Sigue [SECURITY.md](SECURITY.md).
