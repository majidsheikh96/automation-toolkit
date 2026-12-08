#!/usr/bin/env python3
"""ElevenChime TTS API client (https://elevenchimetts.com, docs at /documentation, login needed).

Key: the ELEVENCHIMETTS_API_KEY environment variable, else a line ELEVENCHIMETTS_API_KEY=... in a .env
file next to this script / skill folder, else in ~/.env. Never write the key into logs, replies or shared files.

Examples:
  python3 elevenchimetts_tts.py library --provider elevenlabs --lang English --per 50
  python3 elevenchimetts_tts.py library --provider elevenlabs_v4 --lang en-us --gender male --per 20
  python3 elevenchimetts_tts.py voices
  python3 elevenchimetts_tts.py tts script.txt out.wav <voice_id> --provider elevenlabs --model eleven_v3
  python3 elevenchimetts_tts.py job <log_id> [--download out.wav]
  python3 elevenchimetts_tts.py history [--download <id> out.wav]
"""

import argparse
import http.client
import json
import os
import pathlib
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

BASE = "https://elevenchimetts.com"
UA = "Mozilla/5.0"
AUTO_ASYNC_THRESHOLD = 1500
ENV_FILES = [
    pathlib.Path(__file__).resolve().parent / ".env",
    pathlib.Path(__file__).resolve().parent.parent / ".env",
    pathlib.Path.home() / ".env",
]

# provider -> (library endpoint, name of its search param, extra fixed params)
LIBRARIES = {
    "elevenlabs": ("/api/elevenlabs-library", "search_query", {}),
    "elevenlabs_v4": ("/api/elevenlabs-v4-library", "search", {}),
    "minimax": ("/api/minimax-library", "search_query", {}),
    "microsoft": ("/api/microsoft-library", "search", {}),
    "voiceai": ("/api/voice-ai-library", "search", {}),
    "speechify": ("/api/library-voices", "search", {"provider": "speechify"}),
    "notegpt": ("/api/library-voices", "search", {"provider": "notegpt"}),
}
PROVIDERS = list(LIBRARIES)


def get_key_and_mode():
    key = os.environ.get("ELEVENCHIMETTS_API_KEY", "").strip()
    if key:
        return key, False
    for env_file in ENV_FILES:
        if not env_file.exists():
            continue
        for line in env_file.read_text(encoding="utf-8").splitlines():
            if line.strip().startswith("ELEVENCHIMETTS_API_KEY="):
                val = line.split("=", 1)[1].strip().strip("'\"")
                if val:
                    return val, False
    proxy_key = os.environ.get("ELEVENCHIME_API_KEY", "").strip()
    if proxy_key:
        return proxy_key, True
    sys.exit("ELEVENCHIMETTS_API_KEY (or ELEVENCHIME_API_KEY) not found. Set the env variable or put ELEVENCHIMETTS_API_KEY=... in "
             + str(ENV_FILES[0]))


def get_key() -> str:
    return get_key_and_mode()[0]


