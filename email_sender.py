import os
import base64
import json
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

import requests
from dotenv import load_dotenv

load_dotenv()

GMAIL_CLIENT_ID = os.getenv("GMAIL_CLIENT_ID")
GMAIL_CLIENT_SECRET = os.getenv("GMAIL_CLIENT_SECRET")
GMAIL_REFRESH_TOKEN = os.getenv("GMAIL_REFRESH_TOKEN")
TOKEN_URL = "https://oauth2.googleapis.com/token"
GMAIL_SEND_URL = "https://gmail.googleapis.com/gmail/v1/users/me/messages/send"

SEVERITY_COLORS = {
    "high": "#d32f2f",
    "medium": "#f57c00",
    "low": "#388e3c",
}

SEVERITY_EMOJI = {
    "high": "🔴",
    "medium": "🟠",
    "low": "🟢",
}


def _get_access_token() -> str:
    resp = requests.post(TOKEN_URL, data={
        "client_id": GMAIL_CLIENT_ID,
        "client_secret": GMAIL_CLIENT_SECRET,
        "refresh_token": GMAIL_REFRESH_TOKEN,
        "grant_type": "refresh_token",
    }, timeout=15)
    resp.raise_for_status()
    return resp.json()["access_token"]


def _risk_block_html(risk: dict) -> str:
    severity = risk.get("severity", "low")
    color = SEVERITY_COLORS.get(severity, "#666")
    emoji = SEVERITY_EMOJI.get(severity, "")
    score = risk.get("score", "?")
    url = risk.get("source_url", "#")
    headline = risk.get("source_headline", "")

    return f"""
    <div style="border-left: 4px solid {color}; padding: 10px 14px; margin: 10px 0; background: #fafafa; border-radius: 2px;">
      <div style="display:flex; align-items:center; gap:8px;">
        <span style="font-size:13px; font-weight:bold; color:{color};">{emoji} {risk['title']}</span>
        <span style="font-size:11px; background:{color}; color:white; padding:2px 7px; border-radius:10px;">Score: {score}/10</span>
      </div>
      <p style="margin:8px 0 4px; font-size:13px; color:#333;">{risk['explanation']}</p>
      <a href="{url}" style="font-size:11px; color:#666;">Source: {headline}</a>
    </div>"""


def _ticker_section_html(ticker: str, analysis: dict) -> str:
    risks = analysis.get("risks", [])
    summary = analysis.get("overall_summary", "")
    high_count = sum(1 for r in risks if r.get("severity") == "high")
    med_count = sum(1 for r in risks if r.get("severity") == "medium")
    low_count = sum(1 for r in risks if r.get("severity") == "low")

    header_color = "#d32f2f" if high_count else ("#f57c00" if med_count else "#388e3c")

    risk_html = "".join(_risk_block_html(r) for r in risks) if risks else \
        '<p style="color:#666; font-size:13px;">No significant risks identified.</p>'

    badge = ""
    if high_count:
        badge = f'<span style="background:#d32f2f;color:white;padding:2px 8px;border-radius:10px;font-size:11px;margin-left:8px;">{high_count} HIGH</span>'
    elif med_count:
        badge = f'<span style="background:#f57c00;color:white;padding:2px 8px;border-radius:10px;font-size:11px;margin-left:8px;">{med_count} MEDIUM</span>'

    return f"""
    <div style="margin: 24px 0; border: 1px solid #e0e0e0; border-radius: 6px; overflow:hidden;">
      <div style="background:{header_color}; padding:12px 16px;">
        <span style="color:white; font-size:18px; font-weight:bold;">{ticker}</span>{badge}
        <span style="color:rgba(255,255,255,0.8); font-size:11px; margin-left:8px;">
          🔴 {high_count} high &nbsp; 🟠 {med_count} medium &nbsp; 🟢 {low_count} low
        </span>
      </div>
      <div style="padding:14px 16px;">
        <p style="font-size:13px; color:#444; margin:0 0 12px;"><em>{summary}</em></p>
        {risk_html}
      </div>
    </div>"""


def build_html_email(ticker_results: dict[str, dict]) -> str:
    date_str = datetime.utcnow().strftime("%B %d, %Y")
    total_high = sum(
        sum(1 for r in a.get("risks", []) if r.get("severity") == "high")
        for a in ticker_results.values()
    )

    alert_banner = ""
    if total_high > 0:
        alert_banner = f"""
        <div style="background:#d32f2f; color:white; padding:10px 16px; border-radius:4px; margin-bottom:20px; font-size:13px;">
          ⚠️ <strong>{total_high} high-severity risk(s)</strong> detected across your portfolio today.
        </div>"""

    sections = "".join(_ticker_section_html(t, a) for t, a in ticker_results.items())

    return f"""
    <!DOCTYPE html>
    <html>
    <head><meta charset="utf-8"></head>
    <body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; max-width:680px; margin:0 auto; padding:24px; color:#222;">
      <div style="border-bottom:2px solid #1a237e; padding-bottom:12px; margin-bottom:8px;">
        <h1 style="margin:0; font-size:22px; color:#1a237e;">Stock Risk Digest</h1>
        <p style="margin:4px 0 0; font-size:13px; color:#666;">{date_str} &middot; Powered by NewsAPI + Claude</p>
      </div>
      {alert_banner}
      {sections}
      <p style="font-size:11px; color:#aaa; margin-top:32px; border-top:1px solid #eee; padding-top:12px;">
        This digest is generated automatically. It is not financial advice.
        To change monitored tickers, edit config.json.
      </p>
    </body>
    </html>"""


def send_email(recipient: str, subject: str, html_body: str) -> None:
    access_token = _get_access_token()

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = "me"
    msg["To"] = recipient
    msg.attach(MIMEText(html_body, "html"))

    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()

    resp = requests.post(
        GMAIL_SEND_URL,
        headers={"Authorization": f"Bearer {access_token}", "Content-Type": "application/json"},
        json={"raw": raw},
        timeout=15,
    )
    resp.raise_for_status()
    print(f"Email sent to {recipient}")


def send_risk_digest(ticker_results: dict[str, dict], recipient: str) -> None:
    date_str = datetime.utcnow().strftime("%b %d")
    total_high = sum(
        sum(1 for r in a.get("risks", []) if r.get("severity") == "high")
        for a in ticker_results.values()
    )

    if total_high:
        subject = f"⚠️ Stock Risk Digest {date_str} — {total_high} High Severity Alert(s)"
    else:
        subject = f"Stock Risk Digest {date_str} — No High Severity Risks"

    html = build_html_email(ticker_results)
    send_email(recipient, subject, html)
