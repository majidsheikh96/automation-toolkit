# Automation Toolkit (`automation-toolkit`)

Channel-agnostic, portable library of self-contained **Agent Skills** following the standard Antigravity / Agent Skills structure (`SKILL.md` + `scripts/` + `references/`). Designed for both **local machines (macOS/Linux)** and **cloud agents / VMs**.

## Repository Layout

```text
automation-toolkit/
├── AGENTS.md                  # Agent onboarding instructions (ask skills -> selective install -> .env)
├── README.md
├── .gitignore
├── .env.example               # Template for API keys / OAuth & optional tool env vars
├── requirements.txt           # Python venv packages (numpy, opencv-python-headless, Pillow, requests)
├── setup.sh                   # Selective installer for local & cloud environments
└── skills/
    ├── ai33-audio/
    │   ├── SKILL.md
    │   └── scripts/ai33_audio.py
    ├── elevenchimetts-tts/
    │   ├── SKILL.md
    │   ├── references/SETUP.md
    │   └── scripts/{elevenchimetts_tts.py, chime_studio.py}
    ├── fazita/
    │   ├── SKILL.md
    │   └── scripts/fazita_client.py
    ├── groq-whisper/
    │   ├── SKILL.md
    │   └── scripts/groq_whisper.py
    ├── hyperframes/
    │   ├── SKILL.md
    │   ├── assets/frame-presets/
    │   ├── references/
    │   └── scripts/
    ├── hyperframes-cli/
    │   ├── SKILL.md
    │   └── references/
    ├── hyperframes-registry/
    │   ├── SKILL.md
    │   ├── examples/
    │   └── references/
    ├── stills-tool/
    │   ├── SKILL.md
    │   └── scripts/{stills_job.py, chunks.py, ingest.py}
    ├── video-pipeline/
    │   ├── SKILL.md
    │   └── scripts/{build_voiceover.py, segment.py, clipcut.py, kb.py, render.py, segremap.py, thumbmake.py, qc/*}
    └── youtube-studio/
        ├── SKILL.md
        ├── references/OAUTH_SETUP.md
        └── scripts/{yt_studio.py, yt_oauth.py}
```

## Setup (Local or Cloud Agent)

### With an AI Agent
Tell your agent: *"Clone https://github.com/majidsheikh96/automation-toolkit.git and set it up."*  
The agent reads [AGENTS.md](./AGENTS.md), asks **which skills** you want to install (and which **YouTube channel alias** this project is for, if `youtube-studio` is selected), completes cloning and running `setup.sh`, and then prompts you to configure only the missing `.env` / secret vault keys (including `YT_REFRESH_TOKEN_<CHANNEL>`).

### Manual CLI Usage
```bash
# List available skills and their required env vars
bash setup.sh --list

# Install specific skills only
bash setup.sh --skills fazita,groq-whisper,video-pipeline

# Install with a named YouTube channel alias (checks YT_REFRESH_TOKEN_TECH)
bash setup.sh --skills youtube-studio,video-pipeline --yt-channel tech

# Install all skills
bash setup.sh --all

# Install into a specific project workspace instead of global skill dirs
bash setup.sh --skills elevenchimetts-tts --workspace /path/to/project
```

Global install syncs selected skills into:
- `~/.gemini/config/skills/` (Antigravity)
- `~/.agents/skills/` (Codex / Gemini CLI / Cursor)
- `~/.claude/skills/` (Claude Code)

## Where to Get API Keys & Credentials