def api_call(method: str, path: str, body=None, timeout: int = 180, retry_5xx: bool = True):
    key, use_bearer = get_key_and_mode()
    auth_hdr = {"Authorization": f"Bearer {key}"} if use_bearer else {"x-api-key": key}
    headers = {**auth_hdr, "User-Agent": UA, "Accept": "application/json"}
    data = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    retry_codes = (429, 502, 503, 504) if retry_5xx else (429,)
    for attempt in range(5):
        req = urllib.request.Request(BASE + path, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read().decode("utf-8")
                return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as e:
            err = e.read().decode("utf-8", errors="replace")[:500]
            if e.code in retry_codes and attempt < 4:
                wait = 5 * (attempt + 1)
                print(f"HTTP {e.code}, retrying in {wait}s...", file=sys.stderr, flush=True)
                time.sleep(wait)
                continue
            sys.exit(f"HTTP {e.code} on {method} {path}: {err}")
        except urllib.error.URLError as e:
            if retry_5xx and attempt < 4:
                time.sleep(5 * (attempt + 1))
                continue
            sys.exit(f"Network error on {method} {path}: {e.reason}")


def audio_ext(head: bytes) -> str:
    if head[:4] == b"RIFF":
        return ".wav"
    if head[:3] == b"ID3" or (len(head) > 1 and head[0] == 0xFF and head[1] & 0xE0 == 0xE0):
        return ".mp3"
    return ""


def download_audio(url: str, dest: pathlib.Path) -> pathlib.Path:
    """Saves the file; if the real format differs from dest's extension, fixes the extension."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    blob = b""
    for attempt in range(8):
        headers = {"User-Agent": UA}
        if blob:
            headers["Range"] = f"bytes={len(blob)}-"
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=600) as r:
                part = r.read()
                blob = blob + part if r.status == 206 else part
            break
        except http.client.IncompleteRead as e:  # Dropbox often cuts the read short: keep it, resume with Range
            blob += e.partial
            print(f"download cut at {len(blob)} bytes, resuming...", file=sys.stderr, flush=True)
        except (urllib.error.URLError, http.client.HTTPException, OSError) as e:
            if attempt == 7:
                sys.exit(f"Download failed: {e}. Retry later with `history --download` or `job --download` (0 credits).")
            print(f"download error ({type(e).__name__}), retrying...", file=sys.stderr, flush=True)
            time.sleep(3 * (attempt + 1))
    else:
        sys.exit("Download kept breaking. Retry later with `job <log_id> --download` (0 credits).")
    ext = audio_ext(blob[:4])
    if ext and dest.suffix.lower() != ext:
        print(f"note: audio is {ext[1:].upper()}, saving as {dest.with_suffix(ext).name}", flush=True)
        dest = dest.with_suffix(ext)
    dest.write_bytes(blob)
    return dest


def norm_voice(v: dict) -> dict:
    def one(x):
        return ",".join(x[:3]) + ("+" if len(x) > 3 else "") if isinstance(x, list) else (x or "")
    return {
        "id": v.get("voice_id") or v.get("id"),
        "name": v.get("display_name") or v.get("displayName") or v.get("name"),
        "gender": one(v.get("gender") or v.get("genders")),
        "age": one(v.get("age") or v.get("ages")),
        "lang": one(v.get("locale") or v.get("language") or v.get("languages")),
        "tags": one(v.get("category") or v.get("characters") or v.get("description") or ""),
        "preview": v.get("preview_url") or v.get("sample") or v.get("sampleFileUrl") or "",
    }


def cmd_library(args):
    path, search_key, fixed = LIBRARIES[args.provider]
    params = dict(fixed)
    if args.q:
        params[search_key] = args.q
    if args.lang:
        params["language"] = args.lang
    if args.gender:
        params["gender"] = args.gender
    if args.provider not in ("speechify", "notegpt"):
        params.update(page=args.page, size=args.per)
    data = api_call("GET", path + "?" + urllib.parse.urlencode(params), timeout=300)
    if args.json:
        print(json.dumps(data, indent=2, ensure_ascii=False))
        return
    d = data.get("data", data)
    items = d.get("list", []) if isinstance(d, dict) else d
    total = d.get("total") if isinstance(d, dict) else data.get("count")
    print(f"{args.provider}: total {total} (page {args.page}, showing {len(items)})")
    for v in items:
        n = norm_voice(v)
        line = f"  {n['id']}  |  {n['name']}  |  {n['lang']}/{n['gender']}/{n['age']}  |  {str(n['tags'])[:50]}"
        print(line + (f"\n      {n['preview']}" if args.previews else ""))


def cmd_voices(args):
    data = api_call("GET", "/api/voices")
    if args.json:
        print(json.dumps(data, indent=2, ensure_ascii=False))
        return
    print(f"My cloned voices: {data.get('count')}  (use with --provider elevenlabs)")
    for v in data.get("data", []):
        n = norm_voice(v)
        print(f"  {n['id']}  |  {n['name']}")


def poll_job(log_id, poll: float, timeout: int) -> dict:
    deadline = time.time() + timeout
    while time.time() < deadline:
        time.sleep(poll)
        st = api_call("POST", "/api/check-tts-job", body={"log_id": log_id})
        if st.get("status") == "ready":
            return st
        if st.get("status") == "failed":
            sys.exit(f"TTS job {log_id} failed: {st.get('msg') or st.get('error')}")
    sys.exit(f"Timed out waiting for job {log_id}. Later: `job {log_id} --download out.wav` (0 credits).")


def file_clash(url: str, log_id) -> list:
    """The server names files by the second they finish: two jobs in the same second share one file
    (seen 29 Nov 2026). Returns other log_ids in history that point to the same file."""
    name = urllib.parse.urlparse(url).path.rsplit("/", 1)[-1]
    try:
        data = api_call("GET", "/api/history", timeout=60)
    except (SystemExit, Exception):
        return []
    rows = data.get("data", []) if isinstance(data, dict) else data
    return [r.get("id") for r in rows if r.get("id") != log_id and name and name in (r.get("url") or "")]


def cmd_tts(args):
    text = pathlib.Path(args.text_file).read_text(encoding="utf-8").strip()
    if not text:
        sys.exit("Input text file is empty.")
    use_async = args.use_async or (not args.sync and len(text) > AUTO_ASYNC_THRESHOLD)
    payload = {"provider": args.provider, "voice_id": args.voice_id, "text": text, "speed": args.speed}
    if args.model:
        payload["model_id"] = args.model
    elif args.provider == "elevenlabs":
        payload["model_id"] = "eleven_v3"
    for k, v in (("stability", args.stability), ("similarity_boost", args.similarity),
                 ("style", args.style), ("emotion", args.emotion), ("pitch", args.pitch)):
        if v is not None:
            payload[k] = v
    if args.no_speaker_boost:
        payload["speaker_boost"] = False
    if use_async:
        payload["async"] = True

    t0 = time.time()
    print(f"POST /api/tts provider={args.provider} model={payload.get('model_id', '-')} "
          f"voice={args.voice_id} chars={len(text)} async={use_async}", flush=True)
    # No retry on 5xx here: the job may already be charged. Check `history` before re-running.
    resp = api_call("POST", "/api/tts", body=payload, timeout=900, retry_5xx=False)
    if resp.get("success") is False:
        sys.exit(f"TTS refused: {json.dumps(resp, ensure_ascii=False)[:400]}")
    log_id = resp.get("log_id")
    url = resp.get("audio_url") or resp.get("url")
    result = resp
    if url:
        print(f"made log_id={log_id} cost={resp.get('cost')} (if the download fails: `job {log_id} --download ...`)", flush=True)
    if not url:
        if log_id is None:
            sys.exit(f"No audio_url or log_id in reply: {json.dumps(resp, ensure_ascii=False)[:400]}")
        print(f"queued log_id={log_id}", flush=True)
        result = poll_job(log_id, args.poll, args.timeout)
        url = result.get("url") or result.get("audio_url")

    out = download_audio(url, pathlib.Path(args.out_audio))
    elapsed = round(time.time() - t0, 2)
    clash = file_clash(url, log_id)
    meta = {"log_id": log_id, "mode": "async" if use_async else "sync", "request": {k: v for k, v in payload.items() if k != "text"},
            "char_count": len(text), "cost": resp.get("cost"), "remaining_credits": resp.get("remaining_credits"),
            "response": result, "elapsed_sec": elapsed, "output": str(out), "bytes": out.stat().st_size}
    if clash:
        meta["file_clash_with"] = clash
    out.with_name(out.stem + "-task.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"done {out} ({out.stat().st_size} bytes, {elapsed}s) | log_id={log_id} cost={resp.get('cost')} "
          f"remaining_credits={resp.get('remaining_credits')}")
    if clash:
        sys.exit(f"WARNING: jobs {clash} share this server file, so this audio may be another job's. "
                 f"Check it against the text, or make it again (one job at a time).")


def cmd_job(args):
    st = api_call("POST", "/api/check-tts-job", body={"log_id": int(args.log_id) if str(args.log_id).isdigit() else args.log_id})
    if args.download:
        url = st.get("url") or st.get("audio_url")
        if st.get("status") != "ready" or not url:
            sys.exit(f"Job {args.log_id} not ready: {json.dumps(st, ensure_ascii=False)[:300]}")
        out = download_audio(url, pathlib.Path(args.download))
        print(f"downloaded {out} ({out.stat().st_size} bytes)")
        return
    print(json.dumps(st, indent=2, ensure_ascii=False))


def cmd_history(args):
    data = api_call("GET", "/api/history")
    items = data.get("data", [])
    if args.download:
        hid, out_path = args.download
        match = next((h for h in items if str(h.get("id")) == str(hid)), None)
        if not match or not match.get("url"):
            sys.exit(f"Id {hid} not in recent history with a file. Try `job {hid} --download ...`.")
        out = download_audio(match["url"], pathlib.Path(out_path))
        print(f"downloaded {out} ({out.stat().st_size} bytes)")
        return
    if args.json:
        print(json.dumps(data, indent=2, ensure_ascii=False))
        return
    for h in items:
        print(f"  {h.get('id')} | {h.get('created_at', '')[:19]} | {h.get('action')} | {h.get('status')} | {'file' if h.get('url') else '-'}")


def build_parser():
    p = argparse.ArgumentParser(description="ElevenChime TTS API CLI")
    sub = p.add_subparsers(dest="cmd", required=True)

    pl = sub.add_parser("library", help="Search a provider's voice library (0 credits)")
    pl.add_argument("--provider", default="elevenlabs", choices=PROVIDERS)
    pl.add_argument("--q", help="search text")
    pl.add_argument("--lang", help="elevenlabs/minimax: English; v4/microsoft: en-us; speechify: en")
    pl.add_argument("--gender")
    pl.add_argument("--page", type=int, default=1)
    pl.add_argument("--per", type=int, default=20)
    pl.add_argument("--previews", action="store_true", help="print preview URLs")
    pl.add_argument("--json", action="store_true")
    pl.set_defaults(func=cmd_library)

    pv = sub.add_parser("voices", help="List my cloned voices")
    pv.add_argument("--json", action="store_true")
    pv.set_defaults(func=cmd_voices)

    pt = sub.add_parser("tts", help="Generate speech from a text file (audio comes back as WAV)")
    pt.add_argument("text_file")
    pt.add_argument("out_audio")
    pt.add_argument("voice_id")
    pt.add_argument("--provider", default="elevenlabs", choices=PROVIDERS)
    pt.add_argument("--model", help="elevenlabs: eleven_v3 (default), eleven_multilingual_v2, ...; minimax: speech-2.8-hd")
    pt.add_argument("--speed", type=float, default=1.0)
    pt.add_argument("--stability", type=float)
    pt.add_argument("--similarity", type=float)
    pt.add_argument("--style", type=float)
    pt.add_argument("--no-speaker-boost", action="store_true")
    pt.add_argument("--emotion", help="minimax only: neutral, happy, sad, angry, fearful, disgusted, surprised")
    pt.add_argument("--pitch", type=float, help="microsoft only (0.5-1.5); never use it on a channel voice")
    pt.add_argument("--async", dest="use_async", action="store_true")
    pt.add_argument("--sync", action="store_true")
    pt.add_argument("--poll", type=float, default=4.0)
    pt.add_argument("--timeout", type=int, default=1800)
    pt.set_defaults(func=cmd_tts)

    pj = sub.add_parser("job", help="Status of a TTS job, or re-download it (0 credits)")
    pj.add_argument("log_id")
    pj.add_argument("--download", metavar="OUT_AUDIO")
    pj.set_defaults(func=cmd_job)

    ph = sub.add_parser("history", help="Recent jobs, or re-download one (0 credits)")
    ph.add_argument("--download", nargs=2, metavar=("ID", "OUT_AUDIO"))
    ph.add_argument("--json", action="store_true")
    ph.set_defaults(func=cmd_history)
    return p


if __name__ == "__main__":
    a = build_parser().parse_args()
    a.func(a)
