# Chapter-by-chapter visual QC: renders one contact sheet per chapter showing every picture in order.
# Chapters come from the "Chapters" list in publish.md; clip slots show a frame from the clip (orange CLIP tag).
# Usage: python3 -I chaptersheets.py videos/NNN-slug   ->  final/review/chapters/NNN-chNN.jpg
import json, os, re, sys, glob, subprocess, tempfile
from PIL import Image, ImageDraw, ImageFont
V = os.path.abspath(sys.argv[1]); num = os.path.basename(V)[:3]
shots = json.load(open(f'{V}/edit/shots.json'))
tag = {l.split('|')[0].strip(): l.split('|', 1)[1].strip() for l in open(f'{V}/edit/prompts.txt', encoding='utf-8') if '|' in l}
clips = {k: tuple(v) for k, v in json.load(open(f'{V}/edit/clips.json')).items()}
chs = []
for l in open(f'{V}/publish.md', encoding='utf-8'):
    m = re.match(r'^(\d+):(\d\d) (.+)$', l.strip())
    if m: chs.append((int(m.group(1)) * 60 + int(m.group(2)), m.group(3)))
out = f'{V}/final/review/chapters'; os.makedirs(out, exist_ok=True)
tmp = tempfile.mkdtemp(prefix='chsheet_')
def clipfile(letter):
    f = sorted(glob.glob(f'{V}/visuals/clips/{letter}-*.mp4')); return f[0] if f else None
# start of each clip run (consecutive shots with the same CLIP tag play one clip)
run_start, prev = {}, None
for s in shots:
    t = tag.get(s['id'], '')
    if t.startswith('CLIP-'):
        if t != prev: rs = s['start']
        run_start[s['id']] = rs
    prev = t if t.startswith('CLIP-') else None
TW, TH, COLS = 320, 180, 6
_reg = next(p for p in ['/System/Library/Fonts/Helvetica.ttc', '/usr/share/fonts/truetype/croscore/Arimo-Regular.ttf', '/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf'] if os.path.exists(p))
_bold = next(p for p in ['/System/Library/Fonts/Supplemental/Arial Bold.ttf', '/usr/share/fonts/truetype/croscore/Arimo-Bold.ttf', '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'] if os.path.exists(p))
F = ImageFont.truetype(_reg, 22); FT = ImageFont.truetype(_bold, 34)
last = None
def mmss(t): return f'{int(t // 60)}:{int(t % 60):02d}'
for n, (cs, name) in enumerate(chs):
    ce = chs[n + 1][0] if n + 1 < len(chs) else 1e9
    sel = [s for s in shots if cs <= s['start'] < ce]
    rows = (len(sel) + COLS - 1) // COLS
    sheet = Image.new('RGB', (TW * COLS, 70 + rows * TH), (18, 18, 22)); d = ImageDraw.Draw(sheet)
    end = min(ce, shots[-1]['end'])
    d.text((16, 14), f'Chapter {n + 1}: {name}   ({mmss(cs)} - {mmss(end)}, {len(sel)} pictures)', font=FT, fill='white')
    for j, s in enumerate(sel):
        t = tag.get(s['id'], ''); is_clip = False
        if t.startswith('CLIP-') and t in clips and clipfile(clips[t][0]):
            cf = clipfile(clips[t][0]); at = clips[t][1] + (s['start'] + s['dur'] / 2 - run_start[s['id']])
            dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', cf], capture_output=True, text=True).stdout)
            fr = f'{tmp}/{s["id"]}.jpg'
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(min(at, dur - 0.2)), '-i', cf, '-frames:v', '1', fr], check=True)
            src, is_clip = fr, True
        else:
            src = f'{V}/visuals/stills/{s["id"]}.jpg'
            if not os.path.exists(src): src = last
        last = src if not is_clip else last
        im = Image.open(src).convert('RGB').resize((TW, TH))
        x, y = (j % COLS) * TW, 70 + (j // COLS) * TH; sheet.paste(im, (x, y))
        lab = mmss(s['start']) + '  ' + s['id'] + ('  CLIP' if is_clip else '')
        w = d.textlength(lab, font=F) + 12
        d.rectangle([x, y + TH - 30, x + w, y + TH], fill=(230, 120, 0) if is_clip else (0, 0, 0)); d.text((x + 6, y + TH - 28), lab, font=F, fill='white')
        d.rectangle([x, y, x + TW - 1, y + TH - 1], outline=(18, 18, 22), width=2)
    p = f'{out}/{num}-ch{n + 1:02d}.jpg'; sheet.save(p, quality=86); print(p, len(sel))
