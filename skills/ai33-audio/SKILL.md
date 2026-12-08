---
name: ai33-audio
description: Generate instrumental Suno music tracks and ElevenLabs v3 sound effects via OpenSpeaker (api.ai33.pro) using AI33_API_KEY.
---
# OpenSpeaker Music & SFX (`ai33-audio`)

Drives `https://api.ai33.pro` via [`scripts/ai33_audio.py`](./scripts/ai33_audio.py) using the `xi-api-key` header (never `Authorization: Bearer`).

## Prerequisites & Rules
- Requires `AI33_API_KEY` in environment (raw env key, never printed). If missing, emit:
  `<credential-card kind="raw_secret" label="OpenSpeaker (api.ai33.pro) API Key" env-var="AI33_API_KEY" reason="OpenSpeaker requires the xi-api-key header (no Bearer prefix) to check credits and generate Suno instrumental music and ElevenLabs v3 sound effects"></credential-card>`
- **Instrumental check:** Keep `make_instrumental: true` (default in `ai33_audio.py music` unless `--with-vocals` is passed) and optionally pass `--whisper-check` (via `groq_whisper.py check-music`) to verify zero vocals entered a background track.
- **SFX credit cost:** Auto duration = 300 credits; fixed `--duration` = 60 credits/sec (min 60 credits). Uses `eleven_text_to_sound_v3` by default.

## Commands
```bash
PY=~/.venvs/video-pipeline/bin/python
CLI=<skill-dir>/scripts/ai33_audio.py

# Health & credits check (0 credits)
$PY $CLI health
$PY $CLI credits
$PY $CLI tasks --type suno_music --limit 10

# Generate instrumental music (Suno simple mode, m4a output, auto Whisper vocal check)
$PY $CLI music \
  --prompt "Calm ambient documentary score, warm acoustic piano and soft strings, steady slow tempo" \
  --out-dir ./music \
  --prefix 01-calm-ambient \
  --format m4a \
  --whisper-check

# Generate sound effect (ElevenLabs v3 SFX)
$PY $CLI sfx \
  --text "Heavy rain falling on stone street beside calm water" \
  --duration 5 \
  --out ./sfx/rain.wav
```