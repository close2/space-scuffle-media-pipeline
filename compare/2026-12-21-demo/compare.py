"""Comparison videos of compare/2026-12-21-demo. Usage: compare.py <delivery dir> <raw/videos_g3 dir>.
Every tile is a decoded clip frame, only scaled and labelled; nothing is redrawn or interpolated."""
import sys, subprocess, os, glob, re, numpy as np
from PIL import Image, ImageDraw, ImageFont
D, RAW = sys.argv[1], sys.argv[2]; FPS = 24
FONT = subprocess.run(['fc-match', '-f', '%{file}', 'sans:bold'], capture_output=True, text=True).stdout
def load(p, w, h):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-vf', f'scale={w}:{h}:flags=area', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(r, np.uint8).reshape(-1, h, w, 3)
class Out:
    def __init__(s, path, w, h, fps):
        s.p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}', '-r', str(fps), '-i', '-', '-c:v', 'libx264', '-crf', '18', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', path], stdin=subprocess.PIPE)
    def w(s, a): s.p.stdin.write(a.tobytes())
    def close(s): s.p.stdin.close(); assert s.p.wait() == 0
def grid(n, cols, tw, th, W, H, labels, title, lab=26, size=18):
    im = Image.new('RGB', (W, H), (34, 34, 34)); dr = ImageDraw.Draw(im); f = ImageFont.truetype(FONT, size)
    dr.text((12, 10), title, font=ImageFont.truetype(FONT, 22), fill=(255, 255, 255))
    rows = -(-n // cols); cw, ch = W // cols, (H - 46) // rows; pos = []
    for i in range(n):
        x = i % cols * cw + (cw - tw) // 2; y = 46 + i // cols * ch + (ch - th - lab) // 2 + lab
        dr.text((x + tw / 2, y - 4), labels[i], font=f, fill=(255, 220, 120), anchor='md'); pos.append((x, y))
    return np.array(im), pos
NOTE = {'A': "A: today's walk", 'B': 'B: run (asked: 2 strides/s)', 'C': 'C: B with free end', 'D': 'D: B from stretched picture K1',
        'E': 'E: sprint (asked: 3 strides/s)', 'F-video': 'F: /video, picture as ingredient'}
def walk(slug, cols, scale90):
    items = [(NOTE['A'], f'{RAW}/{slug}_walk.mp4')]
    for p in sorted(glob.glob(f'{D}/clips/{slug}_walk_*.mp4')):
        v, k = re.search(r'_walk_(.+)_take(\d+)', p).groups(); items.append((f'{NOTE[v]}, take {k}', p))
    tw, th = 640, 360; rows = -(-len(items) // cols); W, H = cols * tw, 46 + rows * (th + 26)
    out = Out(f'{D}/walk_compare_{slug}.mp4', W, H, FPS)
    for w, h, t in ((tw, th, 'filmed speed, half clip size'), (*scale90, 'filmed speed, unit about 90 px high (estimated battle size)')):
        cl = [load(p, w, h) for _, p in items]
        base, pos = grid(len(items), cols, w, h, W, H, [l for l, _ in items], f'{slug} walk: {t}')
        for i in range(3 * 96):
            a = base.copy()
            for c, (x, y) in zip(cl, pos): a[y:y+h, x:x+w] = c[i % 96 % len(c)]
            out.w(a)
    out.close()
def attack():
    tw, th = 512, 288; units = (('pulse_bot', 6.7), ('rhino_beetle', 2.8)); items = []
    for s, g in units:
        items.append((f"{s}: today's", f'{RAW}/{s}_attack.mp4', g))
        items += [(f'{s} {v}, take {k}', f'{D}/clips/{s}_attack_{v}_take{k}.mp4', g) for v in ('V1', 'V2') for k in (1, 2)]
    W, H = 5 * tw, 46 + 2 * (th + 26); fps = 60; out = Out(f'{D}/attack_compare.mp4', W, H, fps)
    cl = [load(p, tw, th) for _, p, _ in items]
    for game, secs, t in ((False, 8, 'filmed speed'), (True, 8, 'game speed: pulse_bot 6.7x, rhino_beetle 2.8x, firing without pause')):
        base, pos = grid(10, 5, tw, th, W, H, [i[0] for i in items], f'attack: {t}')
        for i in range(secs * fps):
            a = base.copy()
            for c, (x, y), it in zip(cl, pos, items):
                a[y:y+th, x:x+tw] = c[int(i / fps * FPS * (it[2] if game else 1)) % len(c)]
            out.w(a)
    out.close()
if __name__ == '__main__':
    def s90(kf):  # tile size at which the keyframe's subject is 90 px high
        a = np.asarray(Image.open(kf).getchannel('A')) > 40; r = np.flatnonzero(a.any(1)); k = 90 * a.shape[0] / (r[-1] - r[0] + 1)
        return (round(k * 16 / 9 / 2) * 2, round(k / 2) * 2)
    K = os.path.join(RAW, '../keyframes_g3/')
    walk('rhino_beetle', 4, s90(K + 'rhino_beetle_walk.png')); walk('razor_mantis', 3, s90(K + 'razor_mantis_walk.png')); attack()
