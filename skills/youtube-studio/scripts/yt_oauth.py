#!/usr/bin/env python3
"""Generate a YouTube OAuth2 refresh token (YT_REFRESH_TOKEN) for any channel
using your YT_CLIENT_ID and YT_CLIENT_SECRET. Pure Python 3 standard library.

Scopes requested:
  - https://www.googleapis.com/auth/youtube.force-ssl
  - https://www.googleapis.com/auth/yt-analytics.readonly

Usage:
  # Local machine (auto-captures redirect on http://localhost:8085):
  python3 scripts/yt_oauth.py --client-id <ID> --client-secret <SECRET>

  # Or reading YT_CLIENT_ID / YT_CLIENT_SECRET from environment:
  python3 scripts/yt_oauth.py

  # Headless / Cloud VM (prints URL, you paste back the redirected URL or code):
  python3 scripts/yt_oauth.py --manual
"""
import argparse
import http.server
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import webbrowser

AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
CHANNELS_URL = "https://www.googleapis.com/youtube/v3/channels?part=snippet&mine=true"
SCOPES = [
    "https://www.googleapis.com/auth/youtube.force-ssl",
    "https://www.googleapis.com/auth/yt-analytics.readonly",
]


def build_auth_url(client_id, redirect_uri):
    params = {
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": " ".join(SCOPES),
        "access_type": "offline",
        "prompt": "consent select_account",
    }
    return f"{AUTH_URL}?{urllib.parse.urlencode(params)}"


def extract_code(raw_input):
    val = raw_input.strip()
    if "code=" in val:
        parsed = urllib.parse.urlparse(val)
        qs = urllib.parse.parse_qs(parsed.query)
        if "code" in qs and qs["code"]:
            return qs["code"][0]
    return val


def capture_code_locally(port):
    result = {"code": None, "error": None}

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            parsed = urllib.parse.urlparse(self.path)
            qs = urllib.parse.parse_qs(parsed.query)
            if "code" in qs:
                result["code"] = qs["code"][0]
                body = b"<h2>Success! You can close this tab and return to your terminal.</h2>"
                self.send_response(200)
            else:
                result["error"] = qs.get("error", ["unknown_error"])[0]
                body = f"<h2>OAuth failed: {result['error']}</h2>".encode("utf-8")
                self.send_response(400)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format, *args):
            return

    server = http.server.HTTPServer(("127.0.0.1", port), Handler)
    server.handle_request()
    server.server_close()
    if result["error"]:
        sys.exit(f"ERROR: Google OAuth returned error: {result['error']}")
    if not result["code"]:
        sys.exit("ERROR: Did not receive an authorization code.")
    return result["code"]


def exchange_code(client_id, client_secret, code, redirect_uri):
    data = urllib.parse.urlencode(
        {
            "client_id": client_id,
            "client_secret": client_secret,
            "code": code,
            "redirect_uri": redirect_uri,
            "grant_type": "authorization_code",
        }
    ).encode("utf-8")
    req = urllib.request.Request(TOKEN_URL, data=data, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", errors="replace")
        sys.exit(f"ERROR: Token exchange failed (HTTP {e.code}): {detail}")


def fetch_channel_info(access_token):
    req = urllib.request.Request(
        CHANNELS_URL,
        headers={"Authorization": f"Bearer {access_token}"},
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            items = data.get("items", [])
            if items:
                ch = items[0]
                return ch.get("id", ""), ch.get("snippet", {}).get("title", "")
    except Exception:
        pass
    return "", ""


def main():
    ap = argparse.ArgumentParser(
        description="Generate a YouTube OAuth2 refresh token for any channel."
    )
    ap.add_argument("--client-id", default=os.environ.get("YT_CLIENT_ID", "").strip())
    ap.add_argument("--client-secret", default=os.environ.get("YT_CLIENT_SECRET", "").strip())
    ap.add_argument("--port", type=int, default=8085, help="Local callback port (default: 8085)")
    ap.add_argument(
        "--redirect-uri",
        default="",
        help="Custom redirect URI (default: http://localhost:<port>)",
    )
    ap.add_argument(
        "--manual",
        action="store_true",
        help="Headless/cloud mode: print auth URL and paste redirected URL or code",
    )
    ap.add_argument("--no-browser", action="store_true", help="Do not auto-open browser")
    ap.add_argument(
        "--channel",
        default="",
        help="Optional channel alias to print YT_REFRESH_TOKEN_<CHANNEL>=...",
    )
    args = ap.parse_args()

    if not args.client_id or not args.client_secret:
        sys.exit(
            "ERROR: Provide --client-id and --client-secret (or set YT_CLIENT_ID and YT_CLIENT_SECRET)."
        )

    redirect_uri = args.redirect_uri or f"http://localhost:{args.port}"
    url = build_auth_url(args.client_id, redirect_uri)

    print("1. Open this URL in your browser and select the exact YouTube channel / Brand Account:")
    print(f"\n   {url}\n")

    if args.manual:
        print(
            "2. After approving, your browser will redirect to localhost (an 'unable to connect' page is normal on a remote VM)."
        )
        raw = input("3. Paste the full redirected URL (or just the 'code' value): ")
        code = extract_code(raw)
    else:
        if not args.no_browser:
            webbrowser.open(url)
        print(f"2. Waiting for Google redirect on {redirect_uri} ...")
        code = capture_code_locally(args.port)

    token_data = exchange_code(args.client_id, args.client_secret, code, redirect_uri)
    refresh_token = token_data.get("refresh_token", "")
    access_token = token_data.get("access_token", "")

    if not refresh_token:
        sys.exit(
            "ERROR: No refresh_token returned. Make sure you approved consent (try revoking prior access at https://myaccount.google.com/permissions and retry)."
        )

    ch_id, ch_title = fetch_channel_info(access_token)
    env_var = "YT_REFRESH_TOKEN"
    if args.channel.strip():
        norm = re.sub(r"[^A-Za-z0-9]+", "_", args.channel.strip()).strip("_").upper()
        env_var = f"YT_REFRESH_TOKEN_{norm}"
    print("\n=== YouTube OAuth Refresh Token Generated ===")
    if ch_title or ch_id:
        print(f"Channel: {ch_title} ({ch_id})")
    print(f"{env_var}={refresh_token}")
    print("\nStore this in your .env or cloud secret vault. Never commit it to Git.")


if __name__ == "__main__":
    main()
