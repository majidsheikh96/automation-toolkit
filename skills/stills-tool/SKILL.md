---
name: stills-tool
description: Build validated JSON job payloads for a JSON-based Stills Tool with optional Google Apps Script Drive auto-upload, and ingest completed stills into the pipeline.
---
# Stills Tool (`stills-tool`)

Builds and validates JSON job payloads for batch image/stills generation with optional Google Apps Script Drive auto-upload, and ingests completed stills into a project folder.

## Configuration (Environment Variables or CLI Flags)
Configure defaults via environment variables (or pass directly to `stills_job.py` flags):
- `STILLS_PROJECT`: Project identifier (default: `default`)
- `STILLS_WEBHOOK_URL`: Google Apps Script webhook URL for Drive auto-upload
- `STILLS_ROOT_FOLDER_ID`: Target Google Drive root folder ID

## Canonical JSON Job Schema
Every job matches this schema ([`scripts/stills_job.py`](./scripts/stills_job.py)):
```json
{
  "project": "<project-name>",
  "jobName": "<job-name>",
  "aspectRatio": "16:9",
  "parallel": 8,
  "alwaysOn": "<global style rules + setting>",
  "drive": {
    "webhookUrl": "<STILLS_WEBHOOK_URL>",
    "rootFolderId": "<STILLS_ROOT_FOLDER_ID>",
    "subfolder": "<project-slug>/visuals/<stills|stills-r2|thumbnails>",
    "overwrite": true,
    "autoUpload": true,
    "skipExisting": false
  },
  "items": [
    {
      "id": "S001",
      "prompt": "..."
    }
  ]
}
```

## CLI Generator ([`scripts/stills_job.py`](./scripts/stills_job.py))
Reads `ID | prompt text` files (auto-ignoring blank lines and `CLIP-` lines) and validates uniqueness and schema:
```bash
PY=~/.venvs/video-pipeline/bin/python
SCRIPTS=<skill-dir>/scripts

$PY $SCRIPTS/stills_job.py \
  --project "my-project" \
  --job-name "001-project-stills" \
  --subfolder "001-project/visuals/stills" \
  --webhook-url "$STILLS_WEBHOOK_URL" \
  --root-folder-id "$STILLS_ROOT_FOLDER_ID" \
  --always-on ./edit/always-on-rule.txt \
  --prompts ./edit/prompts.txt \
  --out ./edit/stills-job.json
```

## Prompt Chunking & Ingesting Completed Stills
- Split prompts into ~5,200-char chunks with [`scripts/chunks.py`](./scripts/chunks.py): `$PY $SCRIPTS/chunks.py ./project-dir ./chunks-out`
- Ingest downloaded `.zip` archives into `1920x1080` `.jpg` stills and `.png` thumbnails with [`scripts/ingest.py`](./scripts/ingest.py): `$PY $SCRIPTS/ingest.py ./stills.zip ./project-dir`
- For visual QC contact sheets, use the `video-pipeline` skill (`qc/stillsheets.py`).