#!/usr/bin/env python3
"""Lee los feeds, filtra por ventana temporal, deduplica contra state/seen.json.
Uso: python3 scripts/fetch_feeds.py [HORAS]   ->  JSON a stdout"""
import calendar, hashlib, json, pathlib, re, sys, time
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
import feedparser, requests, yaml

sys.stdout.reconfigure(encoding="utf-8")

# cisa.gov devuelve 403 al user-agent de feedparser, asi que la descarga va por requests
HEADERS = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/126.0 Safari/537.36"),
    "Accept": "application/rss+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}

ROOT = pathlib.Path(__file__).resolve().parent.parent
SEEN = ROOT / "state" / "seen.json"
HOURS = int(sys.argv[1]) if len(sys.argv) > 1 else 12
MAX_PER_FEED = 25
MAX_SEEN = 4000


def clean_link(url):
    """Quita el fragmento y los parametros de rastreo; conserva los demas (?id=, ?p=)."""
    u = urlsplit(url)
    query = [(k, v) for k, v in parse_qsl(u.query, keep_blank_values=True)
             if not k.lower().startswith("utm_") and k.lower() not in ("fbclid", "gclid")]
    return urlunsplit((u.scheme, u.netloc, u.path, urlencode(query), ""))


feeds = yaml.safe_load((ROOT / "config" / "feeds.yaml").read_text(encoding="utf-8"))["feeds"]
# lista en orden de llegada: al recortar se descartan los enlaces mas antiguos
history = json.loads(SEEN.read_text(encoding="utf-8")) if SEEN.exists() else []
seen = set(history)
cutoff, now, items = time.time() - HOURS * 3600, time.time(), []

for f in feeds:
    try:
        r = requests.get(f["url"], headers=HEADERS, timeout=30)
        r.raise_for_status()
        d = feedparser.parse(r.content)
    except Exception as e:
        print(f"WARN {f['name']}: {e}", file=sys.stderr)
        continue
    if not d.entries:
        print(f"WARN {f['name']}: 0 entradas", file=sys.stderr)
    for e in d.entries[:MAX_PER_FEED]:
        link = clean_link(e.get("link") or "")
        if not link:
            continue
        uid = hashlib.sha1(link.encode()).hexdigest()[:10]
        if uid in seen:
            continue
        # feedparser entrega las fechas en UTC
        ts = e.get("published_parsed") or e.get("updated_parsed")
        epoch = calendar.timegm(ts) if ts else now
        if epoch < cutoff:
            continue
        seen.add(uid)
        history.append(uid)
        summary = re.sub(r"<[^>]+>", " ", e.get("summary", ""))[:600]
        items.append({
            "id": uid, "source": f["name"], "cat": f["cat"], "weight": f["weight"],
            "lang": f["lang"], "title": e.get("title", "").strip(),
            "link": link, "summary": " ".join(summary.split()),
            "age_h": round((now - epoch) / 3600, 1),
        })

SEEN.parent.mkdir(exist_ok=True)
SEEN.write_text(json.dumps(history[-MAX_SEEN:]))
print(json.dumps(items, ensure_ascii=False, indent=1))
