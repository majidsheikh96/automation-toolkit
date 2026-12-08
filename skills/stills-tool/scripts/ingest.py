# Unpack a Stills Tool zip into a video folder.
# Usage: python3 pipeline/ingest.py ~/Downloads/stills.zip videos/001-project-slug
# Shots S### -> visuals/stills/S###.jpg (1920 wide, q 90); thumbnails T# -> visuals/thumbnails/T#.png (full size).
# Lines named X<NNN>S### are re-dos for video NNN and go into that video's stills.
# The zip is extracted into a fresh temp dir; nothing is executed from it.
import os, re, sys, subprocess, tempfile, zipfile
zp, vdir = os.path.expanduser(sys.argv[1]), sys.argv[2]
st, th = f'{vdir}/visuals/stills', f'{vdir}/visuals/thumbnails'
os.makedirs(st, exist_ok=True); os.makedirs(th, exist_ok=True)
tmp = tempfile.mkdtemp(prefix='stills_')
with zipfile.ZipFile(zp) as z:
    names = [n for n in z.namelist() if n.lower().endswith(('.png', '.jpg', '.jpeg', '.webp'))]
    z.extractall(tmp, members=names)
got, skipped = [], []
for n in sorted(names):
    x = re.match(r'^X(\d{3})(S\d{3})', os.path.basename(n))
    if x:  # a re-do for another video: X001S245 -> videos/001-*/visuals/stills/S245.jpg
        import glob
        other = glob.glob(os.path.join(os.path.dirname(os.path.abspath(vdir)), x.group(1) + '-*'))
        if other:
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', os.path.join(tmp, n), '-vf', 'scale=1920:-2', '-q:v', '3', f'{other[0]}/visuals/stills/{x.group(2)}.jpg'], check=True)
            got.append(f'{x.group(1)}:{x.group(2)}'); continue
    m = re.match(r'^(S\d{3}|T\d+)', os.path.basename(n))  # S### stills or T# thumbnails
    if not m: skipped.append(n); continue
    sid, src = m.group(1), os.path.join(tmp, n)
    if sid.startswith('T'):
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, f'{th}/{sid}.png'], check=True)
    else:
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-vf', 'scale=1920:-2', '-q:v', '3', f'{st}/{sid}.jpg'], check=True)
    got.append(sid)
print(len(got), 'images ingested;', 'skipped:', skipped[:10])
