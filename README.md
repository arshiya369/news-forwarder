<div align="center">

# News Forwarder

### Scheduled Telegram → Bale News Bridge

[![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Requests](https://img.shields.io/badge/Requests-0288D1?style=for-the-badge)](https://requests.readthedocs.io/)
[![BeautifulSoup](https://img.shields.io/badge/BeautifulSoup-475569?style=for-the-badge)](https://www.crummy.com/software/BeautifulSoup/)
[![Bale Bot API](https://img.shields.io/badge/Bale_Bot_API-42B549?style=for-the-badge)](https://tapi.bale.ai/)
[![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-2088FF?style=for-the-badge&logo=githubactions&logoColor=white)](.github/workflows/forward.yml)
[![Every 10 minutes](https://img.shields.io/badge/schedule-10_min-27AE60?style=for-the-badge)](.github/workflows/forward.yml)

**Scrapes new posts from public Telegram channels and forwards them to a Bale messenger chat — no server, no database, just GitHub Actions.**

</div>

---

## 📌 Overview

`news-forwarder` is a lightweight bridge between public Telegram channels and [Bale](https://bale.ai/) messenger. Every 10 minutes a GitHub Actions job scrapes the public channel pages, compares each post ID against the last forwarded ID stored in `state.json`, and sends only new text posts through the Bale Bot API. State is persisted with the GitHub Actions cache, so the workflow needs no database or always-on host.

---

## ⚙️ How it works

```mermaid
flowchart LR
    A[Telegram public channels] --> B[Parse posts with BeautifulSoup]
    B --> C[Compare IDs with state.json]
    C --> D[New posts only]
    D --> E[Bale Bot API sendMessage]
    E --> F[Cache updated state.json]
```

### Features

- ⏰ Polls every **10 minutes** via GitHub Actions (`cron: "*/10 * * * *"`)
- 🆔 Deduplicates by Telegram `data-post` ID — each post is forwarded once
- 🧠 Persistent last-seen state via GitHub Actions cache (`actions/cache`)
- 🔐 All channel names, bot token and chat ID live in **repository secrets**, never in code
- 🔧 Manual `workflow_dispatch` with an optional `backfill` input to resend the latest N posts
- 🚦 `concurrency` guard prevents overlapping runs

---

## 🔑 Configuration (GitHub Secrets)

| Secret | Required | Description |
| :--- | :---: | :--- |
| `TG_CHANNEL` | ✅ | Comma-separated public Telegram channel usernames (without `@`) |
| `BALE_TOKEN` | ✅ | Bale bot token from `@BotFather` |
| `BALE_CHAT_ID` | ✅ | Target Bale chat / channel ID |
| `BACKFILL` | — | Optional number of latest posts to resend on a manual dispatch |

---

## 🚀 Run Locally

```bash
git clone https://github.com/arshiya369/news-forwarder.git
cd news-forwarder
pip install -r requirements.txt

export TG_CHANNEL="channel1,channel2"
export BALE_TOKEN="your-bale-bot-token"
export BALE_CHAT_ID="your-chat-id"

python main.py
```

> **Note:** `last_id.txt` is a leftover placeholder; the active state file used by `main.py` and the workflow cache is `state.json` (created on first run).

To resend the latest 3 posts once: `BACKFILL=3 python main.py`.

---

## 📁 Project Structure

```text
.
├── main.py                     # Scraper, state handling and Bale sender
├── requirements.txt
└── .github/workflows/forward.yml
```

### Implementation notes

- Messages are prefixed with `📢 <channel>` and truncated to Bale's 4000-character limit.
- Only posts with non-empty text are forwarded (media-only posts are skipped but still advance the last-seen ID).
- Each channel is processed in its own `try/except`, so one failing channel does not stop the others; state is saved after every channel.

---

## 📜 License

See the repository license or [MIT](https://opensource.org/license/mit).
