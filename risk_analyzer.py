import os
import json
import anthropic
from dotenv import load_dotenv

load_dotenv(override=True)


def _client() -> anthropic.Anthropic:
    return anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

SYSTEM_PROMPT = """You are a financial risk analyst. Given a list of news articles about a stock,
identify specific risks to the stock's value or business.

For each risk found, provide:
- A short title (5-10 words)
- A severity score from 1-10 (1=trivial, 10=existential threat)
- A severity label: "high" (7-10), "medium" (4-6), or "low" (1-3)
- A 2-3 sentence explanation of why this is a risk
- The source article headline that surfaced this risk

Return ONLY valid JSON in this exact format:
{
  "risks": [
    {
      "title": "...",
      "score": 8,
      "severity": "high",
      "explanation": "...",
      "source_headline": "...",
      "source_url": "..."
    }
  ],
  "overall_summary": "One paragraph summary of the risk landscape for this stock based on recent news."
}

If there are no meaningful risks, return {"risks": [], "overall_summary": "No significant risks identified in recent news."}"""


def build_article_text(articles: list[dict]) -> str:
    lines = []
    for i, a in enumerate(articles, 1):
        lines.append(f"Article {i}: {a['title']}")
        lines.append(f"Source: {a['source']} | Published: {a['published_at']}")
        lines.append(f"URL: {a['url']}")
        lines.append(f"Summary: {a['description']}")
        if a.get("content"):
            lines.append(f"Content: {a['content'][:500]}")
        lines.append("")
    return "\n".join(lines)


def analyze_risks(ticker: str, articles: list[dict]) -> dict:
    if not articles:
        return {
            "risks": [],
            "overall_summary": "No news articles found for this ticker in the selected time window."
        }

    article_text = build_article_text(articles)

    message = _client().messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=2048,
        system=SYSTEM_PROMPT,
        messages=[
            {
                "role": "user",
                "content": f"Analyze the following news articles about {ticker} and identify risks:\n\n{article_text}"
            }
        ]
    )

    raw = message.content[0].text.strip()

    # Strip markdown code fences if present
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
        raw = raw.strip()

    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {
            "risks": [],
            "overall_summary": f"Error parsing risk analysis response: {raw[:200]}"
        }


def analyze_all_tickers(ticker_articles: dict[str, list[dict]], min_severity: str = "low") -> dict[str, dict]:
    severity_rank = {"low": 1, "medium": 2, "high": 3}
    min_rank = severity_rank.get(min_severity, 1)

    results = {}
    for ticker, articles in ticker_articles.items():
        print(f"Analyzing risks for {ticker}...")
        analysis = analyze_risks(ticker, articles)

        # Filter by minimum severity
        analysis["risks"] = [
            r for r in analysis.get("risks", [])
            if severity_rank.get(r.get("severity", "low"), 1) >= min_rank
        ]

        # Sort by score descending
        analysis["risks"].sort(key=lambda r: r.get("score", 0), reverse=True)

        results[ticker] = analysis
        print(f"  Found {len(analysis['risks'])} risks")

    return results
