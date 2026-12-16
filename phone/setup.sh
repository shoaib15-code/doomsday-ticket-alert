#!/data/data/com.termux/files/usr/bin/bash
# One-time setup on your Android phone, inside Termux:
#   curl -fsSLO https://raw.githubusercontent.com/shoaib15-code/doomsday-ticket-alert/main/phone/setup.sh && bash setup.sh

RAW="https://raw.githubusercontent.com/shoaib15-code/doomsday-ticket-alert/main/phone"
ENV_FILE="$HOME/.doomsday.env"

echo "== 1/4 Installing Chromium (a few minutes the first time)"
pkg upgrade -y -o Dpkg::Options::="--force-confnew" || exit 1
pkg install -y x11-repo || exit 1
pkg install -y chromium curl || exit 1
command -v chromium-browser >/dev/null || command -v chromium >/dev/null \
  || { echo "Chromium didn't install. Send a screenshot of this screen."; exit 1; }

echo "== 2/4 Downloading the watcher"
curl -fsSL "$RAW/watch.sh" -o "$HOME/watch.sh" || exit 1

echo "== 3/4 Connecting your Telegram bot"
echo "In Telegram open @BotFather -> /mybots -> your bot -> API Token, and copy it."
while :; do
  read -r -p "Paste the bot token here: " TOKEN
  curl -fsS "https://api.telegram.org/bot$TOKEN/getMe" 2>/dev/null | grep -q '"ok":true' && break
  echo "Telegram didn't accept that token. Try again."
done
while :; do
  CHAT_ID=$(curl -fsS "https://api.telegram.org/bot$TOKEN/getUpdates" \
            | grep -o '"chat":{"id":-\?[0-9]*' | head -1 | grep -o -- '-\?[0-9]*$')
  [ -n "$CHAT_ID" ] && break
  read -r -p "Open your bot in Telegram, send it 'hi', then press Enter here. "
done
printf 'TELEGRAM_BOT_TOKEN=%s\nTELEGRAM_CHAT_ID=%s\n' "$TOKEN" "$CHAT_ID" > "$ENV_FILE"
chmod 600 "$ENV_FILE"
echo "Saved."

echo "== 4/4 Test check (about 15 seconds)"
bash "$HOME/watch.sh" once
echo
echo "If Telegram got a ✅ message, start watching with:   bash ~/watch.sh"
