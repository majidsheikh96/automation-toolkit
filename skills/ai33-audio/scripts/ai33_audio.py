#!/usr/bin/env python3
"""OpenSpeaker (https://api.ai33.pro) Music (Suno) & Sound Effects (ElevenLabs v3) client.
Reads AI33_API_KEY from environment (sent via xi-api-key header, never printed).

Usage:
  ~/.venvs/video-pipeline/bin/python pipeline/ai33_audio.py health
  ~/.venvs/video-pipeline/bin/python pipeline/ai33_audio.py credits
  ~/.venvs/video-pipeline/bin/python pipeline/ai33_audio.py tasks [--type suno_music]
  ~/.venvs/video-pipeline/bin/python pipeline/ai33_audio.py task <TASK_ID>
  ~/.venvs/video-pipeline/bin/python pipeline/ai33_audio.py music --prompt "Calm ambient piano and soft strings" --out-dir music --prefix 01-calm-ambient --whisper-check
  ~/.venvs/video-pipeline/bin/python pipeline/ai33_audio.py sfx --text "Heavy rain on cobblestone street" --duration 5 --out sfx/rain.wav
"""
import argparse
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import time
import requests

BASE = "https://api.ai33.pro"


def api_headers(json_ct=False):
    key = os.environ.get("AI33_API_KEY", "").strip()
    if not key:
        sys.exit("ERROR: AI33_API_KEY is not set.")
    h = {"xi-api-key": key}
    if json_ct:
        h["Content-Type"] = "application/json"
    return h


def req(method, path, max_retries=6, **kwargs):
    url = path if path.startswith("http") else f"{BASE}{path}"
    json_ct = "json" in kwargs
    timeout = kwargs.pop("timeout", 60)
    for attempt in range(max_retries + 1):
        hdrs = api_headers(json_ct=json_ct)
        if "headers" in kwargs and kwargs["headers"]:
            hdrs.update(kwargs["headers"])
        kw = dict(kwargs)
        kw["headers"] = hdrs
        try:
            r = requests.request(method, url, timeout=timeout, **kw)
        except requests.RequestException as e:
            if attempt == max_retries:
                raise RuntimeError(f"Request error on {method} {path}: {e}") from e
            delay = min(30.0, (2 ** attempt) + random.uniform(0.2, 1.0))
            time.sleep(delay)
            continue

        if r.status_code == 429:
            if attempt == max_retries:
                r.raise_for_status()
            ra = r.headers.get("Retry-After")
            try:
                base_wait = float(ra) if ra else (2 ** attempt)
            except ValueError:
                base_wait = float(2 ** attempt)
            delay = min(60.0, max(1.0, base_wait) + (0.5 * (2 ** min(attempt, 4))) + random.uniform(0.1, 0.8))
            time.sleep(delay)
            continue

        if r.status_code == 503:
            body_l = r.text.lower()
            if ("server_busy" in body_l or attempt < max_retries) and attempt < max_retries:
                delay = min(45.0, (2 ** attempt) + random.uniform(0.2, 1.2))
                time.sleep(delay)
                continue

        if not r.ok:
            raise RuntimeError(f"HTTP {r.status_code} on {method} {path}: {r.text[:400]}")
        return r.json()
    raise RuntimeError(f"Exhausted retries for {method} {path}")


def poll_task(task_id, interval=5.0, timeout=420.0):
    deadline = time.monotonic() + timeout
    while True:
        res = req("GET", f"/v1/task/{task_id}")
        task = res.get("data") if isinstance(res.get("data"), dict) and "status" in res["data"] else res
        status = (task.get("status") or "").lower()
        if status == "done":
            return task
        if status in ("error", "failed"):
            raise RuntimeError(f"Task {task_id} failed: {task.get('error_message') or task}")
        if time.monotonic() >= deadline:
            raise TimeoutError(f"Task {task_id} timed out after {timeout}s (last status={status})")
        time.sleep(interval)


def download_file(url, dest):
    with requests.get(url, stream=True, timeout=180) as r:
        r.raise_for_status()
        with open(dest, "wb") as f:
            for chunk in r.iter_content(65536):
                if chunk:
                    f.write(chunk)


def probe_duration(path):
    try:
        out = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
            capture_output=True, text=True, check=True,
        ).stdout.strip()
        return round(float(out), 3) if out else None
    except Exception:
        return None


