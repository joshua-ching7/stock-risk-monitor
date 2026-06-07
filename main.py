import json
import time
import schedule
from datetime import datetime, timezone
from pathlib import Path

from news_fetcher import fetch_all_tickers
from risk_analyzer import analyze_all_tickers
from email_sender import send_risk_digest


def load_config() -> dict:
    config_path = Path(__file__).parent / "config.json"
    with open(config_path) as f:
        return json.load(f)


def run_digest() -> None:
    print(f"\n[{datetime.now(timezone.utc).isoformat()}] Running stock risk digest...")
    config = load_config()

    tickers = config["tickers"]
    recipient = config["email"]["recipient"]
    news_cfg = config["news"]
    risk_cfg = config["risk"]

    # 1. Fetch news
    ticker_articles = fetch_all_tickers(
        tickers=tickers,
        days_back=news_cfg["days_back"],
        max_articles=news_cfg["max_articles_per_ticker"],
        language=news_cfg["language"],
    )

    # 2. Analyze risks via Claude
    ticker_results = analyze_all_tickers(
        ticker_articles=ticker_articles,
        min_severity=risk_cfg["min_severity_to_include"],
    )

    # 3. Send email
    send_risk_digest(ticker_results=ticker_results, recipient=recipient)

    print("Done.")


def main() -> None:
    config = load_config()
    send_hour = config["email"].get("send_hour_utc", 12)
    send_time = f"{send_hour:02d}:00"

    print(f"Stock Risk Monitor started.")
    print(f"Monitoring: {', '.join(config['tickers'])}")
    print(f"Daily digest scheduled at {send_time} UTC")
    print("Press Ctrl+C to stop.\n")

    schedule.every().day.at(send_time).do(run_digest)

    # Run immediately on startup so you can verify it works
    print("Running initial digest now...")
    run_digest()

    while True:
        schedule.run_pending()
        time.sleep(60)


if __name__ == "__main__":
    main()
