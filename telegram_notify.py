"""Send a message to your phone through your Telegram bot.

Needs two settings:
  TELEGRAM_BOT_TOKEN  - the token @BotFather gave you
  TELEGRAM_CHAT_ID    - your own chat id (run get_chat_id.py to find it)

On your laptop they are read from the .env file next to this script.
On GitHub Actions they come from the repo's Secrets.

Run it directly to send a test message:
    python telegram_notify.py
    python telegram_notify.py "Any text you want"
"""
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API_URL = "https://api.telegram.org/bot{token}/{method}"
ENV_FILE = Path(__file__).with_name(".env")


def load_env_file(path=ENV_FILE):
    """Read KEY=VALUE lines from .env. Real environment variables win."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


def get_setting(name):
    load_env_file()
    value = os.environ.get(name, "").strip()
    if not value:
        sys.exit(f"Missing {name}. Put it in .env (copy .env.example) "
                 "or add it to the GitHub repo's Secrets.")
    return value


def call_api(method, params=None):
    """Call a Telegram Bot API method and return its result."""
    token = get_setting("TELEGRAM_BOT_TOKEN")
    url = API_URL.format(token=token, method=method)
    data = urllib.parse.urlencode(params).encode() if params else None
    try:
        with urllib.request.urlopen(url, data=data, timeout=20) as resp:
            body = json.load(resp)
    except urllib.error.HTTPError as err:
        try:
            body = json.load(err)  # Telegram explains errors in JSON
        except ValueError:
            raise RuntimeError(f"Telegram returned HTTP {err.code}") from None
    except urllib.error.URLError as err:
        raise RuntimeError(f"Could not reach Telegram: {err.reason}") from None

    if not body.get("ok"):
        description = body.get("description", "unknown error")
        hint = ""
        if body.get("error_code") in (401, 404):
            hint = " -> check TELEGRAM_BOT_TOKEN"
        elif "chat not found" in description.lower():
            hint = " -> press Start in your bot's chat, then check TELEGRAM_CHAT_ID"
        raise RuntimeError(f"Telegram error: {description}{hint}")
    return body["result"]


def send_message(text):
    """Send text to your chat. Supports simple HTML: <b>, <i>, <a href="...">."""
    get_setting("TELEGRAM_BOT_TOKEN")  # report a missing token before a missing chat id
    return call_api("sendMessage", {
        "chat_id": get_setting("TELEGRAM_CHAT_ID"),
        "text": text,
        "parse_mode": "HTML",
    })


if __name__ == "__main__":
    message = " ".join(sys.argv[1:]) or (
        "✅ <b>Doomsday Ticket Alert is connected.</b>\n"
        "You'll get a message here when tickets open."
    )
    try:
        send_message(message)
    except RuntimeError as err:
        sys.exit(str(err))
    print("Sent. Check your phone.")
