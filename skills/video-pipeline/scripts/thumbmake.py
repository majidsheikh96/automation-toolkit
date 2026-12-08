# High-CTR 1280x720 thumbnail overlay generator (bold text, optional dashed border split, labels, and arrow).
# Usage: python3 -I thumbmake.py <in.png> <out.jpg> --text "HEADLINE" [--sub "SUBTEXT"] [--pos tl|tr|bl|br]
#        [--border Y1,Y2 --above LABEL_A --below LABEL_B] (red dashed line from (0,Y1) to (W,Y2), fractions of height;
#                                                          the side above is dimmed, the side below kept vivid)
#        [--arrow x1,y1,x2,y2]                          (fractions of W/H, thick red arrow with white edge)
#        [--color yellow|white]
import sys, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance, ImageChops
a = sys.argv
src, out = a[1], a[2]
def opt(k, d=None): return a[a.index(k) + 1] if k in a else d
text, sub, pos = opt('--text', '').upper(), (opt('--sub') or '').upper(), opt('--pos', 'tl')
color = {'yellow': (255, 214, 0), 'white': (255, 255, 255)}[opt('--color', 'yellow')]
W, H = 1280, 720
im = Image.open(src).convert('RGB')
r = max(W / im.width, H / im.height)
im = im.resize((round(im.width * r), round(im.height * r)), Image.LANCZOS)
x0, y0 = (im.width - W) // 2, (im.height - H) // 2
im = im.crop((x0, y0, x0 + W, y0 + H))
# punch: a little more contrast and colour, then sharpen (thumbnails are seen at ~250 px wide)
im = ImageEnhance.Contrast(im).enhance(1.12); im = ImageEnhance.Color(im).enhance(1.18)
im = im.filter(ImageFilter.UnsharpMask(radius=2, percent=60, threshold=2))
import os
BIG = next((p for p in [os.environ.get('THUMB_FONT', ''), '/System/Library/Fonts/Supplemental/Arial Black.ttf',
            '/usr/share/fonts/truetype/roboto/unhinted/RobotoTTF/Roboto-Black.ttf',
            '/usr/share/fonts/truetype/montserrat/Montserrat-Black.ttf',
            '/usr/share/fonts/truetype/croscore/Arimo-Bold.ttf'] if p and os.path.exists(p)))
STROKE, INK = (12, 14, 20), (12, 14, 20)

