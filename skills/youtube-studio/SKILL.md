---
name: youtube-studio
description: Manage YouTube uploads, metadata, chapters, AI disclosures, scheduled publishing, thumbnails, and analytics via YouTube Data API v3 and Analytics API (yt_studio.py).
---
# YouTube Studio Automation (`youtube-studio`)

Automates YouTube Data API v3 (`youtube.force-ssl`) and YouTube Analytics API (`yt-analytics.readonly`) workflows via [`scripts/yt_studio.py`](./scripts/yt_studio.py).

## Prerequisite Environment Variables (Raw Secrets)
Google OAuth2 `POST /token` requires all three values in the request body (not proxy headers):
- `YT_CLIENT_ID`
- `YT_CLIENT_SECRET`
- `YT_REFRESH_TOKEN`

If any are missing, emit `raw_secret` credential cards (`YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`) and never print secrets or tokens.

## Commands
```bash
PY=~/.venvs/video-pipeline/bin/python
CLI=<skill-dir>/scripts/yt_studio.py

# Inspect channel stats and latest uploads
$PY $CLI status --limit 10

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