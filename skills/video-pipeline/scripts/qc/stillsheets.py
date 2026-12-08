# QC sheets for stills: 3x3 grids with yellow ids + manifest (id | narration | prompt).
# Usage: python -I stillsheets.py <stills-dir> <out-dir> <video-dir> [prompts-file]
import json, sys, os
from PIL import Image, ImageDraw, ImageFont
src, out, vdir = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(out, exist_ok=True)
ids = sorted(f[:-4] for f in os.listdir(src) if f.endswith('.jpg'))
sh = {s['id']: s for s in json.load(open(f'{vdir}/edit/shots.json'))}
pf = sys.argv[4] if len(sys.argv) > 4 else f'{vdir}/edit/prompts.txt'
pr = {l.split('|')[0].strip(): l.split('|', 1)[1].strip() for l in open(pf, encoding='utf-8') if '|' in l}
_reg = next(p for p in ['/System/Library/Fonts/Helvetica.ttc', '/usr/share/fonts/truetype/croscore/Arimo-Regular.ttf', '/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf'] if os.path.exists(p))
font = ImageFont.truetype(_reg, 40)
W, H = 640, 360
man = open(f'{out}/manifest.txt', 'w')
for n in range(0, len(ids), 9):
    sheet = Image.new('RGB', (W * 3, H * 3), 'black'); d = ImageDraw.Draw(sheet)
    k = n // 9 + 1
    for j, i in enumerate(ids[n:n + 9]):
        im = Image.open(f'{src}/{i}.jpg').convert('RGB').resize((W, H))
        x, y = (j % 3) * W, (j // 3) * H; sheet.paste(im, (x, y))
        d.rectangle([x, y, x + 120, y + 48], fill='black'); d.text((x + 6, y + 2), i, fill='yellow', font=font)
        man.write(f"sheet{k:02d} {i} | said: {sh.get(i, {}).get('text', '')} | prompt: {pr.get(i, '')}\n")
    sheet.save(f'{out}/sheet{k:02d}.jpg', quality=85)
print(len(ids), 'stills,', (len(ids) + 8) // 9, 'sheets')
