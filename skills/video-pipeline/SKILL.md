---
name: video-pipeline
description: >-
  Assemble, render, segment, thumbnail, and visually QC automated videos using
  local FFmpeg and OpenCV scripts. Use when building voiceovers, segmenting
  Whisper timings into shots, cutting video clips, applying smooth Ken Burns
  motion, rendering final 1080p videos, generating high-CTR thumbnails, or
  producing visual QC contact sheets.
---

# Video Pipeline (`video-pipeline`)

Local FFmpeg + OpenCV + Pillow production pipeline for assembling voiceovers, stills, AI video clips, background music, thumbnails, and visual QC sheets.

## Prerequisites
- **FFmpeg** on `PATH`
- **Python venv** (`~/.venvs/video-pipeline/bin/python` or any Python 3 environment with `numpy`, `opencv-python-headless`, `Pillow`)
- No API keys required.

## Scripts (`./scripts/`)

All scripts live in this skill's [`scripts/`](./scripts/) directory. Set:
```bash
PY=~/.venvs/video-pipeline/bin/python
SCRIPTS=<skill-dir>/scripts
```

### 1. Voiceover Assembly — [`build_voiceover.py`](./scripts/build_voiceover.py)
Concatenates voiceover takes into `voiceover/voiceover-full.wav` and optionally silences unwanted spans in-place (preserving total duration & timestamps):
```bash
$PY -I $SCRIPTS/build_voiceover.py ./project-dir [--mute 124.2-125.1,810.0-810.6]
```

### 2. Shot Segmentation — [`segment.py`](./scripts/segment.py)
Segments `voiceover/words.json` into timed 4–6s shots in `edit/shots.json` aligned to natural speech/punctuation boundaries:
```bash
$PY -I $SCRIPTS/segment.py ./project-dir [--min-dur 4.0 --target-dur 5.0 --max-dur 6.2]
```

### 3. Clip Trimming — [`clipcut.py`](./scripts/clipcut.py)
Cuts clean windows from raw takes defined in `edit/clipcuts.json` into `visuals/clips/`:
```bash
$PY -I $SCRIPTS/clipcut.py ./project-dir [LETTER ...]
```

### 4. Smooth Ken Burns & Video Render — [`render.py`](./scripts/render.py), [`kb.py`](./scripts/kb.py), [`segremap.py`](./scripts/segremap.py)
Assembles `final/<folder>-v1.mp4` (`1920x1080`, `30 fps`, float-precision Ken Burns via `kb.py`, sidechain-ducked music from `edit/music.json`, `-16 LUFS` loudness normalization, and end-screen tail):
```bash
# Full render (or test first 60s with --until 60)
$PY $SCRIPTS/render.py ./project-dir --jobs 6 --tail 12

# Incremental re-render when shots/stills change:
$PY -I $SCRIPTS/segremap.py ./project-dir save
# ... update prompts/stills ...
$PY -I $SCRIPTS/segremap.py ./project-dir apply S005,S009
$PY $SCRIPTS/render.py ./project-dir --jobs 6 --tail 12 --reuse
```

### 5. Thumbnail Overlay — [`thumbmake.py`](./scripts/thumbmake.py)
Generates a `1280x720` thumbnail with bold text, optional dashed border split, labels, and arrow:
```bash
$PY -I $SCRIPTS/thumbmake.py input.png output.jpg \
  --text "HEADLINE" --sub "SUBTEXT" --pos tl --color yellow
```

### 6. Visual QC Contact Sheets — [`scripts/qc/`](./scripts/qc/)
- **Stills grid (3×3):** `$PY -I $SCRIPTS/qc/stillsheets.py ./project-dir/visuals/stills ./project-dir/qc/stills ./project-dir`
- **Chapter-by-chapter sheets:** `$PY -I $SCRIPTS/qc/chaptersheets.py ./project-dir`
- **Clip frame grids + scene-cut detection:** `bash $SCRIPTS/qc/clipsheet.sh clip.mp4 ./qc/clip-A`
