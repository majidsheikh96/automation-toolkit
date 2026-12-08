---
name: groq-whisper
description: Extract word-level voiceover timestamps, detect TTS-inserted words against script.md, and verify music tracks have zero vocals via Groq Whisper API.
---
# Groq Whisper (`groq-whisper`)

Runs `whisper-large-v3-turbo` via `https://api.groq.com/openai/v1/audio/transcriptions` using [`scripts/groq_whisper.py`](./scripts/groq_whisper.py) (auto-chunks 30+ min audio into 10-min segments under Groq's 25 MB limit).

## Prerequisite
- Requires `GROQ_API_KEY` in environment. If missing, emit `<credential-card kind="http_secret" label="Groq API Key" allowed-hosts="api.groq.com" env-var="GROQ_API_KEY" reason="Word-level voiceover timestamps and music vocal checks with Groq Whisper"></credential-card>`.

## Commands
```bash
PY=~/.venvs/video-pipeline/bin/python
CLI=<skill-dir>/scripts/groq_whisper.py

# 1. Extract word timings -> voiceover/words.json
$PY $CLI transcribe ./voiceover/voiceover-full.wav \
  --out ./voiceover/words.json

# 2. Check for TTS-inserted words vs script.md (silence inserted spans with build_voiceover.py --mute)
$PY $CLI check-inserted \
  ./voiceover/words.json \
  ./script.md

# 3. Verify a music track contains zero human/AI vocals
$PY $CLI check-music ./music/track.m4a
```