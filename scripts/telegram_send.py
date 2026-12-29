#!/usr/bin/env python3
"""Envia un mensaje al chat de Telegram. Uso: echo "texto" | python3 scripts/telegram_send.py"""
import sys
from telegram_api import call, env, fail

text = sys.stdin.buffer.read().decode("utf-8-sig")[:4000]
payload = {"chat_id": env("TELEGRAM_CHAT_ID"), "text": text, "parse_mode": "HTML",
           "disable_web_page_preview": True}
status, data = call("sendMessage", payload)
if status == 400 and "parse entities" in data.get("description", ""):
    del payload["parse_mode"]                   # un titulo con < o & no es HTML valido
    status, data = call("sendMessage", payload)
if not data.get("ok"):
    fail("sendMessage", status, data)
print("ok")