def cmd_health(_args):
    print(json.dumps(req("GET", "/v1/health-check"), indent=2, ensure_ascii=False))


def cmd_credits(_args):
    print(json.dumps(req("GET", "/v1/credits"), indent=2, ensure_ascii=False))


def cmd_tasks(args):
    params = {"page": args.page, "limit": args.limit}
    if args.type:
        params["type"] = args.type
    print(json.dumps(req("GET", "/v1/tasks", params=params), indent=2, ensure_ascii=False))


def cmd_task(args):
    print(json.dumps(req("GET", f"/v1/task/{args.task_id}"), indent=2, ensure_ascii=False))


def cmd_sfx(args):
    payload = {
        "text": args.text,
        "prompt_influence": args.prompt_influence,
        "loop": bool(args.loop),
        "model_id": args.model,
    }
    if args.duration is not None:
        payload["duration_seconds"] = args.duration

    created = req("POST", "/v1/task/sound-effect", json=payload)
    task_id = created.get("task_id")
    if not task_id:
        raise RuntimeError(f"Unexpected SFX create response: {created}")

    task = poll_task(task_id, interval=3.0, timeout=180.0)
    meta = task.get("metadata") or {}
    audio_url = meta.get("audio_url") or task.get("output_uri")
    if not audio_url:
        raise RuntimeError(f"No audio_url in finished SFX task {task_id}: {task}")

    out_path = os.path.abspath(args.out)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="ai33_sfx_")
    raw_file = os.path.join(tmp, "raw.audio")
    try:
        download_file(audio_url, raw_file)
        ext = os.path.splitext(out_path)[1].lower()
        src_is_mp3 = ".mp3" in audio_url.lower().split("?")[0]
        if ext == ".wav":
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw_file, "-ar", "48000", "-ac", "2", out_path], check=True)
        elif ext == ".m4a":
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw_file, "-vn", "-c:a", "aac", "-b:a", "192k", out_path], check=True)
        elif ext == ".mp3" and src_is_mp3:
            shutil.copyfile(raw_file, out_path)
        else:
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw_file, out_path], check=True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print(json.dumps({
        "task_id": task_id,
        "credit_cost": task.get("credit_cost"),
        "out": out_path,
        "duration_sec": probe_duration(out_path),
    }, indent=2, ensure_ascii=False))


def extract_suno_clips(task):
    meta = task.get("metadata") or {}
    suno_res = meta.get("suno_result") or {}
    clips = suno_res.get("clips") or []
    items = []
    for c in clips:
        u = c.get("audio_url")
        if u:
            items.append({
                "url": u,
                "title": c.get("title") or meta.get("title") or "",
                "duration": c.get("duration"),
                "tags": c.get("tags") or meta.get("tags") or "",
            })
    if not items:
        urls = meta.get("all_audio_urls") or ([meta.get("audio_url")] if meta.get("audio_url") else [])
        for u in urls:
            if u:
                items.append({"url": u, "title": meta.get("title") or "", "duration": None, "tags": meta.get("tags") or ""})
    return items


def run_whisper_check(audio_path):
    if not os.environ.get("GROQ_API_KEY", "").strip():
        return {"skipped": True, "reason": "GROQ_API_KEY not set"}
    here = os.path.dirname(os.path.abspath(__file__))
    candidates = [
        os.path.join(here, "groq_whisper.py"),
        os.path.normpath(os.path.join(here, "..", "..", "groq-whisper", "scripts", "groq_whisper.py")),
        os.path.expanduser("~/.gemini/config/skills/groq-whisper/scripts/groq_whisper.py"),
        os.path.expanduser("~/.agents/skills/groq-whisper/scripts/groq_whisper.py"),
        os.path.expanduser("~/.claude/skills/groq-whisper/scripts/groq_whisper.py"),
    ]
    gw = next((p for p in candidates if os.path.exists(p)), None)
    if not gw:
        return {"skipped": True, "reason": "groq_whisper.py not found (install groq-whisper skill)"}
    p = subprocess.run([sys.executable, gw, "check-music", audio_path], capture_output=True, text=True)
    if p.returncode != 0:
        return {"error": p.stderr.strip() or p.stdout.strip()}
    try:
        return json.loads(p.stdout)
    except Exception:
        return {"raw": p.stdout.strip()}


