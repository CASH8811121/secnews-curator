"""Cliente minimo de la Bot API de Telegram.

El token va dentro de la URL, asi que los errores de requests lo mostrarian en los logs.
Aqui todo error se informa sin la URL."""
import os, sys, requests


def env(name):
    value = os.environ.get(name, "")
    if not value:
        sys.exit("ERROR: falta la variable " + name)
    return value


def call(method, payload):
    """Devuelve (status HTTP, respuesta JSON). Termina el proceso si no hay conexion."""
    url = "https://api.telegram.org/bot" + env("TELEGRAM_BOT_TOKEN") + "/" + method
    try:
        r = requests.post(url, json=payload, timeout=30)
        return r.status_code, r.json()
    except (requests.RequestException, ValueError) as e:
        error = type(e).__name__                # nunca str(e): incluye la URL con el token
    sys.exit("ERROR Telegram " + method + ": " + error)


def fail(method, status, data):
    sys.exit("ERROR Telegram " + method + " " + str(status) + ": " + str(data.get("description", "")))
