# Setting up this skill for another person or AI agent

What it is: one skill folder with `SKILL.md` (instructions), `scripts/elevenchimetts_tts.py` (voice), `scripts/chime_studio.py` (music, sound effects, images), and `references/SETUP.md`. Python 3 standard library only: nothing to install.

1. Copy this folder into the agent's skills folder and keep the folder name `elevenchimetts-tts`:
   - Antigravity: `~/.gemini/config/skills/elevenchimetts-tts/` (or `<project>/.agents/skills/elevenchimetts-tts/`)
   - Claude Code / Claude desktop app: `~/.claude/skills/elevenchimetts-tts/`
   - Codex, Gemini CLI, Cursor and other agents: `~/.agents/skills/elevenchimetts-tts/`
2. Add your API key (elevenchimetts.com dashboard; Starter plan or higher): set `ELEVENCHIMETTS_API_KEY` in your environment / cloud secret vault, or put `ELEVENCHIMETTS_API_KEY=<key>` in `.env` inside this skill folder or `~/.env`. Never commit `.env`.
3. Test (0 credits): `python3 scripts/elevenchimetts_tts.py library --provider elevenlabs_v4 --lang en-us --per 3`
   It prints 3 voices. "ELEVENCHIMETTS_API_KEY not found" means step 2 is missing.

Make a clean zip to share (leaves out `.env` and cache files):
`cd ~/.claude/skills && zip -r ~/Desktop/elevenchimetts-skill.zip elevenchimetts-tts -x "*/.env" "*/__pycache__/*" "*.DS_Store"`
