# Keep render.py --reuse safe when the shot plan changes shape (e.g. a clip slot becomes a still,
# shifting every later segment index). Builds the plan identically to render.py.
#   python3 -I segremap.py videos/NNN-slug save            -> edit/segments/plan-old.json (run BEFORE changing prompts/stills)
#   python3 -I segremap.py videos/NNN-slug apply S005,S009  -> moves each still-valid old segment to its new index;
#                                                             segments of the listed shots (and any changed slot) are left
#                                                             missing, so `render.py --reuse` renders only those.
import json, os, glob, sys, shutil
TAIL = float(sys.argv[sys.argv.index('--tail') + 1]) if '--tail' in sys.argv else 12.0  # same as render.py (2026-11-27)
V = os.path.abspath(sys.argv[1]);E, ST, CL = f'{V}/edit', f'{V}/visuals/stills', f'{V}/visuals/clips'; TMP = f'{E}/segments'
def plan_now():
    CLIPS = {k: tuple(v) for k, v in json.load(open(f'{E}/clips.json')).items()}
    shots = json.load(open(f'{E}/shots.json'))
    tag = {}
    for line in open(f'{E}/prompts.txt', encoding='utf-8'):
        if '|' in line:
            sid, p = [x.strip() for x in line.split('|', 1)]; tag[sid] = p
    def clipfile(letter):
        f = sorted(glob.glob(f'{CL}/{letter}-*.mp4')); return f[0] if f else None
    plan, last = [], None
    for s in shots:
        t = tag.get(s['id'], '')
        if t in CLIPS and clipfile(CLIPS[t][0]):
            if plan and plan[-1].get('label') == t: plan[-1]['end'] = s['end']; continue
            plan.append({'id': s['id'], 'start': s['start'], 'end': s['end'], 'label': t, 'src': clipfile(CLIPS[t][0])}); continue
        p = f"{ST}/{s['id']}.jpg"
        if os.path.exists(p): last = p
        plan.append({'id': s['id'], 'start': s['start'], 'end': s['end'], 'src': last if not os.path.exists(p) else p})
    for i, p in enumerate(plan):
        p['dur'] = round((plan[i + 1]['start'] if i + 1 < len(plan) else p['end'] + TAIL) - p['start'], 3)
    return plan
mode = sys.argv[2]
if mode == 'save':
    json.dump(plan_now(), open(f'{TMP}/plan-old.json', 'w')); print('saved', len(plan_now()))
else:
    changed = set(sys.argv[3].split(',')) if len(sys.argv) > 3 else set()
    old = json.load(open(f'{TMP}/plan-old.json')); new = plan_now()
    key = lambda p: (p['id'], p['dur'], p['src'], p.get('label'))
    oldidx = {key(p): i for i, p in enumerate(old)}
    hold = f'{TMP}/_old'; os.makedirs(hold, exist_ok=True)
    for i in range(len(old)):
        f = f'{TMP}/{i:04d}.mp4'
        if os.path.exists(f): shutil.move(f, f'{hold}/{i:04d}.mp4')
    kept, todo = 0, []
    for j, p in enumerate(new):
        i = oldidx.get(key(p))
        # a still whose image was replaced also counts as changed, and so does a filled-in gap that now points at it
        if i is not None and p['id'] not in changed and os.path.basename(p['src'])[:-4] not in changed and os.path.exists(f'{hold}/{i:04d}.mp4'):
            shutil.copy2(f'{hold}/{i:04d}.mp4', f'{TMP}/{j:04d}.mp4'); kept += 1
        else: todo.append(f"{j}:{p['id']}")
    shutil.rmtree(hold)
    print('old', len(old), 'new', len(new), 'kept', kept, 'to render', len(todo), todo)
