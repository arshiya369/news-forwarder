import json
import os
import time

import requests
from bs4 import BeautifulSoup

CHANNELS = [c.strip() for c in os.environ["TG_CHANNEL"].split(",") if c.strip()]
BALE_TOKEN = os.environ["BALE_TOKEN"]
BALE_CHAT = os.environ["BALE_CHAT_ID"]
STATE = "state.json"
MAX_LEN = 4000
RETRIES = 3


def load_state():
    try:
        with open(STATE, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_state(state):
    tmp = STATE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2, sort_keys=True)
    os.replace(tmp, STATE)


def fetch_posts(channel):
    last_err = None
    for attempt in range(1, RETRIES + 1):
        try:
            r = requests.get(
                f"https://t.me/s/{channel}",
                timeout=30,
                headers={"User-Agent": "Mozilla/5.0 (compatible; news-forwarder/1.0)"},
            )
            r.raise_for_status()
            break
        except Exception as e:
            last_err = e
            print(f"[{channel}] fetch failed (attempt {attempt}/{RETRIES}): {e}")
            if attempt < RETRIES:
                time.sleep(3 * attempt)
    else:
        raise last_err

    soup = BeautifulSoup(r.text, "html.parser")
    posts = []
    for m in soup.select(".tgme_widget_message"):
        post_id = int(m["data-post"].split("/")[-1])
        text_el = m.select_one(".tgme_widget_message_text")
        text = text_el.get_text("\n").strip() if text_el else ""
        posts.append((post_id, text))
    return sorted(posts)


def send_bale(text):
    last_err = None
    for attempt in range(1, RETRIES + 1):
        try:
            r = requests.post(
                f"https://tapi.bale.ai/bot{BALE_TOKEN}/sendMessage",
                json={"chat_id": BALE_CHAT, "text": text[:MAX_LEN]},
                timeout=30,
            )
            r.raise_for_status()
            return
        except Exception as e:
            last_err = e
            print(f"[bale] send failed (attempt {attempt}/{RETRIES}): {e}")
            if attempt < RETRIES:
                time.sleep(2 * attempt)
    raise last_err


def process(channel, state, backfill):
    posts = fetch_posts(channel)
    if not posts:
        print(f"[{channel}] no posts found")
        return

    if backfill > 0:
        sent = 0
        for post_id, text in posts[-backfill:]:
            if not text:
                continue
            try:
                send_bale(f"📢 {channel}\n\n{text}")
                sent += 1
                print(f"[{channel}] backfill sent {post_id}")
            except Exception as e:
                print(f"[{channel}] backfill failed for {post_id}: {e}")
        state[channel] = posts[-1][0]
        save_state(state)
        print(f"[{channel}] backfill done ({sent} sent)")
        return

    last = state.get(channel)
    if last is None:
        state[channel] = posts[-1][0]
        save_state(state)
        print(f"[{channel}] first run, state initialized at {state[channel]}")
        return

    for post_id, text in posts:
        if post_id <= last:
            continue
        if text:
            try:
                send_bale(f"📢 {channel}\n\n{text}")
            except Exception as e:
                # Keep state at the last delivered post; retry next run.
                print(f"[{channel}] failed to send {post_id}: {e}")
                break
            print(f"[{channel}] sent {post_id}")
        last = post_id
        state[channel] = last
        save_state(state)


def main():
    backfill = int(os.environ.get("BACKFILL", "0") or "0")
    state = load_state()
    failures = 0
    for channel in CHANNELS:
        try:
            process(channel, state, backfill)
        except Exception as e:
            failures += 1
            print(f"[{channel}] error: {e}")
    if CHANNELS and failures == len(CHANNELS):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
