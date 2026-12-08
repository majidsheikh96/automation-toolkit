---
name: fazita
description: Generate AI video clips (Gemini Omni Flash 1.2) via Fazita Streamable HTTP MCP (fazita.com/api/mcp) using FAZITA_API_KEY.
---
# Fazita Video Clips (`fazita`)

Drives `https://fazita.com/api/mcp` via [`scripts/fazita_client.py`](./scripts/fazita_client.py).

## Prerequisites & Notes
- Requires `FAZITA_API_KEY` in environment. If missing, emit `<credential-card kind="http_secret" label="Fazita MCP API Key" allowed-hosts="fazita.com" env-var="FAZITA_API_KEY" reason="Generate Gemini Omni Flash 1.2 video clips on Fazita"></credential-card>`.
- **Credits first:** Always check `get_usage` and `list_models` before queuing takes.
- **Omni Flash 1.2 pricing & QC:** `omni-1.2-flash` at `16:9`, `1080p`, `10` sec costs 20 credits (vs. `15` sec at 200 credits). Trim clean windows and visually inspect using the `video-pipeline` skill (`clipcut.py` & `qc/clipsheet.sh`).

## Commands
```bash
PY=~/.venvs/video-pipeline/bin/python
CLI=<skill-dir>/scripts/fazita_client.py

$PY $CLI tools
$PY $CLI call get_usage '{}'
$PY $CLI call list_models '{}'
$PY $CLI call create_take '{"model":"omni-1.2-flash","prompt":"...","ratio":"16:9","quality":"1080p","duration_sec":10}'
$PY $CLI call get_takes '{"ids":["<TAKE_ID>"]}'
$PY $CLI download "<READY_URL>" ./visuals/clips/takes/A-1.mp4
```