# YouTube OAuth2 Setup & Channel Refresh Token Guide

To use `yt_studio.py` with any YouTube channel, you need three environment variables:
- `YT_CLIENT_ID`
- `YT_CLIENT_SECRET`
- `YT_REFRESH_TOKEN` (channel-specific — you can reuse the **same** Client ID & Client Secret across multiple channels and generate a separate Refresh Token for each channel)

---

## Part 1: Get `YT_CLIENT_ID` and `YT_CLIENT_SECRET` (One-Time Setup)

1. Open **Google Cloud Console**: https://console.cloud.google.com/
2. Create or select a project.
3. Enable both APIs:
   - **YouTube Data API v3**: https://console.cloud.google.com/apis/library/youtube.googleapis.com
   - **YouTube Analytics API**: https://console.cloud.google.com/apis/library/youtubeanalytics.googleapis.com
4. Configure **OAuth Consent Screen**: https://console.cloud.google.com/apis/credentials/consent
   - User Type: **External**
   - Add scopes:
     - `https://www.googleapis.com/auth/youtube.force-ssl`
     - `https://www.googleapis.com/auth/yt-analytics.readonly`
   - Under **Test users**, add the Google account email(s) that manage your YouTube channel(s).
   - *(Tip: While the app is in **Testing** status, Google expires refresh tokens after 7 days. Click **Publish App** in OAuth Consent Screen to move to Production so refresh tokens stay long-lived.)*
5. Create **OAuth Client ID**: https://console.cloud.google.com/apis/credentials
   - Click **+ Create Credentials → OAuth client ID**
   - Application type: **Desktop app** *(works directly with `http://localhost:8085` without manually adding redirect URIs; if you choose **Web application**, add `http://localhost:8085` and/or `https://developers.google.com/oauthplayground` under Authorized redirect URIs)*
   - Copy your **Client ID** (`YT_CLIENT_ID`) and **Client Secret** (`YT_CLIENT_SECRET`).

---

## Part 2: Generate `YT_REFRESH_TOKEN` for Any Channel

### Option A: Using [`scripts/yt_oauth.py`](../scripts/yt_oauth.py) (Recommended, Python 3 stdlib only)

**On a local machine (macOS / Linux / Windows):**
```bash
python3 <skill-dir>/scripts/yt_oauth.py \
  --client-id "YOUR_CLIENT_ID" \
  --client-secret "YOUR_CLIENT_SECRET"
```
1. Your browser opens the Google sign-in screen.
2. Sign in with the Google account that owns/manages the channel, then **select the exact YouTube channel / Brand Account** you want to authorize.
3. Click **Continue / Allow**.
4. The terminal prints the verified Channel Name, Channel ID, and `YT_REFRESH_TOKEN=...`.

**On a headless Cloud VM / remote server:**
```bash
python3 <skill-dir>/scripts/yt_oauth.py --manual \
  --client-id "YOUR_CLIENT_ID" \
  --client-secret "YOUR_CLIENT_SECRET"
```
1. Copy the printed URL and open it in your local browser.
2. Select the target YouTube channel / Brand Account and approve.
3. Your browser will redirect to `http://localhost:8085/?code=...` (the page will say "unable to connect" — that's expected).
4. Copy the full URL from your browser's address bar and paste it into the terminal.
5. The script exchanges the code and prints your `YT_REFRESH_TOKEN`.

### Option B: Using Google OAuth 2.0 Playground (No Script Needed)

1. Ensure `https://developers.google.com/oauthplayground` is listed under **Authorized redirect URIs** for your OAuth client in Google Cloud Console (requires a **Web application** client).
2. Open **OAuth 2.0 Playground**: https://developers.google.com/oauthplayground/
3. Click the **Settings gear icon (⚙)** in the top right:
   - Check **Use your own OAuth credentials**
   - Paste your `YT_CLIENT_ID` and `YT_CLIENT_SECRET`
4. In **Step 1 (Select & authorize APIs)**, paste these two scopes in the input box:
   ```text
   https://www.googleapis.com/auth/youtube.force-ssl https://www.googleapis.com/auth/yt-analytics.readonly
   ```
   and click **Authorize APIs**.
5. Sign in and **select the target YouTube channel / Brand Account**.
6. In **Step 2**, click **Exchange authorization code for tokens**.
7. Copy the **`refresh_token`** value → save it as `YT_REFRESH_TOKEN`.

---

## Multiple Channels Setup

You only need **one** `YT_CLIENT_ID` and `YT_CLIENT_SECRET`. Generate a separate refresh token per channel (selecting each channel / Brand Account during OAuth) and store them as named environment variables:

```env
YT_CLIENT_ID=...
YT_CLIENT_SECRET=...

YT_REFRESH_TOKEN=...            # default channel (optional)
YT_REFRESH_TOKEN_TECH=...       # --channel tech
YT_REFRESH_TOKEN_HISTORY=...    # --channel history
```

Generate a named token directly with `yt_oauth.py`:
```bash
python3 <skill-dir>/scripts/yt_oauth.py --channel tech
```

Then target any channel in `yt_studio.py` using `--channel <name>` (or `YT_CHANNEL=<name>`):
```bash
~/.venvs/video-pipeline/bin/python <skill-dir>/scripts/yt_studio.py --channel tech status
~/.venvs/video-pipeline/bin/python <skill-dir>/scripts/yt_studio.py --channel history apply <VIDEO_ID> publish.md --next-slot
```

---

## Troubleshooting
- **No `refresh_token` returned:** Revoke previous access for your app at https://myaccount.google.com/permissions and re-run `yt_oauth.py` (it passes `prompt=consent` + `access_type=offline`).
- **`invalid_grant` after 7 days:** Your Google Cloud OAuth Consent Screen is still in **Testing** mode. Publish the app (or re-authorize).
- **Wrong channel authorized:** When Google shows the account/channel picker, pick the specific **Brand Account / Channel** (not the personal profile) and re-run `yt_oauth.py` — the script prints the authorized Channel Name & ID so you can confirm immediately.
