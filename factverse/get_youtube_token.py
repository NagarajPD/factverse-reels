"""One-time local helper to generate YOUTUBE_REFRESH_TOKEN via browser OAuth2."""

import json
import sys
from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python factverse/get_youtube_token.py <path_to_client_secret.json>")
        sys.exit(1)

    flow = InstalledAppFlow.from_client_secrets_file(sys.argv[1], SCOPES)
    creds = flow.run_local_server(port=0)
    print("\n=== COPY THESE TO GITHUB SECRETS ===")
    with open(sys.argv[1], "r", encoding="utf-8") as f:
        client_info = json.load(f)
    installed = client_info.get("installed") or client_info.get("web")
    print(f"YOUTUBE_CLIENT_ID:     {installed['client_id']}")
    print(f"YOUTUBE_CLIENT_SECRET: {installed['client_secret']}")
    print(f"YOUTUBE_REFRESH_TOKEN: {creds.refresh_token}")


if __name__ == "__main__":
    main()
