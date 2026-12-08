# Video assembler: voice + one still per shot (smooth Ken Burns push-in/out/pan) + video clips in their slots.
# Inputs: edit/shots.json (segment.py), edit/prompts.txt (which shots are CLIP-x), visuals/stills/<ID>.jpg,
#         visuals/clips/<LETTER>-*.mp4, voiceover/voiceover-full.wav. Missing stills are filled with the previous still (listed at the end).
# Output: final/<folder>-v1.mp4 (1920x1080, 30 fps). Usage: python3 pipeline/render.py videos/NNN-slug [--jobs 6] [--until SEC] [--tail SEC] [--reuse]
# Clip slots: edit/clips.json {"CLIP-A": ["A", offset_s], ...}
import json, os, glob, subprocess, sys, concurrent.futures as cf
V = os.path.abspath(sys.argv[1])
E, ST, CL = f'{V}/edit', f'{V}/visuals/stills', f'{V}/visuals/clips'
TMP = f'{E}/segments'; os.makedirs(TMP, exist_ok=True); os.makedirs(f'{V}/final', exist_ok=True)
FPS, W, H = 30, 1920, 1080
OUT = f'{V}/final/{os.path.basename(V)}-v1.mp4'
# clip label -> (file letter, start offset inside the clip in seconds)
CLIPS = {k: tuple(v) for k, v in json.load(open(f'{E}/clips.json')).items()}
shots = json.load(open(f'{E}/shots.json'))
tag = {}
for line in open(f'{E}/prompts.txt', encoding='utf-8'):
    if '|' in line:
        sid, p = [x.strip() for x in line.split('|', 1)]; tag[sid] = p
def clipfile(letter):
    f = sorted(glob.glob(f'{CL}/{letter}-*.mp4')); return f[0] if f else None
jobs = int(sys.argv[sys.argv.index('--jobs') + 1]) if '--jobs' in sys.argv else 6
UNTIL = float(sys.argv[sys.argv.index('--until') + 1]) if '--until' in sys.argv else None  # test render of the first N seconds
if UNTIL: shots = [s for s in shots if s['start'] < UNTIL]; OUT = OUT.replace('-v1.mp4', '-test.mp4')
# End-screen tail: holds the final frame for TAIL seconds after the last word while music swells and fades out over the last 3 s.
# Keep segremap.py's TAIL default in sync.
TAIL = float(sys.argv[sys.argv.index('--tail') + 1]) if '--tail' in sys.argv else 12.0
plan, last, missing = [], None, []
for s in shots:
    t = tag.get(s['id'], '')
    if t in CLIPS and clipfile(CLIPS[t][0]):
        if plan and plan[-1].get('label') == t: plan[-1]['end'] = s['end']; continue
        plan.append({'id': s['id'], 'start': s['start'], 'end': s['end'], 'label': t, 'src': ('clip', clipfile(CLIPS[t][0]), CLIPS[t][1])}); continue
    p = f"{ST}/{s['id']}.jpg"
    if os.path.exists(p): src = ('still', p); last = p
    else: src = ('still', last); missing.append(s['id'])
    plan.append({'id': s['id'], 'start': s['start'], 'end': s['end'], 'src': src})
for i, p in enumerate(plan):
    p['dur'] = round((plan[i + 1]['start'] if i + 1 < len(plan) else p['end'] + TAIL) - p['start'], 3)
VLEN = round(plan[-1]['start'] + plan[-1]['dur'], 3)  # video length; the voice is padded with silence to this
REUSE = '--reuse' in sys.argv  # 2026-11-26: keep segments already rendered by an earlier run of the SAME plan (delete the ones to redo first)
def seg(i):
    p = plan[i]; out = f"{TMP}/{i:04d}.mp4"; d = p['dur']; n = int(round(d * FPS))
    if REUSE and os.path.exists(out) and os.path.getsize(out) > 0: return out
    if p['src'][0] == 'clip':
        f, ss = p['src'][1], p['src'][2]
        vf = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS},tpad=stop_mode=clone:stop_duration=20,trim=duration={d},setpts=PTS-STARTPTS,format=yuv420p"
        cmd = ['ffmpeg', '-v', 'error', '-y', '-ss', str(ss), '-i', f, '-vf', vf, '-an', '-frames:v', str(n), '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', out]
    else:
        if p['src'][1] is None:  # no still at all yet: black frame
            cmd = ['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', f'color=c=black:s={W}x{H}:r={FPS}', '-frames:v', str(n), '-c:v', 'libx264', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', out]
        else:
            # Smooth float-precision Ken Burns via kb.py (avoids ffmpeg zoompan jitter);
            # cycles four moves: zoom in, pan L->R, zoom out, pan R->L (12%).
            venv_py = os.path.expanduser('~/.venvs/video-pipeline/bin/python')
            py_bin = venv_py if os.path.exists(venv_py) else sys.executable
            cmd = [py_bin, '-I', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'kb.py'),
                   p['src'][1], str(n), str(i % 4), out]
    subprocess.run(cmd, check=True); return out
