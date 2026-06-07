"""
Run this script ONCE to generate your Gmail refresh token.
Prerequisites:
  1. Create a project at https://console.cloud.google.com
  2. Enable the Gmail API
  3. Create OAuth2 credentials (Desktop app type)
  4. Download credentials.json and place it next to this file
  5. Run: python gmail_auth.py
  6. Copy the printed values into your .env file
"""

import json
from pathlib import Path

from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
import google.oauth2.credentials

SCOPES = ["https://www.googleapis.com/auth/gmail.send"]
CREDENTIALS_FILE = Path(__file__).parent / "credentials.json"


def main():
    if not CREDENTIALS_FILE.exists():
        print("ERROR: credentials.json not found.")
        print("Download it from Google Cloud Console > APIs & Services > Credentials")
        return

    flow = InstalledAppFlow.from_client_secrets_file(str(CREDENTIALS_FILE), SCOPES)
    creds = flow.run_local_server(port=0)

    with open(CREDENTIALS_FILE) as f:
        client_data = json.load(f)

    client_info = client_data.get("installed") or client_data.get("web", {})

    print("\n=== Add these to your .env file ===\n")
    print(f"GMAIL_CLIENT_ID={client_info.get('client_id')}")
    print(f"GMAIL_CLIENT_SECRET={client_info.get('client_secret')}")
    print(f"GMAIL_REFRESH_TOKEN={creds.refresh_token}")
    print("\n====================================\n")


if __name__ == "__main__":
    main()
