#!/usr/bin/env python3
"""Build voiceover/voiceover-full.wav from MP3/WAV take(s), with optional in-place silence muting
for TTS-inserted words (keeps total duration & word timings unchanged).

Usage:
  python3 -I scripts/build_voiceover.py ./project-dir [--mute 124.2-125.1,810.0-810.6]
"""
import argparse, glob, os, subprocess, sys, tempfile


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video_dir")
    ap.add_argument("--mute", default="", help="Comma-separated start-end second ranges to silence in-place")
    args = ap.parse_args()

    vdir = os.path.abspath(args.video_dir)
    vodir = os.path.join(vdir, "voiceover")
    out = os.path.join(vodir, "voiceover-full.wav")
    takes = sorted(
        p for p in (glob.glob(f"{vodir}/*.mp3") + glob.glob(f"{vodir}/*.wav") + glob.glob(f"{vodir}/*.m4a"))
        if os.path.basename(p) != "voiceover-full.wav"
    )
    if not takes:
        sys.exit(f"ERROR: No voiceover source audio found in {vodir}")

    af_filters = []
    if args.mute.strip():
        for span in args.mute.split(","):
            span = span.strip()
            if not span:
                continue
            s, e = [float(x) for x in span.split("-", 1)]
            af_filters.append(f"volume=enable='between(t,{s},{e})':volume=0")

    af_arg = ["-af", ",".join(af_filters)] if af_filters else []
    if len(takes) == 1:
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-i", takes[0], *af_arg, "-ar", "48000", "-ac", "2", out],
            check=True,
        )
    else:
        tmp = tempfile.mkdtemp(prefix="vo_build_")
        norm = []
        for idx, t in enumerate(takes):
            nf = os.path.join(tmp, f"t_{idx:03d}.wav")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", t, "-ar", "48000", "-ac", "2", nf], check=True)
            norm.append(nf)
        lst = os.path.join(tmp, "list.txt")
        with open(lst, "w") as f:
            for nf in norm:
                f.write(f"file '{nf}'\n")
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, *af_arg, out],
            check=True,
        )

    dur = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", out],
        capture_output=True, text=True, check=True,
    ).stdout.strip()
    print(f"{out} ({float(dur):.2f}s from {len(takes)} take(s))")


if __name__ == "__main__":
    main()