with cf.ThreadPoolExecutor(jobs) as ex: outs = list(ex.map(seg, range(len(plan))))
open(f'{TMP}/list.txt', 'w').write(''.join(f"file '{o}'\n" for o in outs))
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', f'{TMP}/list.txt', '-c', 'copy', f'{TMP}/video.mp4'], check=True)
# audio: voice + each clip's own sound under it at -16 dB, placed where the clip plays
a_in = ['-i', f'{V}/voiceover/voiceover-full.wav']; mix = [f'[1:a]volume=1,apad=whole_dur={VLEN}[v]']; k = 2; labels = ['[v]']
for p in plan:
    if p['src'][0] != 'clip': continue
    has_audio = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'a', '-show_entries', 'stream=index', '-of', 'csv=p=0', p['src'][1]], capture_output=True, text=True).stdout.strip()
    if not has_audio: continue
    a_in += ['-ss', str(p['src'][2]), '-t', str(p['dur']), '-i', p['src'][1]]
    ms = int(p['start'] * 1000)
    mix.append(f'[{k}:a]volume=-16dB,afade=t=in:d=0.3,afade=t=out:st={max(0, p["dur"] - 0.8)}:d=0.8,adelay={ms}|{ms}[c{k}]'); labels.append(f'[c{k}]'); k += 1
# Music bed: edit/music.json [[from_s, to_s, "NN"], ...] picks tracks from <project_root>/music/NN-*.m4a.
# Each part loops its track, fades 2 s in/out (parts overlap 2 s); the bus is levelled to ~-29 LUFS and ducks under the voice.
MJ = f'{E}/music.json'
if os.path.exists(MJ):
    MD = os.path.join(os.path.dirname(os.path.dirname(V)), 'music')
    vlen = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f'{V}/voiceover/voiceover-full.wav'], capture_output=True, text=True).stdout) + 1
    vlen = max(vlen, VLEN + 0.5)
    if UNTIL: vlen = min(vlen, UNTIL + 2)
    m_in, m_f, m_l = [], [], []
    parts = [list(x) for x in json.load(open(MJ)) if x[0] < vlen]; off = 0.0
    # Align the final track so its ending lands 6 s after video end (avoids looping abruptly during the outro fade).
    if TAIL >= 3 and not UNTIL and parts:
        D = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', glob.glob(f'{MD}/{parts[-1][2]}-*.m4a')[0]], capture_output=True, text=True).stdout)
        need = VLEN + 6 - parts[-1][0]
        if need > D and len(parts) > 1: parts[-1][0] = parts[-2][1] = round(VLEN + 6 - D, 3)
        elif need <= D: off = round(D - need, 3)
    for j, (a, b, nn) in enumerate(parts):
        b = min(b, vlen); ln = b - a + 2
        ss = ['-ss', str(off)] if j == len(parts) - 1 and off > 0 else []
        m_in += ss + ['-stream_loop', '-1', '-t', str(ln), '-i', glob.glob(f'{MD}/{nn}-*.m4a')[0]]
        m_f.append(f'[{j}:a]afade=t=in:d=2,afade=t=out:st={ln - 2}:d=2,adelay={int(a * 1000)}|{int(a * 1000)}[m{j}]'); m_l.append(f'[m{j}]')
    mfc = ';'.join(m_f) + ';' + ''.join(m_l) + f'amix=inputs={len(m_l)}:normalize=0,atrim=0:{vlen},loudnorm=I=-29:LRA=7:TP=-8[mo]'
    subprocess.run(['ffmpeg', '-v', 'error', '-y'] + m_in + ['-filter_complex', mfc, '-map', '[mo]', '-ar', '48000', '-ac', '2', f'{TMP}/music.wav'], check=True)
    a_in += ['-i', f'{TMP}/music.wav']
    mix[0] = f'[1:a]volume=1,apad=whole_dur={VLEN},asplit=2[v][vsc]'
    mix.append(f'[{k}:a][vsc]sidechaincompress=threshold=0.03:ratio=3:attack=80:release=900[mus]'); labels.append('[mus]'); k += 1
fc = ';'.join(mix) + ';' + ''.join(labels) + f'amix=inputs={len(labels)}:normalize=0:duration=first[a]'
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{TMP}/video.mp4'] + a_in + ['-filter_complex', fc, '-vn', '-map', '[a]',
                '-t', str(VLEN), '-c:a', 'pcm_f32le', '-ar', '48000', '-ac', '2', f'{TMP}/mix.wav'], check=True)
# Final loudness: normalize mix to -16 LUFS; lossless intermediate + fast/no-PNS AAC avoids twoloop HF chirps.
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{TMP}/video.mp4', '-i', f'{TMP}/mix.wav', '-map', '0:v', '-map', '1:a',
                '-c:v', 'copy', '-af', 'loudnorm=I=-16:TP=-1.5:LRA=11,alimiter=limit=0.80:attack=2:release=50:level=false:latency=true' + (f',afade=t=out:st={VLEN - 3}:d=3' if TAIL >= 3 else ''),
                '-c:a', 'aac', '-aac_coder', 'fast', '-aac_pns', '0', '-b:a', '192k', '-ar', '48000', '-shortest', OUT], check=True); os.remove(f'{TMP}/mix.wav')
print('rendered', OUT, len(plan), 'segments; clips:', sum(1 for p in plan if p['src'][0] == 'clip'), '; missing stills filled:', len(missing), missing[:20])
