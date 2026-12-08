# Smooth Ken Burns motion for a single still image (avoids ffmpeg zoompan jitter).
# Float-precision warp per frame with OpenCV, piped to ffmpeg. Measured jitter: zoompan 2x 0.245 px, this ~0.02 px.
# Usage: ~/.venvs/video-pipeline/bin/python -I kb.py IMG FRAMES MODE OUT.mp4   (MODE 0 zoom in, 1 pan L->R, 2 zoom out, 3 pan R->L)
import sys, subprocess, numpy as np, cv2
img, n, mode, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
W, H, FPS, Z = 1920, 1080, 30, 1.12
im = cv2.imread(img)
s = max(W / im.shape[1], H / im.shape[0])  # cover 1920x1080, centre crop
im = cv2.resize(im, (round(im.shape[1] * s), round(im.shape[0] * s)), interpolation=cv2.INTER_CUBIC if s > 1 else cv2.INTER_AREA)
y0, x0 = (im.shape[0] - H) // 2, (im.shape[1] - W) // 2
im = im[y0:y0 + H, x0:x0 + W]
ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                       '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
for on in range(n):
    t = on / max(n - 1, 1)
    if mode in (0, 2):
        z = 1 + (Z - 1) * (t if mode == 0 else 1 - t); tx, ty = W / 2 * (1 - z), H / 2 * (1 - z)
    else:
        z = Z; ty = H / 2 * (1 - z); tx = W * (1 - z) * (t if mode == 1 else 1 - t)
    M = np.float32([[z, 0, tx], [0, z, ty]])
    ff.stdin.write(cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT).tobytes())
ff.stdin.close(); sys.exit(ff.wait())
