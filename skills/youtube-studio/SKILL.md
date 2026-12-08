---
name: youtube-studio
description: Manage YouTube uploads, metadata, chapters, AI disclosures, scheduled publishing, thumbnails, and analytics via YouTube Data API v3 and Analytics API (yt_studio.py).
---
# YouTube Studio Automation (`youtube-studio`)

Automates YouTube Data API v3 (`youtube.force-ssl`) and YouTube Analytics API (`yt-analytics.readonly`) workflows via [`scripts/yt_studio.py`](./scripts/yt_studio.py).

## Prerequisite Environment Variables (Raw Secrets)
Google OAuth2 `POST /token` requires all three values in the request body (not proxy headers):
- `YT_CLIENT_ID` *(shared across all channels)*
- `YT_CLIENT_SECRET` *(shared across all channels)*
- `YT_REFRESH_TOKEN` *(default channel)* — or `YT_REFRESH_TOKEN_<CHANNEL>` when managing multiple channels with `--channel <name>` (or `YT_CHANNEL=<name>`).

If any are missing, emit `raw_secret` credential cards (`YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`) and never print secrets or tokens.

### Generating `YT_REFRESH_TOKEN` for Any Channel
If the user already has `YT_CLIENT_ID` and `YT_CLIENT_SECRET` and needs a channel-specific `YT_REFRESH_TOKEN`, offer either:
1. **Google OAuth 2.0 Playground (browser):** https://developers.google.com/oauthplayground/
   - Add `https://developers.google.com/oauthplayground` to Authorized redirect URIs in Google Cloud Console.
   - Click ⚙ → **Use your own OAuth credentials** → enter `YT_CLIENT_ID` & `YT_CLIENT_SECRET`.
   - Authorize scopes `https://www.googleapis.com/auth/youtube.force-ssl https://www.googleapis.com/auth/yt-analytics.readonly`, select the YouTube channel / Brand Account, and exchange code for `refresh_token`.
2. **CLI script [`scripts/yt_oauth.py`](./scripts/yt_oauth.py)** (pure Python stdlib, supports local browser callback or `--manual` for cloud VMs):
```bash
# Local machine:
python3 <skill-dir>/scripts/yt_oauth.py --client-id "$YT_CLIENT_ID" --client-secret "$YT_CLIENT_SECRET"

# Cloud VM / headless:
python3 <skill-dir>/scripts/yt_oauth.py --manual --client-id "$YT_CLIENT_ID" --client-secret "$YT_CLIENT_SECRET"
```
For full Google Cloud setup and troubleshooting, see [`references/OAUTH_SETUP.md`](./references/OAUTH_SETUP.md).

## Commands
```bash
PY=~/.venvs/video-pipeline/bin/python
CLI=<skill-dir>/scripts/yt_studio.py

# Inspect channel stats and latest uploads (pass --channel <name> for multi-channel setups)
$PY $CLI status --limit 10
$PY $CLI --channel tech status --limit 10

# Preview metadata + schedule payload without modifying YouTube
$PY $CLI apply <VIDEO_ID> ./publish.md --next-slot --dry-run

# Apply Title, Description + Chapters, Tags, Category, Language,
# AI Disclosure, Made for Kids, and next daily UTC slot (--slot-hour-utc defaults to 23)
$PY $CLI apply <VIDEO_ID> ./publish.md --next-slot

# Optional custom timestamp or single thumbnail upload
$PY $CLI apply <VIDEO_ID> ./publish.md --schedule 2026-12-09T23:00:00Z
$PY $CLI apply <VIDEO_ID> ./publish.md --keep-privacy --thumbnail path/to/thumb.jpg

# Pull YouTube Analytics API report by video
$PY $CLI analytics --start 2026-11-20 --end 2026-12-07
```

## Studio-Only Manual Items (Not Supported by YouTube Data API v3)
- **End Screen:** Configure or import from a previous video directly in YouTube Studio.
- **Thumbnail A/B Testing ("Test & Compare"):** Upload thumbnail variants in YouTube Studio if running an A/B test; single-thumbnail uploads work via `--thumbnail`.