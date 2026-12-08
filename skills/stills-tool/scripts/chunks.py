# Split edit/prompts.txt (minus CLIP lines) + edit/thumbs.txt into ~5,200-char chunks for batch pasting into a stills generator.
# Usage: python3 pipeline/chunks.py videos/NNN-slug OUTDIR
import os, sys
v, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
L = [l.strip() for l in open(f'{v}/edit/prompts.txt') if '|' in l and 'CLIP-' not in l.split('|', 1)[1]]
if os.path.exists(f'{v}/edit/thumbs.txt'): L += [l.strip() for l in open(f'{v}/edit/thumbs.txt') if l.strip()]
chunks, cur = [], ''
for l in L:
    if len(cur) + len(l) + 1 > 5200: chunks.append(cur); cur = ''
    cur += l + '\n'
chunks.append(cur)
for i, c in enumerate(chunks): open(f'{out}/chunk{i:02d}.txt', 'w').write(c)
print(len(L), 'prompts in', len(chunks), 'chunks ->', out)
