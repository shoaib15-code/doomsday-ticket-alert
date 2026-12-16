"""Find your TELEGRAM_CHAT_ID.

1. Open your bot in Telegram and press Start (or send it any message).
2. Run:  python get_chat_id.py
3. Copy the number into .env as TELEGRAM_CHAT_ID.
"""
import sys

from telegram_notify import call_api

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

try:
    updates = call_api("getUpdates")
except RuntimeError as err:
    sys.exit(str(err))

chats = {}
for update in updates:
    message = update.get("message") or update.get("edited_message") or {}
    chat = message.get("chat")
    if chat:
        chats[chat["id"]] = chat.get("first_name") or chat.get("username") or ""

if not chats:
    sys.exit("No messages found. Open your bot in Telegram, press Start "
             "(or send it 'hi'), then run this again.")

for chat_id, name in chats.items():
    print(f"{name}:  TELEGRAM_CHAT_ID={chat_id}")
