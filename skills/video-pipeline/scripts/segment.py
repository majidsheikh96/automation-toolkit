#!/usr/bin/env python3
"""Segment voiceover/words.json into 4–6s shots in edit/shots.json aligned to natural speech/punctuation boundaries.
Compatible with render.py, segremap.py, qc/stillsheets.py, and qc/chaptersheets.py (includes id, start, end, dur, text).

Usage:
  python3 -I scripts/segment.py ./project-dir [--min-dur 4.0 --target-dur 5.0 --max-dur 6.2]
"""
import argparse, json, os, sys


def segment_words(words, total_dur, min_d=4.0, target_d=5.0, max_d=6.2):
    if not words:
        return []
    shots = []
    cur = []
    seg_start = 0.0

    for idx, w in enumerate(words):
        cur.append(w)
        next_start = words[idx + 1]["start"] if idx + 1 < len(words) else max(total_dur, w["end"])
        span = next_start - seg_start
        pause = next_start - w["end"] if idx + 1 < len(words) else 9.9
        txt = w["word"].strip()
        strong_break = txt.endswith((".", "?", "!"))
        clause_break = txt.endswith((",", ";", ":", "—", "-")) or pause >= 0.28

        should_cut = False
        if idx + 1 == len(words):
            should_cut = True
        elif span >= max_d:
            should_cut = True
        elif span >= min_d and strong_break:
            should_cut = True
        elif span >= target_d and clause_break:
            should_cut = True

        if should_cut:
            end_t = round(next_start if idx + 1 < len(words) else w["end"], 3)
            st_t = round(seg_start, 3)
            shots.append({
                "id": f"S{len(shots) + 1:03d}",
                "start": st_t,
                "end": end_t,
                "dur": round(end_t - st_t, 3),
                "text": " ".join(x["word"].strip() for x in cur).strip(),
            })
            cur = []
            seg_start = next_start

    return shots


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video_dir")
    ap.add_argument("--min-dur", type=float, default=4.0)
    ap.add_argument("--target-dur", type=float, default=5.0)
    ap.add_argument("--max-dur", type=float, default=6.2)
    args = ap.parse_args()

    vdir = os.path.abspath(args.video_dir)
    wfile = os.path.join(vdir, "voiceover", "words.json")
    if not os.path.exists(wfile):
        sys.exit(f"ERROR: Missing {wfile}")
    wdata = json.load(open(wfile, encoding="utf-8"))
    shots = segment_words(
        wdata["words"],
        float(wdata.get("duration", wdata["words"][-1]["end"] if wdata["words"] else 0.0)),
        min_d=args.min_dur,
        target_d=args.target_dur,
        max_d=args.max_dur,
    )
    os.makedirs(os.path.join(vdir, "edit"), exist_ok=True)
    out = os.path.join(vdir, "edit", "shots.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(shots, f, indent=2, ensure_ascii=False)
    avg = sum(s["dur"] for s in shots) / max(len(shots), 1)
    print(f"{out}: {len(shots)} shots, avg {avg:.2f}s")


if __name__ == "__main__":
    main()
