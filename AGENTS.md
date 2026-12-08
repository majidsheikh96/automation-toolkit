# Automation Toolkit — Agent Setup Instructions

When a user asks you to clone, install, or set up this repository (on a local machine **or** in a cloud agent / VM), follow this exact 3-step workflow:

## 1. Ask Upfront (Skills, Scope & YouTube Channel Name)
Do **not** blindly install all skills without asking. Run `bash setup.sh --list` (or use the table below) and ask the user:
1. **Which skills** they want to install (`all` or a specific subset).
2. **Install scope** (default: global across `~/.gemini/config/skills`, `~/.agents/skills`, and `~/.claude/skills`; or workspace-only with `--workspace <project-dir>`).
3. **If `youtube-studio` (or `all`) is selected:** Ask **which YouTube channel / alias** this project is for (e.g., `tech`, `history`, etc., or default single-channel). Normalize the channel alias to uppercase with underscores so the refresh token env var is named `YT_REFRESH_TOKEN_<CHANNEL>` (e.g., `YT_REFRESH_TOKEN_TECH`), or `YT_REFRESH_TOKEN` if single-channel/default.

| Skill | Purpose | Required Env Vars |
| :--- | :--- | :--- |
| `ai33-audio` | OpenSpeaker Suno instrumental music & ElevenLabs v3 SFX | `AI33_API_KEY` *(optional: `GROQ_API_KEY`)* |
| `elevenchimetts-tts` | ElevenChime TTS + 0-credit Music/SFX/Image Studio (Python stdlib only) | `ELEVENCHIMETTS_API_KEY` |
| `fazita` | Fazita MCP AI video clip generation (Omni Flash 1.2) | `FAZITA_API_KEY` |
| `groq-whisper` | Groq Whisper word timings, inserted-word & music vocal checks | `GROQ_API_KEY` |
| `hyperframes` | HyperFrames HTML-to-video creation, render contract & frame presets (requires Node.js) | *None* |
| `hyperframes-cli` | HyperFrames CLI reference (scaffold, preview, render, check, cloud) | *None* |
| `hyperframes-registry` | HyperFrames 450+ blocks & components registry (transitions, overlays, charts, 3D) | *None* |
| `stills-tool` | Stills Tool JSON job generator, prompt chunker & zip ingest | Optional: `STILLS_PROJECT`, `STILLS_WEBHOOK_URL`, `STILLS_ROOT_FOLDER_ID` |
| `video-pipeline` | Local FFmpeg/OpenCV VO, segmentation, Ken Burns, render, thumbnails & QC | *None* |
| `youtube-studio` | YouTube Data API v3 + Analytics API metadata, scheduling & reports | `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN` *(or `YT_REFRESH_TOKEN_<CHANNEL>`)* |

## 2. Complete Clone & Selective Setup First
Finish cloning the repo (if not already cloned) and run `setup.sh` completely **before** asking the user to configure API keys:
```bash
# Selected subset:
bash setup.sh --skills <comma-separated-skills>

# Selected subset with a named YouTube channel alias:
bash setup.sh --skills youtube-studio,video-pipeline --yt-channel <channel-alias>

# Or all skills:
bash setup.sh --all [--yt-channel <channel-alias>]

# Optional workspace-scoped install:
bash setup.sh --skills <comma-separated-skills> --workspace /path/to/project
```

`setup.sh` automatically:
- Installs/checks `ffmpeg` and fonts only if selected skills need them (gracefully handles cloud VMs without `sudo`).
- Creates the Python venv (`~/.venvs/video-pipeline`) only if selected skills require third-party packages.
- Syncs each self-contained skill (`SKILL.md`, `scripts/`, `references/`) into the target skills directories.
- Prints which environment variables are `SET` vs. `MISSING` for **only** the installed skills (using `YT_REFRESH_TOKEN_<CHANNEL>` when `--yt-channel` is passed).

## 3. Prompt User to Configure Missing Keys (After Setup Completes)
Once clone and `setup.sh` have completely finished, tell the user setup is complete and ask them to set up ONLY the `MISSING` keys reported by `setup.sh`:
- Share the exact website link where the user can get each missing key:
  - `ELEVENCHIMETTS_API_KEY`: https://elevenchimetts.com (Dashboard → API)
  - `FAZITA_API_KEY`: https://fazita.com (API / MCP settings)
  - `GROQ_API_KEY`: https://console.groq.com/keys
  - `AI33_API_KEY`: https://ai33.pro (API Dashboard)
  - `YT_CLIENT_ID` / `YT_CLIENT_SECRET`: https://console.cloud.google.com/apis/credentials (enable YouTube Data API v3 + YouTube Analytics API)
  - `YT_REFRESH_TOKEN` *(or `YT_REFRESH_TOKEN_<CHANNEL>` matching the channel alias from Step 1)*: If the user already has `YT_CLIENT_ID` and `YT_CLIENT_SECRET`, offer both options to generate the channel-specific refresh token:
    - **Google OAuth 2.0 Playground (browser):** https://developers.google.com/oauthplayground/ (add `https://developers.google.com/oauthplayground` as an Authorized redirect URI, enable "Use your own OAuth credentials" in gear icon ⚙, authorize scopes `https://www.googleapis.com/auth/youtube.force-ssl https://www.googleapis.com/auth/yt-analytics.readonly`, select the target YouTube channel / Brand Account, exchange code for `refresh_token`, and save it as `YT_REFRESH_TOKEN_<CHANNEL>`).
    - **CLI script:** `python3 skills/youtube-studio/scripts/yt_oauth.py --channel <channel-alias>` (or add `--manual` on a cloud VM) — full guide in `skills/youtube-studio/references/OAUTH_SETUP.md`.
  - `STILLS_WEBHOOK_URL` / `STILLS_ROOT_FOLDER_ID` *(optional)*: https://script.google.com and https://drive.google.com
- **Cloud Agents / VMs:** Prompt the user to provide/attach only those missing secrets in their secret vault (or credential cards as documented in each skill's `SKILL.md`), or write them into `~/.env` if the user prefers.
- **Local Machines:** Copy `.env.example` to `.env` (or `~/.env`) and populate only the keys needed for the selected skills (plus `YT_CHANNEL=<channel-alias>` if using a named YouTube channel).
- **Security:** Never print, log, or commit real API keys or OAuth tokens.
