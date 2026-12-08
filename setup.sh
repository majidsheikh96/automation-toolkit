#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="${AUTOMATION_TOOLKIT_VENV:-$HOME/.venvs/video-pipeline}"

ALL_SKILLS=(
  ai33-audio
  elevenchimetts-tts
  fazita
  groq-whisper
  hyperframes
  hyperframes-cli
  hyperframes-registry
  stills-tool
  video-pipeline
  youtube-studio
)

skill_info() {
  case "$1" in
    ai33-audio)           echo "OpenSpeaker Suno instrumental music & ElevenLabs v3 SFX | Env: AI33_API_KEY (optional: GROQ_API_KEY)" ;;
    elevenchimetts-tts)   echo "ElevenChime TTS + 0-credit Music/SFX/Image Studio (stdlib only) | Env: ELEVENCHIMETTS_API_KEY" ;;
    fazita)               echo "Fazita MCP AI video clip generation (Omni Flash 1.2) | Env: FAZITA_API_KEY" ;;
    groq-whisper)         echo "Groq Whisper word timings, inserted-word & vocal checks | Env: GROQ_API_KEY" ;;
    hyperframes)          echo "HyperFrames HTML-to-video creation, motion, captions & render contract (Node.js) | Env: none" ;;
    hyperframes-cli)      echo "HyperFrames CLI reference (scaffold, preview, render, check, cloud) | Env: none" ;;
    hyperframes-registry) echo "HyperFrames 450+ blocks & components registry (transitions, overlays, charts, 3D) | Env: none" ;;
    stills-tool)          echo "Stills Tool JSON job generator, prompt chunker & zip ingest | Env: STILLS_PROJECT, STILLS_WEBHOOK_URL, STILLS_ROOT_FOLDER_ID (optional)" ;;
    video-pipeline)       echo "Local FFmpeg/OpenCV VO, segmentation, Ken Burns, render, thumbnails & QC | Env: none" ;;
    youtube-studio)       echo "YouTube Data API v3 + Analytics API metadata, scheduling & reports | Env: YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN" ;;
    *)                    echo "" ;;
  esac
}

skill_env_vars() {
  case "$1" in
    ai33-audio)           echo "AI33_API_KEY" ;;
    elevenchimetts-tts)   echo "ELEVENCHIMETTS_API_KEY" ;;
    fazita)               echo "FAZITA_API_KEY" ;;
    groq-whisper)         echo "GROQ_API_KEY" ;;
    hyperframes*)         echo "" ;;
    stills-tool)          echo "STILLS_PROJECT STILLS_WEBHOOK_URL STILLS_ROOT_FOLDER_ID" ;;
    video-pipeline)       echo "" ;;
    youtube-studio)
      if [ -n "$YT_CHANNEL_ARG" ]; then
        NORM_CH="$(echo "$YT_CHANNEL_ARG" | tr '[:lower:]' '[:upper:]' | sed -E 's/[^A-Z0-9]+/_/g; s/^_+//; s/_+$//')"
        echo "YT_CLIENT_ID YT_CLIENT_SECRET YT_REFRESH_TOKEN_${NORM_CH}"
      else
        echo "YT_CLIENT_ID YT_CLIENT_SECRET YT_REFRESH_TOKEN"
      fi
      ;;
    *)                    echo "" ;;
  esac
}

skill_needs_node() {
  case "$1" in
    hyperframes|hyperframes-cli|hyperframes-registry) return 0 ;;
    *) return 1 ;;
  esac
}

skill_needs_venv() {
  case "$1" in
    ai33-audio|fazita|groq-whisper|video-pipeline|youtube-studio) return 0 ;;
    *) return 1 ;;
  esac
}

skill_needs_ffmpeg() {
  case "$1" in
    ai33-audio|groq-whisper|stills-tool|video-pipeline) return 0 ;;
    *) return 1 ;;
  esac
}

print_list() {
  echo "Available skills in automation-toolkit:"
  for s in "${ALL_SKILLS[@]}"; do
    printf "  %-20s %s\n" "$s" "$(skill_info "$s")"
  done
}

usage() {
  cat <<'EOF'
Usage: bash setup.sh [OPTIONS]

Options:
  --list                 List all available skills and their required env vars
  --all                  Install all skills
  --skills <a,b,c>       Install only the specified comma-separated skills
  --workspace <dir>      Install into <dir>/.agents/skills instead of global dirs
  --yt-channel <alias>   Check YT_REFRESH_TOKEN_<ALIAS> for youtube-studio
  --skip-system          Skip system package checks (ffmpeg / fonts)
  -h, --help             Show this help message

Examples:
  bash setup.sh --list
  bash setup.sh --skills fazita,groq-whisper,video-pipeline
  bash setup.sh --all
  bash setup.sh --skills elevenchimetts-tts --workspace /path/to/project
EOF
}

