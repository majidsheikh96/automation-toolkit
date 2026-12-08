#!/bin/bash
# QC frames for a clip: 2 fps numbered 4x4 grids (8 s per sheet) + one 4 fps 8x8 grid (flip/loop check) + scene cuts.
# Usage: clipsheet.sh in.mp4 outprefix
in="$1"; out="$2"
ffmpeg -v error -y -i "$in" -vf "fps=2,scale=480:-1,drawtext=text='%{n}':x=10:y=10:fontsize=36:fontcolor=yellow:box=1:boxcolor=black@0.6,tile=4x4" "${out}-%d.jpg"
ffmpeg -v error -y -i "$in" -vf "fps=4,scale=320:-1,drawtext=text='%{n}':x=6:y=6:fontsize=24:fontcolor=yellow:box=1:boxcolor=black@0.6,tile=8x8" "${out}-4fps-%d.jpg"
echo "$(basename "$in") cuts: $(ffmpeg -v info -i "$in" -vf "select='gt(scene,0.2)',showinfo" -f null - 2>&1 | grep -oE 'pts_time:[0-9.]+' | cut -d: -f2 | tr '\n' ' ')"
