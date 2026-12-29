#!/usr/bin/env python3
"""Publica en LinkedIn un post tipo ARTICLE (link con miniatura propia).

Entrada: JSON por stdin
  {"commentary": "...", "link": "https://...", "title": "...",
   "description": "...", "image_url": "https://..."}   # image_url opcional

Env: LINKEDIN_ACCESS_TOKEN, LINKEDIN_AUTHOR_URN
     POST_MODE=article (tarjeta de link, por defecto) | image (imagen grande + link en el texto)
Uso:  cat draft.json | python3 scripts/linkedin_post.py [--dry-run]
"""
import json, os, re, sys, requests

sys.stdout.reconfigure(encoding="utf-8")

API = "https://api.linkedin.com/rest"
VERSION = os.environ.get("LINKEDIN_API_VERSION", "202608")
DRY = "--dry-run" in sys.argv
# article = tarjeta de link con miniatura chica | image = imagen grande + link en el texto
MODE = os.environ.get("POST_MODE", "article")

TOKEN = os.environ.get("LINKEDIN_ACCESS_TOKEN", "")
AUTHOR = os.environ.get("LINKEDIN_AUTHOR_URN", "")
H = {"Authorization": "Bearer " + TOKEN, "X-Restli-Protocol-Version": "2.0.0",
     "LinkedIn-Version": VERSION, "Content-Type": "application/json"}

# La API versionada exige escapar estos caracteres en 'commentary' (Little Text).
RESERVED = r"[\\|{}@\[\]()<>#*_~]"
escape = lambda t: re.sub(RESERVED, lambda m: "\\" + m.group(0), t)


def upload_image(url):
    """Descarga la imagen del articulo y la registra como asset de LinkedIn."""
    img = requests.get(url, timeout=20,
                       headers={"User-Agent": "Mozilla/5.0 (compatible; secnews-curator/1.0)"})
    img.raise_for_status()
    if len(img.content) > 9_000_000:
        return None
    init = requests.post(API + "/images?action=initializeUpload", headers=H,
                         json={"initializeUploadRequest": {"owner": AUTHOR}}, timeout=20)
    init.raise_for_status()
    v = init.json()["value"]
    put = requests.put(v["uploadUrl"], data=img.content,
                       headers={"Authorization": "Bearer " + TOKEN}, timeout=60)
    put.raise_for_status()
    return v["image"]


def build(d, thumb=None):
    if MODE == "image" and thumb:
        # imagen grande como multimedia; el link va al final del texto (sin tarjeta)
        content = {"media": {"id": thumb, "title": d["title"][:400],
                             "altText": d["title"][:350]}}
        commentary = escape(d["commentary"]) + "\n\n" + d["link"]
    else:
        article = {"source": d["link"], "title": d["title"][:400]}
        if d.get("description"):
            article["description"] = d["description"][:300]
        if thumb:
            article["thumbnail"] = thumb
        content = {"article": article}
        commentary = escape(d["commentary"])
    return {
        "author": AUTHOR,
        "commentary": commentary,
        "visibility": "PUBLIC",
        "distribution": {"feedDistribution": "MAIN_FEED", "targetEntities": [],
                         "thirdPartyDistributionChannels": []},
        "content": content,
        "lifecycleState": "PUBLISHED",
        "isReshareDisabledByAuthor": False,
    }


if not DRY and not (TOKEN and AUTHOR):
    sys.exit("ERROR: faltan LINKEDIN_ACCESS_TOKEN o LINKEDIN_AUTHOR_URN.")

d = json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))
thumb = None
if d.get("image_url") and not DRY:
    try:
        thumb = upload_image(d["image_url"])
    except Exception as e:                      # sin miniatura propia: LinkedIn scrapea el OG
        from urllib.parse import urlparse
        host = urlparse(d["image_url"]).netloc
        print("WARN miniatura fallida (host: " + host + "): " + str(e), file=sys.stderr)
        print("Si el sandbox bloqueo el host, agregalo a la allowlist de red.", file=sys.stderr)

body = build(d, thumb)
if DRY:
    print(json.dumps(body, ensure_ascii=False, indent=1))
    sys.exit(0)

r = requests.post(API + "/posts", headers=H, json=body, timeout=30)
if r.status_code == 401:
    sys.exit("ERROR 401: access token vencido o invalido. Regenerar (dura 60 dias).")
if not r.ok:                                    # el cuerpo explica los 403 y 422
    sys.exit("ERROR " + str(r.status_code) + ": " + r.text[:500])
print(r.headers.get("x-restli-id", "publicado"))
