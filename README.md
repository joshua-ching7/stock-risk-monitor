# Stock Risk Monitor

Fetches news for your watched stocks via NewsAPI and other external sources, analyzes risks using Claude, and emails you a daily digest.

---

## Setup

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure your stocks

Edit `config.json` to add or remove tickers:

```json
{
  "tickers": ["VOO", "NVDA", "TSLA"],
  ...
}
```

### 3. Set up API keys

Copy `.env.example` to `.env`:

```bash
cp .env.example .env
```

Then fill in:

| Variable | Where to get it |
|---|---|
| `NEWS_API_KEY` | https://newsapi.org — free tier gives 100 requests/day |
| `ANTHROPIC_API_KEY` | https://console.anthropic.com |
| `GMAIL_CLIENT_ID` | Google Cloud Console (see below) |
| `GMAIL_CLIENT_SECRET` | Google Cloud Console (see below) |
| `GMAIL_REFRESH_TOKEN` | Run `gmail_auth.py` (see below) |

---

## Gmail OAuth2 Setup (one-time)

### Step 1 — Create a Google Cloud project

1. Go to https://console.cloud.google.com
2. Create a new project (name it anything, e.g. "Stock Risk Monitor")
3. Go to **APIs & Services → Library** and enable **Gmail API**

### Step 2 — Create OAuth2 credentials

1. Go to **APIs & Services → Credentials**
2. Click **Create Credentials → OAuth client ID**
3. Application type: **Desktop app**
4. Name it anything and click Create
5. Click **Download JSON** — save as `credentials.json` in this folder

### Step 3 — Configure consent screen

1. Go to **APIs & Services → OAuth consent screen**
2. Choose **External**, fill in app name and your email
3. Add your Gmail address as a **Test user**

### Step 4 — Generate your refresh token

```bash
python gmail_auth.py
```

A browser window will open. Sign in with your Gmail account and allow access.
The script will print your `GMAIL_CLIENT_ID`, `GMAIL_CLIENT_SECRET`, and `GMAIL_REFRESH_TOKEN`.
Copy them into your `.env` file.

---

## Running

```bash
python main.py
```

The app will:
1. Run an immediate digest on startup so you can verify everything works
2. Schedule a daily digest at the `send_hour_utc` time set in `config.json` (default: 12:00 UTC = 7am EST)

---

## Configuration reference (`config.json`)

| Key | Default | Description |
|---|---|---|
| `tickers` | `["AAPL","NVDA","TSLA"]` | List of stock tickers to monitor |
| `email.recipient` | your email | Where to send the digest |
| `email.send_hour_utc` | `12` | Hour (UTC) to send daily email |
| `news.days_back` | `2` | How many days of news to pull |
| `news.max_articles_per_ticker` | `10` | Max articles per stock |
| `risk.min_severity_to_include` | `"low"` | Minimum risk severity: `"low"`, `"medium"`, or `"high"` |

---

## Project structure

```
├── main.py           # Entry point + scheduler
├── news_fetcher.py   # Pulls articles from NewsAPI
├── risk_analyzer.py  # Sends articles to Claude for risk assessment
├── email_sender.py   # Builds HTML email and sends via Gmail API
├── gmail_auth.py     # One-time script to generate Gmail refresh token
├── config.json       # Tickers, email settings, news settings
├── .env              # API keys (never commit this)
├── .env.example      # Template for .env
└── requirements.txt
```
