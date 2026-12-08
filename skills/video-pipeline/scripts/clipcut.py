# Build one clean clip per slot from the clean parts of Fazita takes (2026-11-22).
# Omni 15 s takes often break after 7-10 s (loop reset, double exposure, morph); auto-QC gives the clean ranges.
# Input: <video>/edit/clipcuts.json {"C": [["takes/C-x.mp4", 0, 6], ["takes/C-x.mp4", 7, 10.5]], ...} (paths under visuals/clips)
# Output: visuals/clips/<L>-cut.mp4, exactly as long as the slot (slowed with motion interpolation if the pieces are shorter).
# Usage: python3 clipcut.py <video-folder> [LETTER ...]
import json, subprocess, sys, os
V = os.path.abspath(sys.argv[1]); E, CL = f'{V}/edit', f'{V}/visuals/clips'
cuts = json.load(open(f'{E}/clipcuts.json')); only = sys.argv[2:]
shots = json.load(open(f'{E}/shots.json')); slots = json.load(open(f'{E}/clips.json'))
tag = {l.split('|')[0].strip(): l.split('|')[1].strip() for l in open(f'{E}/prompts.txt', encoding='utf-8') if '|' in l}
def slot_len(letter):
    labels = [k for k, v in slots.items() if v[0] == letter]
    idx = [i for i, s in enumerate(shots) if tag.get(s['id']) in labels]
    end = shots[idx[-1] + 1]['start'] if idx[-1] + 1 < len(shots) else shots[idx[-1]]['end'] + 0.8
    return end - shots[idx[0]]['start']
for L, pieces in cuts.items():
    if only and L not in only: continue
    target = slot_len(L) + 0.2; total = sum(b - a for _, a, b in pieces)
    k = max(1.0, target / total)  # slow-down factor
    ins, fc = [], []
    for i, (f, a, b) in enumerate(pieces):
        ins += ['-ss', str(a), '-t', str(b - a), '-i', f'{CL}/{f}']
        fc.append(f'[{i}:v]scale=1920:1080,fps=30,setpts=PTS-STARTPTS[v{i}];[{i}:a]aresample=48000,asetpts=PTS-STARTPTS[a{i}]')
    n = len(pieces)
    fc.append(''.join(f'[v{i}][a{i}]' for i in range(n)) + f'concat=n={n}:v=1:a=1[vc][ac]')
    if k > 1.01:
        fc.append(f'[vc]setpts={k}*PTS,minterpolate=fps=30:mi_mode=mci:mc_mode=aobmc:vsbmc=1[vo];[ac]atempo={1/k}[ao]')
    else:
        fc.append('[vc]null[vo];[ac]anull[ao]')
    out = f'{CL}/{L}-cut.mp4'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *ins, '-filter_complex', ';'.join(fc), '-map', '[vo]', '-map', '[ao]',
                    '-t', str(target), '-c:v', 'libx264', '-crf', '18', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-c:a', 'aac', out], check=True)
    print(L, f'slot {target:.1f}s, pieces {total:.1f}s, slow x{k:.2f} ->', out)