def cmd_music(args):
    if args.mode == "simple":
        if not args.prompt or not (1 <= len(args.prompt.strip()) <= 500):
            sys.exit("ERROR: --prompt (1-500 chars) is required in simple mode.")
        payload = {
            "create_mode": "simple",
            "gpt_description_prompt": args.prompt.strip(),
            "make_instrumental": not args.with_vocals,
        }
    else:
        if not args.lyrics and not args.tags:
            sys.exit("ERROR: --lyrics or --tags is required in custom mode.")
        payload = {"create_mode": "custom"}
        if args.title:
            payload["title"] = args.title[:80]
        if args.lyrics:
            payload["lyrics"] = args.lyrics[:5000]
        if args.tags:
            payload["tags"] = args.tags[:1000]
        if args.vocal_gender:
            payload["vocal_gender"] = args.vocal_gender

    created = req("POST", "/v1s/task/music-generation", json=payload)
    task_id = created.get("task_id")
    if not task_id:
        raise RuntimeError(f"Unexpected music create response: {created}")

    task = poll_task(task_id, interval=5.0, timeout=420.0)
    clips = extract_suno_clips(task)
    if not clips:
        raise RuntimeError(f"No audio clips returned for finished task {task_id}: {task}")

    out_dir = os.path.abspath(args.out_dir)
    os.makedirs(out_dir, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="ai33_music_")
    saved = []
    try:
        multi = len(clips) > 1
        for idx, clip in enumerate(clips, 1):
            raw_mp3 = os.path.join(tmp, f"clip_{idx}.mp3")
            download_file(clip["url"], raw_mp3)
            fname = f"{args.prefix}-{idx}.{args.format}" if multi else f"{args.prefix}.{args.format}"
            dest = os.path.join(out_dir, fname)
            if args.format == "m4a":
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw_mp3, "-vn", "-c:a", "aac", "-b:a", "192k", dest], check=True)
            else:
                shutil.copyfile(raw_mp3, dest)
            entry = {
                "file": dest,
                "duration_sec": probe_duration(dest) or clip.get("duration"),
                "title": clip.get("title"),
                "tags": clip.get("tags"),
            }
            if args.whisper_check:
                entry["whisper_check"] = run_whisper_check(dest)
            saved.append(entry)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print(json.dumps({
        "task_id": task_id,
        "credit_cost": task.get("credit_cost"),
        "ec_remain_credits": created.get("ec_remain_credits"),
        "files": saved,
    }, indent=2, ensure_ascii=False))


def main():
    ap = argparse.ArgumentParser(description="OpenSpeaker (api.ai33.pro) Music & SFX client")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("health").set_defaults(func=cmd_health)
    sub.add_parser("credits").set_defaults(func=cmd_credits)

    p_ts = sub.add_parser("tasks")
    p_ts.add_argument("--page", type=int, default=1)
    p_ts.add_argument("--limit", type=int, default=20)
    p_ts.add_argument("--type", default="")
    p_ts.set_defaults(func=cmd_tasks)

    p_t = sub.add_parser("task")
    p_t.add_argument("task_id")
    p_t.set_defaults(func=cmd_task)

    p_sfx = sub.add_parser("sfx")
    p_sfx.add_argument("--text", required=True)
    p_sfx.add_argument("--duration", type=float, default=None)
    p_sfx.add_argument("--prompt-influence", type=float, default=0.3)
    p_sfx.add_argument("--loop", action="store_true")
    p_sfx.add_argument("--model", default="eleven_text_to_sound_v3", choices=["eleven_text_to_sound_v3", "eleven_text_to_sound_v2"])
    p_sfx.add_argument("--out", required=True)
    p_sfx.set_defaults(func=cmd_sfx)

    p_m = sub.add_parser("music")
    p_m.add_argument("--prompt", default="", help="1-500 chars (required in simple mode)")
    p_m.add_argument("--mode", default="simple", choices=["simple", "custom"])
    p_m.add_argument("--with-vocals", action="store_true", help="Disable instrumental default in simple mode")
    p_m.add_argument("--title", default="")
    p_m.add_argument("--tags", default="")
    p_m.add_argument("--lyrics", default="")
    p_m.add_argument("--vocal-gender", default="", choices=["", "f", "m"])
    p_m.add_argument("--out-dir", required=True)
    p_m.add_argument("--prefix", default="track")
    p_m.add_argument("--format", default="m4a", choices=["m4a", "mp3"])
    p_m.add_argument("--whisper-check", action="store_true")
    p_m.set_defaults(func=cmd_music)

    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
