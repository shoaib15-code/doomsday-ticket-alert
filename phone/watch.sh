#!/data/data/com.termux/files/usr/bin/bash
# Watches the Star Cineplex Avengers: Doomsday page from your Android phone
# (Termux) and alerts you through your Telegram bot when bookings open.
#
#   bash ~/watch.sh          keep watching, every 5 minutes
#   bash ~/watch.sh once     check once and send the result to Telegram (a test)
#   bash ~/watch.sh status   check once and only print the result
#
# Needs ~/.doomsday.env (made by setup.sh) with TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID.

URL="${URL:-https://starcineplex.com/movies/avengers-doomsday}"
TITLE="${TITLE:-Avengers: Doomsday}"
CLOSED="Bookings open closer to release"
EVERY=300                                   # seconds between checks
ENV_FILE="${ENV_FILE:-$HOME/.doomsday.env}"
DONE_FILE="${DONE_FILE:-$HOME/.doomsday.alerted}"

[ -f "$ENV_FILE" ] || { echo "Missing $ENV_FILE. Run setup.sh first."; exit 1; }
. "$ENV_FILE"
CHROME="${CHROME:-$(command -v chromium-browser || command -v chromium)}"
[ -n "$CHROME" ] || { echo "Chromium isn't installed. Run setup.sh first."; exit 1; }

send() {  # send a Telegram message, print the HTTP status
  curl -sS -o /dev/null -w "%{http_code}" \
    "https://api.telegram.org/bot$TELEGRAM_BOT_TOKEN/sendMessage" \
    --data-urlencode "chat_id=$TELEGRAM_CHAT_ID" \
    --data-urlencode "parse_mode=HTML" \
    --data-urlencode "text=${TEST_PREFIX}$1"
}

check() {  # prints: closed, open or error
  page=$(timeout 120 "$CHROME" --headless --no-sandbox --disable-gpu \
           --virtual-time-budget=15000 --dump-dom "$URL" 2>/dev/null)
  if ! printf '%s' "$page" | grep -qF "$TITLE"; then
    echo error    # page didn't load (no internet, or blocked)
  elif printf '%s' "$page" | grep -qF "$CLOSED" && ! printf '%s' "$page" | grep -qF "৳"; then
    echo closed
  else
    echo open     # the notice is gone, or ticket prices are showing
  fi
}

OPEN_MSG="🎟️ <b>$TITLE tickets look OPEN at Star Cineplex!</b>

👉 <a href=\"$URL\">Open the booking page</a>"

case "$1" in
  status)
    check; exit ;;
  once)
    r=$(check)
    case "$r" in
      closed) msg="✅ Phone check works. $TITLE bookings are still closed." ;;
      open)   msg="$OPEN_MSG" ;;
      *)      msg="⚠️ The phone couldn't load the Star Cineplex page." ;;
    esac
    echo "Result: $r"
    echo "Telegram: $(send "$msg") (200 = sent)"
    exit ;;
esac

if [ -f "$DONE_FILE" ]; then
  echo "Already alerted. Delete $DONE_FILE to watch again."; exit
fi

termux-wake-lock 2>/dev/null    # keep the phone's CPU awake for the checks
send "👀 Watching Star Cineplex for $TITLE tickets from your phone, every 5 minutes." >/dev/null
echo "Watching. Leave Termux running. Press Ctrl+C to stop."

fails=0
next_beat=$(( $(date +%s) + 86400 ))
while :; do
  r=$(check)
  now=$(date '+%d %b %I:%M %p')
  echo "$now  $r"
  case "$r" in
    open)
      for i in 1 2 3; do send "$OPEN_MSG" >/dev/null; sleep 60; done   # 3 alerts, 1 min apart
      touch "$DONE_FILE"
      termux-wake-unlock 2>/dev/null
      echo "Alert sent. Stopped."; exit ;;
    closed)
      fails=0 ;;
    *)
      fails=$((fails + 1))
      [ "$fails" -eq 6 ] && send "⚠️ Couldn't load the Star Cineplex page for 30 minutes. Still trying." >/dev/null ;;
  esac
  if [ "$(date +%s)" -ge "$next_beat" ]; then
    send "Still watching. $TITLE bookings were closed at $now." >/dev/null
    next_beat=$(( next_beat + 86400 ))
  fi
  sleep "$EVERY"
done
