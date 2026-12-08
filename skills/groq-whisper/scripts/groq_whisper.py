#!/usr/bin/env python3
"""Groq Whisper word-timing, inserted-word checker & music vocal checker.
Reads GROQ_API_KEY from environment. Auto-chunks long 30-min audio under 25 MB limit.

Usage:
  ~/.venvs/video-pipeline/bin/python pipeline/groq_whisper.py transcribe <audio_path> --out voiceover/words.json
  ~/.venvs/video-pipeline/bin/python pipeline/groq_whisper.py check-inserted voiceover/words.json script.md
  ~/.venvs/video-pipeline/bin/python pipeline/groq_whisper.py check-music music/track.m4a
"""
import argparse, difflib, json, math, os, re, subprocess, sys, tempfile
import requests

GROQ_URL = "https://api.groq.com/openai/v1/audio/transcriptions"


def get_duration(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
        capture_output=True, text=True, check=True,
    ).stdout.strip()
    return float(out)


def transcribe_chunk(path, key, model="whisper-large-v3-turbo", language="en"):
    with open(path, "rb") as f:
        r = requests.post(
            GROQ_URL,
            headers={"Authorization": f"Bearer {key}"},
            files={"file": (os.path.basename(path), f, "audio/mp4")},
            data=[
                ("model", model),
                ("language", language),
                ("temperature", "0"),
                ("response_format", "verbose_json"),
                ("timestamp_granularities[]", "word"),
                ("timestamp_granularities[]", "segment"),
            ],
            timeout=180,
        )
    r.raise_for_status()
    return r.json()


def transcribe_full(audio_path, model="whisper-large-v3-turbo", chunk_sec=600.0):
    key = os.environ.get("GROQ_API_KEY", "").strip()
    if not key:
        sys.exit("ERROR: GROQ_API_KEY is not set.")
    dur = get_duration(audio_path)
    n_chunks = max(1, math.ceil(dur / chunk_sec))
    tmp = tempfile.mkdtemp(prefix="groq_w_")
    all_words, all_segments, full_text = [], [], []
    for i in range(n_chunks):
        offset = i * chunk_sec
        cf = os.path.join(tmp, f"chunk_{i:03d}.m4a")
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-ss", str(offset), "-t", str(chunk_sec),
             "-i", audio_path, "-vn", "-ac", "1", "-ar", "16000", "-c:a", "aac", "-b:a", "64k", cf],
            check=True,
        )
        res = transcribe_chunk(cf, key, model=model)
        full_text.append(res.get("text", "").strip())
        for w in res.get("words", []) or []:
            all_words.append({
                "word": w["word"].strip(),
                "start": round(offset + float(w["start"]), 3),
                "end": round(offset + float(w["end"]), 3),
            })
        for s in res.get("segments", []) or []:
            all_segments.append({
                "text": s["text"].strip(),
                "start": round(offset + float(s["start"]), 3),
                "end": round(offset + float(s["end"]), 3),
            })
    return {"duration": round(dur, 3), "text": " ".join(full_text).strip(), "words": all_words, "segments": all_segments}


def norm_word(w):
    return re.sub(r"[^a-z0-9]+", "", w.lower())


def strip_script_meta(md_text):
    lines = []
    for line in md_text.splitlines():
        s = line.strip()
        if s.startswith("#"):
            continue
        if re.match(r"^(sources|references)\b", s, re.I):
            break
        lines.append(s)
    return " ".join(lines)


def cmd_transcribe(args):
    data = transcribe_full(args.audio, model=args.model)
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    print(json.dumps({"out": args.out, "duration": data["duration"], "words": len(data["words"])}))


def cmd_check_inserted(args):
    wdata = json.load(open(args.words_json, encoding="utf-8"))
    script_raw = strip_script_meta(open(args.script_md, encoding="utf-8").read())
    s_tokens = [norm_word(t) for t in script_raw.split() if norm_word(t)]
    w_items = [w for w in wdata["words"] if norm_word(w["word"])]
    w_tokens = [norm_word(w["word"]) for w in w_items]
    sm = difflib.SequenceMatcher(None, s_tokens, w_tokens, autojunk=False)
    inserted = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "insert":
            span = w_items[j1:j2]
            inserted.append({
                "spoken": " ".join(x["word"] for x in span),
                "start": span[0]["start"],
                "end": span[-1]["end"],
                "count": len(span),
            })
    match_pct = round(100.0 * sum(n for _, _, n in sm.get_matching_blocks()) / max(len(s_tokens), 1), 2)
    print(json.dumps({"match_pct": match_pct, "inserted_spans": inserted}, indent=2))


def cmd_check_music(args):
    data = transcribe_full(args.audio, model=args.model)
    real_words = [
        w for w in data["words"]
        if norm_word(w["word"]) and norm_word(w["word"]) not in ("music", "instrumental")
    ]
    print(json.dumps({
        "clean": len(real_words) == 0,
        "text": data["text"],
        "flagged_words": real_words[:30],
    }, indent=2))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_t = sub.add_parser("transcribe")
    p_t.add_argument("audio")
    p_t.add_argument("--model", default="whisper-large-v3-turbo")
    p_t.add_argument("--out", required=True)
    p_t.set_defaults(func=cmd_transcribe)

    p_i = sub.add_parser("check-inserted")
    p_i.add_argument("words_json")
    p_i.add_argument("script_md")
    p_i.set_defaults(func=cmd_check_inserted)

    p_m = sub.add_parser("check-music")
    p_m.add_argument("audio")
    p_m.add_argument("--model", default="whisper-large-v3-turbo")
    p_m.set_defaults(func=cmd_check_music)

    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
