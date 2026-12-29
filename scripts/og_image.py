#!/usr/bin/env python3
"""Extrae la imagen de portada de un articulo. Prueba varias fuentes en orden y
devuelve siempre una URL absoluta. Imprime el host en stderr para saber que
dominio hay que permitir si el sandbox lo bloquea.
Uso: python3 scripts/og_image.py URL  ->  URL de imagen (o vacio)"""
import html as htmllib
import re, sys, requests
from urllib.parse import urljoin, urlparse

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"}
if len(sys.argv) != 2:
    sys.exit("Uso: python3 scripts/og_image.py URL")
url = sys.argv[1]

try:
    r = requests.get(url, headers=UA, timeout=20, allow_redirects=True)
    r.raise_for_status()
    html, base = r.text[:300000], r.url
except Exception as e:
    print("WARN descarga: " + str(e), file=sys.stderr)
    sys.exit(0)


def meta(prop):
    for pat in (r'<meta[^>]+(?:property|name)=["\']' + prop + r'["\'][^>]+content=["\']([^"\']+)',
                r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+(?:property|name)=["\']' + prop + r'["\']'):
        m = re.search(pat, html, re.I)
        if m:
            return m.group(1)
    return None


cand = (meta("og:image:secure_url") or meta("og:image") or meta("twitter:image")
        or meta("twitter:image:src"))

if not cand:                                    # <link rel="image_src">
    m = re.search(r'<link[^>]+rel=["\']image_src["\'][^>]+href=["\']([^"\']+)', html, re.I)
    cand = m.group(1) if m else None

if not cand:                                    # primera imagen grande del cuerpo
    for m in re.finditer(r'<img[^>]+src=["\']([^"\']+\.(?:jpg|jpeg|png|webp)[^"\']*)', html, re.I):
        if not re.search(r'(logo|icon|avatar|sprite|pixel|1x1)', m.group(1), re.I):
            cand = m.group(1)
            break

if not cand:
    print("WARN sin imagen de portada en " + base, file=sys.stderr)
    sys.exit(0)

cand = urljoin(base, htmllib.unescape(cand).strip())
print("host de la imagen: " + urlparse(cand).netloc, file=sys.stderr)
print(cand)
