#!/usr/bin/env python3
"""elevenchimetts.com studios over the API: music, sound effects, images (all 0 credits).
Same key as elevenchimetts_tts.py (env ELEVENCHIMETTS_API_KEY, or .env next to this script). Standard library only.

  python3 chime_studio.py music <out_dir> <name> "<prompt>" [--style ".."] [--instruments ".."] [--vocals]
      -> <name>-1.mp3, <name>-2.mp3, <name>-job.json   (20 requests a day, 2 tracks a request)
  python3 chime_studio.py sfx <out_dir> <name> "<prompt>" <seconds>
      -> <name>.mp3, <name>-job.json                   (2-10 s, prompt max 200 chars, 16 kHz mono)
  python3 chime_studio.py image "<prompt>" <out.png> [--style nano-banana-2] [--ratio 16:9] [--ref a.png ...] [--upscale]
      -> out.png, out-job.json                         (Pro plan: 250 a day)

File links are temporary (Dropbox): every file is downloaded at once. A failed sfx is tried 3 times, 20 s apart.
"""
import argparse
import base64
import json
import mimetypes
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from elevenchimetts_tts import api_call, download_audio  # one key loader, retries, Dropbox-safe download

IMAGE_STYLES = ["nano-banana", "nano-banana-2", "nano-banana-2-1", "nano-banana-2-lite", "seedream-4-5", "mai-image-2-6"]
REF_STYLES = {"nano-banana", "nano-banana-2-1", "nano-banana-2-lite"}


def post(path, body):
    return api_call("POST", path, body, retry_5xx=False)


def save_meta(path: pathlib.Path, meta: dict):
    path.write_text(json.dumps(meta, indent=1, ensure_ascii=False))


def cmd_music(a):
    out = pathlib.Path(a.out_dir); out.mkdir(parents=True, exist_ok=True)
    prompt = a.prompt if a.vocals else a.prompt.rstrip(". ") + ". Instrumental, no vocals, no lyrics."
    start = post("/api/music-studio/generate", {"tool_type": "music", "prompt": prompt, "style": a.style, "instruments": a.instruments})
    log_id = start.get("log_id")
    if not log_id:
        sys.exit(f"STOP: no log_id: {start}")
    print(f"music job {log_id} started, remaining today {start.get('music_remaining')}", flush=True)
    for _ in range(150):
        time.sleep(6)
        st = post("/api/music-studio/check-status", {"log_id": log_id, "tool_type": "music"})
        if st.get("status") == "ready":
            meta = {"service": "elevenchimetts Music Studio", "log_id": log_id, "prompt": prompt, "style": a.style,
                    "instruments": a.instruments, "remaining": start.get("music_remaining"), "tracks": []}
            for i, tr in enumerate(st.get("tracks", [])[:2], 1):
                f = download_audio(tr["audioUrl"], out / f"{a.name}-{i}.mp3")
                meta["tracks"].append({"file": f.name, "title": tr.get("title"), "duration": tr.get("duration")})
            save_meta(out / f"{a.name}-job.json", meta)
            print("ok " + ", ".join(f"{t['file']} {t['duration']}s" for t in meta["tracks"]))
            return
        if st.get("status") in ("failed", "error"):
            sys.exit(f"STOP: music job failed: {st}")
    sys.exit(f"STOP: music job {log_id} timed out")