def box_label(d, xy, label, fill, size=60):
    f = ImageFont.truetype(BIG, size); b = f.getbbox(label); px, py = 18, 10
    x, y = xy; w, h = b[2] + 2 * px, b[3] + 2 * py
    x = max(16, min(x, W - w - 20))
    d.rounded_rectangle((x + 5, y + 6, x + w + 5, y + h + 6), 12, fill=(0, 0, 0))
    d.rounded_rectangle((x, y, x + w, y + h), 12, fill=fill, outline='white', width=4)
    d.text((x + px, y + py - b[1] // 2), label, font=f, fill='white')
    return w, h

if '--border' in a:
    y1, y2 = [float(v) * H for v in opt('--border').split(',')]
    # mask of the side above the line
    m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).polygon([(0, 0), (W, 0), (W, y2), (0, y1)], fill=255)
    m = m.filter(ImageFilter.GaussianBlur(2))
    dim = ImageEnhance.Brightness(ImageEnhance.Color(im).enhance(0.35)).enhance(0.62)
    im = Image.composite(dim, im, m)
    d = ImageDraw.Draw(im)
    # glow + dashed red line
    glow = Image.new('L', (W, H), 0); ImageDraw.Draw(glow).line([(0, y1), (W, y2)], fill=255, width=26)
    glow = glow.filter(ImageFilter.GaussianBlur(10)); im.paste(Image.new('RGB', (W, H), (255, 40, 30)), (0, 0), glow.point(lambda v: v * 0.55))
    d = ImageDraw.Draw(im)
    L = math.hypot(W, y2 - y1); dash, gap = 46, 22; t = 0
    while t < L:
        s, e = t / L, min(t + dash, L) / L
        p1 = (W * s, y1 + (y2 - y1) * s); p2 = (W * e, y1 + (y2 - y1) * e)
        d.line([p1, p2], fill='white', width=16); d.line([p1, p2], fill=(235, 25, 25), width=10)
        t += dash + gap
    above, below = (opt('--above') or '').upper(), (opt('--below') or '').upper()
    lx = W - 330; ly = y1 + (y2 - y1) * (lx / W)
    bx = float(opt('--belowx', '0.62')) * W; by = y1 + (y2 - y1) * (bx / W)
    if above: box_label(d, (lx - 60, ly - 126), above, (205, 20, 30))
    if below: box_label(d, (bx, by + 34), below, (20, 70, 190))

if '--arrow' in a:
    ax1, ay1, ax2, ay2 = [float(v) for v in opt('--arrow').split(',')]
    p1, p2 = (ax1 * W, ay1 * H), (ax2 * W, ay2 * H)
    ang = math.atan2(p2[1] - p1[1], p2[0] - p1[0]); hl = 70
    tip = [p2, (p2[0] - hl * math.cos(ang - 0.5), p2[1] - hl * math.sin(ang - 0.5)), (p2[0] - hl * math.cos(ang + 0.5), p2[1] - hl * math.sin(ang + 0.5))]
    base = (p2[0] - hl * 0.8 * math.cos(ang), p2[1] - hl * 0.8 * math.sin(ang))
    d = ImageDraw.Draw(im)
    d.line([p1, base], fill='white', width=34); d.polygon([(x + 0, y + 0) for x, y in tip], fill='white')
    d.line([p1, base], fill=(235, 25, 25), width=22)
    shrink = [(p2[0] - 8 * math.cos(ang), p2[1] - 8 * math.sin(ang))] + tip[1:]
    d.polygon(shrink, fill=(235, 25, 25))

if text:
    lines = text.split('|')
    size = 190
    while size > 70:
        f = ImageFont.truetype(BIG, size)
        if max(f.getbbox(l)[2] for l in lines) <= W * 0.56 and size * 1.05 * len(lines) <= H * 0.48: break
        size -= 4
    fsub = ImageFont.truetype(BIG, max(34, size // 3))
    pad, lh = 34, int(size * 1.02)
    bw = max(f.getbbox(l)[2] for l in lines)
    th = lh * len(lines) + (fsub.getbbox(sub)[3] + 34 if sub else 0)
    x = pad if pos.endswith('l') else W - pad - bw
    y = pad if pos.startswith('t') else H - pad - th
    sh = Image.new('L', (W, H), 0); ds = ImageDraw.Draw(sh)
    for i, l in enumerate(lines):
        lx_ = x if pos.endswith('l') else W - pad - f.getbbox(l)[2]
        ds.text((lx_ + 8, y + i * lh + 10), l, font=f, fill=235, stroke_width=10, stroke_fill=235)
    sh = sh.filter(ImageFilter.GaussianBlur(12)); im.paste(Image.new('RGB', (W, H), (0, 0, 0)), (0, 0), sh)
    d = ImageDraw.Draw(im)
    for i, l in enumerate(lines):
        lx_ = x if pos.endswith('l') else W - pad - f.getbbox(l)[2]
        d.text((lx_, y + i * lh - f.getbbox(l)[1] + 6), l, font=f, fill=color, stroke_width=9, stroke_fill=STROKE)
    if sub:
        b = fsub.getbbox(sub); sy = y + lh * len(lines) + 8
        sx = x if pos.endswith('l') else W - pad - (b[2] + 36)
        d.rounded_rectangle((sx + 5, sy + 6, sx + b[2] + 41, sy + b[3] + 26), 10, fill=(0, 0, 0))
        d.rounded_rectangle((sx, sy, sx + b[2] + 36, sy + b[3] + 20), 10, fill=(225, 25, 30))
        d.text((sx + 18, sy + 10 - b[1] // 2), sub, font=fsub, fill='white')
im.save(out, quality=93)
print(out, 'text size', size if text else '-')