SELECT_ALL=0
SKILLS_ARG=""
WORKSPACE_DIR=""
YT_CHANNEL_ARG="${YT_CHANNEL:-}"
SKIP_SYSTEM=0

while [ $# -gt 0 ]; do
  case "$1" in
    --list)        print_list; exit 0 ;;
    --all)         SELECT_ALL=1; shift ;;
    --skills)      SKILLS_ARG="${2:-}"; shift 2 ;;
    --workspace)   WORKSPACE_DIR="${2:-}"; shift 2 ;;
    --yt-channel)  YT_CHANNEL_ARG="${2:-}"; shift 2 ;;
    --skip-system) SKIP_SYSTEM=1; shift ;;
    -h|--help)     usage; exit 0 ;;
    *)             echo "ERROR: Unknown option: $1" >&2; usage; exit 1 ;;
  esac
done

SELECTED=()
if [ "$SELECT_ALL" -eq 1 ]; then
  SELECTED=("${ALL_SKILLS[@]}")
elif [ -n "$SKILLS_ARG" ]; then
  IFS=',' read -r -a RAW_SKILLS <<< "$SKILLS_ARG"
  for s in "${RAW_SKILLS[@]}"; do
    s="$(echo "$s" | xargs)"
    [ -z "$s" ] && continue
    if [ ! -d "$REPO_DIR/skills/$s" ]; then
      echo "ERROR: Unknown skill '$s'." >&2
      print_list >&2
      exit 1
    fi
    SELECTED+=("$s")
  done
elif [ -t 0 ]; then
  print_list
  echo ""
  read -r -p "Enter comma-separated skill names to install (or 'all'): " REPLY_SKILLS
  REPLY_SKILLS="$(echo "$REPLY_SKILLS" | xargs)"
  if [ "$REPLY_SKILLS" = "all" ] || [ "$REPLY_SKILLS" = "ALL" ]; then
    SELECTED=("${ALL_SKILLS[@]}")
  else
    IFS=',' read -r -a RAW_SKILLS <<< "$REPLY_SKILLS"
    for s in "${RAW_SKILLS[@]}"; do
      s="$(echo "$s" | xargs)"
      [ -z "$s" ] && continue
      if [ ! -d "$REPO_DIR/skills/$s" ]; then
        echo "ERROR: Unknown skill '$s'." >&2
        exit 1
      fi
      SELECTED+=("$s")
    done
  fi
else
  echo "No skills specified in non-interactive mode. Pass --skills <a,b> or --all."
  echo ""
  print_list
  exit 1
fi

if [ "${#SELECTED[@]}" -eq 0 ]; then
  echo "No skills selected. Exiting."
  exit 0
fi

NEED_VENV=0
NEED_FFMPEG=0
NEED_NODE=0
for s in "${SELECTED[@]}"; do
  skill_needs_venv "$s" && NEED_VENV=1 || true
  skill_needs_ffmpeg "$s" && NEED_FFMPEG=1 || true
  skill_needs_node "$s" && NEED_NODE=1 || true
done

export DEBIAN_FRONTEND=noninteractive
OS_NAME="$(uname -s)"

# 1. System dependencies (only if selected skills need FFmpeg / fonts)
if [ "$SKIP_SYSTEM" -eq 0 ] && [ "$NEED_FFMPEG" -eq 1 ]; then
  if [ "$OS_NAME" = "Linux" ] && command -v apt-get >/dev/null 2>&1; then
    if ! command -v ffmpeg >/dev/null 2>&1 || \
       [ ! -f /usr/share/fonts/truetype/roboto/unhinted/RobotoTTF/Roboto-Black.ttf ] || \
       [ ! -f /usr/share/fonts/truetype/croscore/Arimo-Regular.ttf ]; then
      if [ "$(id -u)" -eq 0 ]; then
        apt-get update -y && apt-get install -y ffmpeg fonts-croscore fonts-dejavu-extra fonts-liberation2 fonts-inter fonts-montserrat fonts-roboto-unhinted
      elif command -v sudo >/dev/null 2>&1 && sudo -n true 2>/dev/null; then
        sudo apt-get update -y && sudo apt-get install -y ffmpeg fonts-croscore fonts-dejavu-extra fonts-liberation2 fonts-inter fonts-montserrat fonts-roboto-unhinted
      else
        echo "NOTE: ffmpeg/fonts missing and passwordless sudo unavailable. Install manually if needed."
      fi
    fi
  elif [ "$OS_NAME" = "Darwin" ]; then
    if ! command -v ffmpeg >/dev/null 2>&1; then
      echo "NOTE: ffmpeg not found on macOS. Install via: brew install ffmpeg"
    fi
  fi
