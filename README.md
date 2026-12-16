# Doomsday Ticket Alert

Sends a Telegram message to your phone when Star Cineplex opens tickets for *Avengers: Doomsday*.

- **Part 1: Telegram bot** ✅
- **Part 2: Ticket checker** ✅ (`checker.py`)
- **Part 3: GitHub** ⛔ blocked: Star Cineplex's Cloudflare blocks GitHub's servers
  (HTTP 403, *"Sorry, you have been blocked"*). The checker works from a normal Bangladeshi connection.

- **Part 4: Runs on your Android phone** (`phone/`): Termux + Chromium, your Telegram bot

## On your Android phone

1. Install **Termux** from F-Droid (f-droid.org/packages/com.termux) or its GitHub releases.
2. Open Termux and paste:
   ```
   curl -fsSLO https://raw.githubusercontent.com/shoaib15-code/doomsday-ticket-alert/main/phone/setup.sh && bash setup.sh
   ```
   It installs Chromium, asks for your bot token (BotFather → /mybots → your bot → API Token),
   and sends a ✅ test message.
3. Start watching: `bash ~/watch.sh`. Leave Termux running.
4. So Android doesn't stop it: **Settings → Apps → Termux → Battery → Unrestricted**.

You get a "Watching…" message at start, a "Still watching" message once a day,
a warning if the page can't load for 30 minutes, and 3 alerts when tickets open.

## On GitHub

- The 5-minute schedule is **off** because of the block. The workflow only runs from **Actions → Check Doomsday tickets → Run workflow**.
  Tick *"Also send a test message"* there to check that GitHub can reach your phone.
- It needs two repository secrets (**Settings → Secrets and variables → Actions**):
  `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`, the same values as in your `.env`.
- After the alert, the run saves `state.json` to the repo so you're only alerted once.
  To stop the checks, go to **Actions → Check Doomsday tickets → ⋯ → Disable workflow**.

## Set up the bot

1. **Create the bot**
   - In Telegram, search for **@BotFather** (blue tick) and press Start.
   - Send `/newbot`.
   - Name: `Doomsday Ticket Alert`
   - Username: anything ending in `bot`, for example `doomsday_alert_2026_bot`
   - BotFather replies with a **token** like `1234567890:AAH...`. Copy it.

2. **Add the token**
   - Copy `.env.example` to a new file named `.env`.
   - Paste the token after `TELEGRAM_BOT_TOKEN=`.

3. **Say hi to your bot**
   - Open the `t.me/...` link BotFather gave you and press **Start**.
   - A bot can't message you until you message it first.

4. **Get your chat ID**
   ```
   python get_chat_id.py
   ```
   Copy the number into `.env` after `TELEGRAM_CHAT_ID=`.

5. **Test it**
   ```
   python telegram_notify.py
   ```
   Your phone should get: *"Doomsday Ticket Alert is connected."*

6. **Make sure it rings.** In Telegram, open the bot's chat and check it isn't muted.

## The ticket checker

It opens the [Doomsday page](https://starcineplex.com/movies/avengers-doomsday) in a hidden browser.
While bookings are closed, the page says **"Bookings open closer to release"** and **Coming Soon**.
When the notice disappears, showtimes with **৳ prices** appear, or the label changes, it sends you a Telegram alert.

```
python -m pip install -r requirements.txt
python -m playwright install chromium
python checker.py --dry-run     # check only, never sends
python checker.py               # check and alert if open
```

After one alert it writes `state.json` and stays quiet. Delete `state.json` to arm it again.

## Files

| File | What it does |
|---|---|
| `checker.py` | Checks the Doomsday page and sends the alert. |
| `requirements.txt` | Packages the checker needs (Playwright). |
| `telegram_notify.py` | Sends messages. Run it alone to send a test. |
| `get_chat_id.py` | Finds your chat ID. Used once. |
| `.env.example` | Template for your token and chat ID. |
| `.env` | Your real values. Stays on your laptop. |
| `.gitignore` | Keeps `.env` out of GitHub. |

## Keep the token secret

The token is the bot's password. Anyone who has it can send messages as your bot.

- Never put it in code or upload `.env`. The repo will be public.
- On GitHub, it goes in **Settings → Secrets and variables → Actions** as two secrets: `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`.
- If it ever leaks, send `/revoke` to @BotFather to get a new one.
