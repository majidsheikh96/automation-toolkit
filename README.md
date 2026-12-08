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
        └── scripts/yt_studio.py
```

## Setup (Local or Cloud Agent)

### With an AI Agent
Clone this repository and tell your agent: *"Set up automation-toolkit."*  
The agent reads [AGENTS.md](./AGENTS.md), asks **which skills** you want to install, runs `setup.sh` for only those skills, and helps configure only the required `.env` / secret vault keys.

### Manual CLI Usage
```bash
# List available skills and their required env vars
bash setup.sh --list

# Install specific skills only
bash setup.sh --skills fazita,groq-whisper,video-pipeline

# Install all skills
bash setup.sh --all

# Install into a specific project workspace instead of global skill dirs
bash setup.sh --skills elevenchimetts-tts --workspace /path/to/project
```

Global install syncs selected skills into:
- `~/.gemini/config/skills/` (Antigravity)
- `~/.agents/skills/` (Codex / Gemini CLI / Cursor)
- `~/.claude/skills/` (Claude Code)

## Credentials (`.env` or Cloud Secret Vault)

See `.env.example` for variable names. You only need to configure the variables required by the skills you install. Never commit `.env` or OAuth token JSON files to Git.