You only need to configure credentials for the skills you choose to install. Copy `.env.example` to `.env` (or add them to your cloud agent's secret vault). **Never commit `.env` or OAuth token JSON files to Git.**

| Skill | Env Var(s) | Where to Get It | Notes |
| :--- | :--- | :--- | :--- |
| `elevenchimetts-tts` | `ELEVENCHIMETTS_API_KEY` | https://elevenchimetts.com *(Dashboard → API)* | Starter plan or higher for API access; Music/SFX/Image Studio is 0 credits |
| `fazita` | `FAZITA_API_KEY` | https://fazita.com *(API / MCP settings)* | Streamable HTTP MCP endpoint: `https://fazita.com/api/mcp` |
| `groq-whisper` | `GROQ_API_KEY` | https://console.groq.com/keys | Free tier available; used for `whisper-large-v3-turbo` |
| `ai33-audio` | `AI33_API_KEY` | https://ai33.pro *(API Dashboard)* | OpenSpeaker (`https://api.ai33.pro`); optional `GROQ_API_KEY` for `--whisper-check` |
| `youtube-studio` | `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN` | [Google Cloud Credentials](https://console.cloud.google.com/apis/credentials) + [YouTube Data API v3](https://console.cloud.google.com/apis/library/youtube.googleapis.com) + [YouTube Analytics API](https://console.cloud.google.com/apis/library/youtubeanalytics.googleapis.com) | See **YouTube Refresh Token** section below |
| `stills-tool` | `STILLS_PROJECT`, `STILLS_WEBHOOK_URL`, `STILLS_ROOT_FOLDER_ID` *(optional)* | [Google Apps Script](https://script.google.com) & [Google Drive](https://drive.google.com) | Folder ID is the string after `/folders/` in your Drive URL |
| `video-pipeline` | *None* | — | Local FFmpeg + Python venv only |
| `hyperframes` / `-cli` / `-registry` | *None* | [Node.js](https://nodejs.org) | Uses `npx hyperframes` (requires Node.js) |

### Generating `YT_REFRESH_TOKEN` for Any YouTube Channel

You can reuse the **same** `YT_CLIENT_ID` and `YT_CLIENT_SECRET` across multiple channels and generate a separate `YT_REFRESH_TOKEN` per channel using either **Google OAuth 2.0 Playground** (browser-only, zero scripts) or the bundled `yt_oauth.py` script.

#### Option 1: Google OAuth 2.0 Playground (Browser — No Script Needed)
1. In [Google Cloud Credentials](https://console.cloud.google.com/apis/credentials), add `https://developers.google.com/oauthplayground` to **Authorized redirect URIs** of your Web OAuth Client.
2. Open **Google OAuth 2.0 Playground**: https://developers.google.com/oauthplayground/
3. Click the **Settings gear (⚙)** (top-right) → check **Use your own OAuth credentials** → enter your `YT_CLIENT_ID` and `YT_CLIENT_SECRET`.
4. In **Step 1**, paste these scopes and click **Authorize APIs** (select the target YouTube channel / Brand Account):
   ```text
   https://www.googleapis.com/auth/youtube.force-ssl https://www.googleapis.com/auth/yt-analytics.readonly
   ```
5. In **Step 2**, click **Exchange authorization code for tokens** and copy **`refresh_token`** → save as `YT_REFRESH_TOKEN`.

#### Option 2: Bundled CLI Script ([`yt_oauth.py`](./skills/youtube-studio/scripts/yt_oauth.py))
```bash
# Local machine (auto-opens browser & captures redirect on http://localhost:8085):
python3 skills/youtube-studio/scripts/yt_oauth.py \
  --client-id "YOUR_CLIENT_ID" \
  --client-secret "YOUR_CLIENT_SECRET"

# Cloud VM / headless server (prints URL, you paste back the redirected URL or code):
python3 skills/youtube-studio/scripts/yt_oauth.py --manual \
  --client-id "YOUR_CLIENT_ID" \
  --client-secret "YOUR_CLIENT_SECRET"
# Multi-channel: pass --channel <alias> to print YT_REFRESH_TOKEN_<ALIAS> and target it later:
python3 skills/youtube-studio/scripts/yt_oauth.py --channel tech
python3 skills/youtube-studio/scripts/yt_studio.py --channel tech status
```

For full Google Cloud Console setup, multi-channel naming, and troubleshooting (e.g., publishing the app so tokens don't expire after 7 days), see [`skills/youtube-studio/references/OAUTH_SETUP.md`](./skills/youtube-studio/references/OAUTH_SETUP.md).
