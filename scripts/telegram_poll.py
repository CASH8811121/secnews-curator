#!/usr/bin/env python3
"""Lee mensajes nuevos del bot via getUpdates y avanza el offset.
Uso: python3 scripts/telegram_poll.py   ->  JSON [{date, text}] a stdout"""
import json, pathlib, sys
from telegram_api import call, env, fail

sys.stdout.reconfigure(encoding="utf-8")

ROOT = pathlib.Path(__file__).resolve().parent.parent
OFF = ROOT / "state" / "tg_offset.json"
chat = env("TELEGRAM_CHAT_ID")

offset = json.loads(OFF.read_text())["offset"] if OFF.exists() else 0
status, data = call("getUpdates", {"offset": offset, "timeout": 0, "allowed_updates": ["message"]})
if not data.get("ok"):
    fail("getUpdates", status, data)
updates = data.get("result", [])

msgs = []
for u in updates:
    offset = max(offset, u["update_id"] + 1)
    m = u.get("message") or {}
    if str(m.get("chat", {}).get("id")) != chat:   # ignora cualquier otro chat
        continue
    if m.get("text"):
        msgs.append({"date": m["date"], "text": m["text"].strip()})

OFF.parent.mkdir(exist_ok=True)
OFF.write_text(json.dumps({"offset": offset}))
print(json.dumps(msgs, ensure_ascii=False, indent=1))
