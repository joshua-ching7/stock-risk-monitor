import os
import requests
from datetime import datetime, timedelta
from dotenv import load_dotenv

load_dotenv()

NEWS_API_KEY = os.getenv("NEWS_API_KEY")
BASE_URL = "https://newsapi.ai/api/v1/article/getArticles"

TICKER_TO_COMPANY = {
    "AAPL": "Apple",
    "NVDA": "NVIDIA",
    "TSLA": "Tesla",
    "MSFT": "Microsoft",
    "GOOGL": "Google Alphabet",
    "AMZN": "Amazon",
    "META": "Meta Facebook",
    "NFLX": "Netflix",
    "AMD": "AMD",
    "INTC": "Intel",
}


def fetch_articles(ticker: str, days_back: int = 2, max_articles: int = 10, language: str = "en") -> list[dict]:
    if not NEWS_API_KEY:
        raise ValueError("NEWS_API_KEY not set in environment")

    company = TICKER_TO_COMPANY.get(ticker.upper(), ticker)
    date_start = (datetime.utcnow() - timedelta(days=days_back)).strftime("%Y-%m-%d")

    # newsapi.ai uses "eng" not "en"
    lang_code = "eng" if language == "en" else language

    payload = {
        "action": "getArticles",
        "keyword": f"{ticker} OR {company}",
        "keywordLoc": "body,title",
        "lang": lang_code,
        "dateStart": date_start,
        "articlesCount": min(max_articles, 100),
        "articlesSortBy": "rel",
        "resultType": "articles",
        "apiKey": NEWS_API_KEY,
    }

    response = requests.post(BASE_URL, json=payload, timeout=15)
    response.raise_for_status()
    data = response.json()

    articles = []
    for article in data.get("articles", {}).get("results", []):
        title = article.get("title", "")
        body = article.get("body", "")
        if title and body:
            articles.append({
                "title": title,
                "description": body[:300],
                "content": body[:1000],
                "url": article.get("url", ""),
                "published_at": article.get("dateTime", ""),
                "source": article.get("source", {}).get("title", "Unknown"),
            })

    return articles


def fetch_all_tickers(tickers: list[str], days_back: int = 2, max_articles: int = 10, language: str = "en") -> dict[str, list[dict]]:
    results = {}
    for ticker in tickers:
        print(f"Fetching news for {ticker}...")
        try:
            results[ticker] = fetch_articles(ticker, days_back, max_articles, language)
            print(f"  Found {len(results[ticker])} articles")
        except Exception as e:
            print(f"  Error fetching {ticker}: {e}")
            results[ticker] = []
    return results
