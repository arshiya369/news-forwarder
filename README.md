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

## Overview

`news-forwarder` is a lightweight bridge between public Telegram channels and [Bale](https://bale.ai/) messenger. On every run a GitHub Actions job scrapes the public channel pages, compares each post ID against the last forwarded ID stored in `state.json`, and sends only new text posts through the Bale Bot API.

`state.json` is **committed back to this repository** after every change, so the last-seen position survives cache eviction, workflow outages and long periods without runs. The same commit step also refreshes a `.heartbeat` file every two weeks, which keeps repository activity going so GitHub never disables the scheduled workflow after 60 days of inactivity.

---

## How it works

```mermaid
flowchart LR
    A[Telegram public channels] --> B[Parse posts with BeautifulSoup]
    B --> C[Compare IDs with state.json]
    C --> D[New posts only]
    D --> E[Bale Bot API sendMessage]
    E --> F[Commit state.json + .heartbeat to the repo]
```

### Features

- ⏰ Polls every **10 minutes** via GitHub Actions (`cron: "*/10 * * * *"`), and can be triggered externally (for example by a cron-job.org job calling `workflow_dispatch`) because GitHub's own cron is best-effort
- 🆔 Deduplicates by Telegram `data-post` ID — each post is forwarded once
- 🧠 Durable last-seen state in `state.json`, versioned in this repository
- 🛡️ Network failures are retried; a failed Bale send never marks the post as delivered, so it is retried on the next run
- 💓 Automatic `.heartbeat` commit every 14 days keeps the scheduled workflow from being disabled after 60 days without repo activity
- 🔐 All channel names, bot token and chat ID live in **repository secrets**, never in code
- 🔧 Manual `workflow_dispatch` with an optional `backfill` input to resend the latest N posts
- 🚦 `concurrency` guard prevents overlapping runs; pushes are retried after a rebase if `main` moved

---

## Configuration (GitHub Secrets)

| Secret | Required | Description |
| :--- | :---: | :--- |
| `TG_CHANNEL` | ✅ | Comma-separated public Telegram channel usernames (without `@`) |
| `BALE_TOKEN` | ✅ | Bale bot token from `@BotFather` |
| `BALE_CHAT_ID` | ✅ | Target Bale chat / channel ID |

The optional `backfill` value is a `workflow_dispatch` **input** (not a secret):

```bash
gh workflow run forward.yml -f backfill=3
```

Or run it from the **Actions → Forward News → Run workflow** button.

---

## Run Locally

```bash
git clone https://github.com/arshiya369/news-forwarder.git
cd news-forwarder
pip install -r requirements.txt

export TG_CHANNEL="channel1,channel2"
export BALE_TOKEN="your-bale-bot-token"
export BALE_CHAT_ID="your-chat-id"

python main.py
```

> **Note:** `last_id.txt` is an unused leftover placeholder; the active state file is `state.json` (created on first run and updated in place).

To resend the latest 3 posts once: `BACKFILL=3 python main.py`.

---

## Project Structure

```text
.
├── main.py                     # Scraper, state handling and Bale sender
├── requirements.txt
├── state.json                  # Last forwarded post ID per channel (auto-committed)
├── .heartbeat                  # Timestamp of the last keep-alive commit (auto-committed)
├── .gitignore
└── .github/workflows/forward.yml
```

### Implementation notes

- Messages are prefixed with `📢 <channel>` and truncated to Bale's 4000-character limit.
- Telegram fetches and Bale sends are retried up to 3 times with backoff.
- Only posts with non-empty text are forwarded; media-only posts are skipped but still advance the last-seen ID.
- Each channel is processed in its own `try/except`, so one failing channel does not stop the others; state is saved after every delivered post. If every channel fails, the job exits non-zero so the failure is visible in Actions.
- On the very first run for a channel the state is initialised to the newest post, so the bot does not spam the whole channel history.
- **One-time migration:** the first run after the switch to repo-stored state restores the old `actions/cache` state (`restore-keys: state-`) if `state.json` is not yet in the repository, so no posts are skipped. After that, the cache is no longer used.

---

## License

See the repository license or [MIT](https://opensource.org/license/mit).