fi

# 2. Python virtualenv (only if selected skills need third-party packages)
if [ "$NEED_VENV" -eq 1 ]; then
  if [ ! -x "$VENV_DIR/bin/python" ]; then
    mkdir -p "$(dirname "$VENV_DIR")"
    python3 -m venv "$VENV_DIR"
  fi
  if ! "$VENV_DIR/bin/python" -c "import numpy, cv2, PIL, requests" >/dev/null 2>&1; then
    "$VENV_DIR/bin/pip" install --no-input --quiet -r "$REPO_DIR/requirements.txt"
  fi
fi

# 3. Sync selected skills
sync_dir_clean() {
  local src="$1" dst="$2"
  mkdir -p "$dst"
  if command -v rsync >/dev/null 2>&1; then
    rsync -a --exclude '__pycache__' --exclude '*.pyc' --exclude '.env' --exclude '.DS_Store' "$src/" "$dst/"
  else
    python3 -c '
import os, shutil, sys
src, dst = sys.argv[1], sys.argv[2]
for root, dirs, files in os.walk(src):
    dirs[:] = [d for d in dirs if d != "__pycache__"]
    rel = os.path.relpath(root, src)
    td = os.path.join(dst, rel) if rel != "." else dst
    os.makedirs(td, exist_ok=True)
    for fn in files:
        if fn in (".env", ".DS_Store") or fn.endswith(".pyc"):
            continue
        shutil.copy2(os.path.join(root, fn), os.path.join(td, fn))
' "$src" "$dst"
  fi
}

if [ -n "$WORKSPACE_DIR" ]; then
  TARGET_ROOTS=("$WORKSPACE_DIR/.agents/skills")
else
  TARGET_ROOTS=(
    "$HOME/.gemini/config/skills"
    "$HOME/.agents/skills"
    "$HOME/.claude/skills"
  )
fi

for s in "${SELECTED[@]}"; do
  skill_dir="$REPO_DIR/skills/$s"
  for target_root in "${TARGET_ROOTS[@]}"; do
    sync_dir_clean "$skill_dir" "$target_root/$s"
    chmod +x "$target_root/$s/scripts/"*.py "$target_root/$s/scripts/qc/"*.sh 2>/dev/null || true
  done
done

# 4. Sanity check & env var status for selected skills only (values never printed)
echo "=== Automation Toolkit Setup Complete ==="
echo "Installed skills: ${SELECTED[*]}"
echo "Targets: ${TARGET_ROOTS[*]}"
if [ "$NEED_VENV" -eq 1 ]; then
  "$VENV_DIR/bin/python" -c "import numpy, cv2, PIL, requests; print('Python venv OK: numpy', numpy.__version__, '| cv2', cv2.__version__, '| PIL', PIL.__version__)"
fi
if [ "$NEED_FFMPEG" -eq 1 ] && command -v ffmpeg >/dev/null 2>&1; then
  ffmpeg -version | head -n 1 || true
fi
if [ "$NEED_NODE" -eq 1 ]; then
  if command -v node >/dev/null 2>&1; then
    echo "Node.js OK: $(node -v)"
  else
    echo "NOTE: Node.js not found. HyperFrames skills require Node.js (https://nodejs.org)."
  fi
fi

# Collect unique env vars needed for selected skills
REQ_KEYS=()
for s in "${SELECTED[@]}"; do
  for k in $(skill_env_vars "$s"); do
    FOUND=0
    for existing in "${REQ_KEYS[@]:-}"; do
      [ "$existing" = "$k" ] && FOUND=1 && break
    done
    [ "$FOUND" -eq 0 ] && REQ_KEYS+=("$k")
  done
done

if [ "${#REQ_KEYS[@]}" -gt 0 ]; then
  echo ""
  echo "Environment variables for installed skills (set missing ones in your cloud vault or .env):"
  for k in "${REQ_KEYS[@]}"; do
    if [ -n "${!k:-}" ]; then
      echo "  $k: SET"
    else
      echo "  $k: MISSING"
    fi
  done
fi
