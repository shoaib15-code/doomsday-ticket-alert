"""Check Star Cineplex for Avengers: Doomsday tickets and alert you on Telegram.

    python checker.py            check, and send the alert if tickets look open
    python checker.py --dry-run  check and print the result, never send anything

How it decides: while bookings are closed, the movie page says
"Bookings open closer to release" and is labelled "Coming Soon". When
bookings open, that notice goes away and showtimes with prices (৳) appear.
Any of those changes triggers the alert.

After it alerts once, it writes state.json and stays quiet.
Delete state.json to arm it again.
"""
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from playwright.sync_api import TimeoutError as PlaywrightTimeout
from playwright.sync_api import sync_playwright

from telegram_notify import send_message

MOVIE_TITLE = "Avengers: Doomsday"
MOVIE_URL = "https://starcineplex.com/movies/avengers-doomsday"
CLOSED_NOTICE = "bookings open closer to release"
STATE_FILE = Path(__file__).with_name("state.json")
DHAKA = timezone(timedelta(hours=6))

sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def read_movie_page():
    """Open the movie page in a hidden browser and return its visible text."""
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        # Skip images, fonts and video: faster, and we only need the text.
        page.route("**/*", lambda route: route.abort()
                   if route.request.resource_type in ("image", "media", "font")
                   else route.continue_())

        response = None
        try:
            response = page.goto(MOVIE_URL, wait_until="networkidle", timeout=60_000)
            # The page has loaded properly once the title is there.
            page.get_by_text(MOVIE_TITLE).first.wait_for(timeout=30_000)
        except Exception as err:
            raise RuntimeError(describe_failure(page, response, err)) from None
        # Give the showtimes section time to show either the notice or prices.
        try:
            page.get_by_text(re.compile(f"{CLOSED_NOTICE}|৳", re.I)).first.wait_for(timeout=15_000)
        except PlaywrightTimeout:
            pass  # neither appeared: the checks below will notice the change

        text = page.inner_text("main")
        browser.close()
    return text


def describe_failure(page, response, err):
    """Say what the browser actually saw, so a failed run explains itself."""
    def safe(get):
        try:
            return get()
        except Exception:
            return "?"
    status = response.status if response else "no response"
    text = safe(lambda: " ".join(page.inner_text("body").split())[:300])
    return (f"Page didn't load properly ({err.__class__.__name__}): HTTP {status}, "
            f"title {safe(page.title)!r}, url {page.url}, text: {text!r}")


def signs_of_open_bookings(text):
    """Return the reasons tickets look open. An empty list means still closed."""
    reasons = []
    lower = text.lower()
    if CLOSED_NOTICE not in lower:
        reasons.append("The 'Bookings open closer to release' notice is gone")
    if "৳" in text:
        reasons.append("Showtimes with ticket prices are listed")
    if "coming soon" not in lower[:200]:
        reasons.append("It's no longer labelled 'Coming Soon'")
    return reasons


def load_state():
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    return {"alerted": False}


def main():
    dry_run = "--dry-run" in sys.argv
    now = datetime.now(DHAKA).strftime("%d %b %Y, %I:%M %p (Dhaka)")

    state = load_state()
    if state.get("alerted") and not dry_run:
        print(f"Already alerted on {state.get('alerted_at')}. Delete state.json to check again.")
        return

    try:
        text = read_movie_page()
    except Exception as err:  # one slow load shouldn't count as a failure
        print(f"First try failed: {err}\nTrying again...")
        try:
            text = read_movie_page()
        except Exception as err:
            if os.environ.get("GITHUB_ACTIONS") == "true":
                print(f"::error title=Check failed::{err}")  # shows on the run page
            sys.exit(f"Check failed: {err}")

    reasons = signs_of_open_bookings(text)
    if not reasons:
        print(f"{now}: still closed.")
        return

    message = (
        f"🎟️ <b>{MOVIE_TITLE} tickets look OPEN at Star Cineplex!</b>\n\n"
        + "\n".join(f"• {r}" for r in reasons)
        + f"\n\n👉 <a href=\"{MOVIE_URL}\">Open the booking page</a>"
    )
    print(f"{now}: OPEN!\n" + "\n".join(f"  - {r}" for r in reasons))

    if dry_run:
        print("(dry run: no message sent)")
        return

    send_message(message)
    STATE_FILE.write_text(json.dumps(
        {"alerted": True, "alerted_at": now, "reasons": reasons}, indent=2) + "\n",
        encoding="utf-8")
    print("Telegram alert sent.")


if __name__ == "__main__":
    main()
