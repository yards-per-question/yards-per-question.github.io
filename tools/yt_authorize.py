"""One-time YouTube sign-in for the Yards Per Question pipeline (uploads, captions, analytics).

Works on your own computer or in Google Cloud Shell (the terminal in the Cloud console).

    pip install --user google-auth-oauthlib
    python3 yt_authorize.py                       # asks for the client ID and secret
    python3 yt_authorize.py client_secret.json    # or reads the downloaded Desktop-app file

It prints a Google link. Open it, sign in with the channel's account, choose the channel and
allow access. Google then sends you to a page that will NOT load (http://localhost/...): that
is expected. Copy that page's full address from the address bar and paste it back here.

The script then prints three values to save as environment variables in the Claude cloud
environment's settings (never in chat, never in a repository):
YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN.
"""
import getpass
import json
import os
import sys

from google_auth_oauthlib.flow import Flow

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.force-ssl",
    "https://www.googleapis.com/auth/yt-analytics.readonly",
]
REDIRECT = "http://localhost"
os.environ["OAUTHLIB_INSECURE_TRANSPORT"] = "1"   # the localhost address is never actually loaded
os.environ["OAUTHLIB_RELAX_TOKEN_SCOPE"] = "1"


def client() -> dict:
    if len(sys.argv) > 1:
        return json.load(open(sys.argv[1]))["installed"]
    cid = input("Client ID (Desktop app client): ").strip()
    secret = getpass.getpass("Client secret (hidden as you paste): ").strip()
    return {"client_id": cid, "client_secret": secret}


def main() -> None:
    c = client()
    config = {"installed": {**c, "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                            "token_uri": "https://oauth2.googleapis.com/token",
                            "redirect_uris": [REDIRECT]}}
    flow = Flow.from_client_config(config, SCOPES, redirect_uri=REDIRECT)
    url, _ = flow.authorization_url(prompt="consent", access_type="offline")
    print("\n1. Open this link and allow access:\n\n" + url + "\n")
    back = input("2. Paste the full address of the page that didn't load: ").strip()
    flow.fetch_token(authorization_response=back)
    creds = flow.credentials
    granted = set(creds.granted_scopes or SCOPES)
    missing = [s.rsplit("/", 1)[1] for s in SCOPES if s not in granted]
    if not creds.refresh_token:
        sys.exit("Google returned no refresh token. Remove the app at "
                 "myaccount.google.com/permissions and run this again.")
    if missing:
        print("Warning: these permissions were not ticked:", ", ".join(missing))
    print("\nSave these three as environment variables (Claude cloud environment > Edit):\n")
    print(f"YT_CLIENT_ID={c['client_id']}")
    print(f"YT_CLIENT_SECRET={c['client_secret']}")
    print(f"YT_REFRESH_TOKEN={creds.refresh_token}")
    print("\nThen clear this screen (type: clear). Don't paste these anywhere else.")


if __name__ == "__main__":
    main()