def cmd_sfx(a):
    out = pathlib.Path(a.out_dir); out.mkdir(parents=True, exist_ok=True)
    sec = int(max(2, min(10, round(a.seconds))))  # server: 'should be between 2 and 10'
    prompt = a.prompt[:200]
    last = None
    for attempt in range(3):
        if attempt:
            time.sleep(20)
        start = post("/api/music-studio/generate", {"tool_type": "sound_effect", "prompt": prompt, "duration": str(sec)})
        log_id = start.get("log_id")
        if not log_id:
            last = f"no log_id: {start}"
            continue
        for _ in range(60):
            time.sleep(5)
            st = post("/api/music-studio/check-status", {"log_id": log_id, "tool_type": "sound_effect"})
            if st.get("status") == "ready" and st.get("audio_url"):
                f = download_audio(st["audio_url"], out / f"{a.name}.mp3")
                save_meta(out / f"{a.name}-job.json", {"service": "elevenchimetts Music Studio sound effect",
                                                       "log_id": log_id, "prompt": prompt, "seconds": sec})
                print(f"ok {f.name} {sec}s log_id={log_id}")
                return
            if st.get("status") in ("failed", "error", "ready"):
                last = f"job {log_id}: {str(st)[:200]}"
                if "Invalid" in str(st.get("msg", "")):
                    sys.exit(f"STOP: {last}")  # a wrong request does not get better with retries
                break
        else:
            last = f"job {log_id} timed out"
        print(f"try {attempt + 1} failed: {last}", file=sys.stderr, flush=True)
    sys.exit(f"STOP: sfx failed 3 times: {last}")


def data_uri(p):
    mt = mimetypes.guess_type(p)[0] or "image/png"
    return f"data:{mt};base64," + base64.b64encode(pathlib.Path(p).read_bytes()).decode()


def cmd_image(a):
    if a.ref and a.style not in REF_STYLES:
        sys.exit(f"STOP: reference images work only on {sorted(REF_STYLES)}")
    body = {"prompt": a.prompt, "style_id": a.style, "aspect_ratio": a.ratio, "upscale_4x": a.upscale}
    if a.ref:
        body["reference_images"] = [data_uri(p) for p in a.ref[:4]]
    start = post("/api/generate-deepai", body)
    log_id = start.get("log_id")
    if not log_id:
        sys.exit(f"STOP: no log_id: {start}")
    out = pathlib.Path(a.out)
    for _ in range(120):
        time.sleep(4)
        st = post("/api/check-image-job", {"log_id": log_id})
        if st.get("status") == "ready":
            f = download_audio(st["urls"][0], out)  # keeps the name: only audio headers change the extension
            save_meta(out.with_name(out.stem + "-job.json"), {"log_id": log_id, "style": a.style, "ratio": a.ratio,
                      "refs": a.ref, "prompt": a.prompt, "image_remaining": st.get("image_remaining")})
            print(f"ok {f} remaining today {st.get('image_remaining')}")
            return
        if st.get("status") == "failed":
            sys.exit(f"STOP: image job failed: {st}")
    sys.exit(f"STOP: image job {log_id} timed out")


def build_parser():
    p = argparse.ArgumentParser(description="elevenchimetts.com music, sound effects and images (0 credits)")
    sub = p.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("music", help="2 tracks from a prompt (20 requests a day)")
    m.add_argument("out_dir"); m.add_argument("name"); m.add_argument("prompt")
    m.add_argument("--style", default=""); m.add_argument("--instruments", default="")
    m.add_argument("--vocals", action="store_true", help="do not add 'Instrumental, no vocals' to the prompt")
    m.set_defaults(func=cmd_music)
    s = sub.add_parser("sfx", help="one sound effect, 2-10 s")
    s.add_argument("out_dir"); s.add_argument("name"); s.add_argument("prompt"); s.add_argument("seconds", type=float)
    s.set_defaults(func=cmd_sfx)
    i = sub.add_parser("image", help="one image")
    i.add_argument("prompt"); i.add_argument("out")
    i.add_argument("--style", default="nano-banana-2", choices=IMAGE_STYLES)
    i.add_argument("--ratio", default="16:9")
    i.add_argument("--ref", nargs="*", default=[], help="up to 4 reference images")
    i.add_argument("--upscale", action="store_true")
    i.set_defaults(func=cmd_image)
    return p


if __name__ == "__main__":
    args = build_parser().parse_args()
    args.func(args)
