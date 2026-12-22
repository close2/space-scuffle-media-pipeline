"""Second round (G, H, I) of the run comparison, next to today's walk and B. Usage as compare.py.
Four parts: filmed speed and double speed, at half clip size and with the unit about 90 px high. Double speed only
shows the clip's own frames twice as fast; nothing is redrawn or interpolated."""
import os, sys, numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from compare import D, RAW, Out, grid, load
T = {'G': 'G: faster + body moves', 'H': 'H: G, body set free', 'I': 'I: H, galloping'}
for slug in ('rhino_beetle', 'razor_mantis'):
    items = [("A: today's walk", f'{RAW}/{slug}_walk.mp4'), ('B: first round, take 1', f'{D}/clips/{slug}_walk_B_take1.mp4')]
    items += [(f'{T[v]}, take {k}', f'{D}/clips/{slug}_walk_{v}_take{k}.mp4') for v in 'GHI' for k in (1, 2)]
    a = np.asarray(Image.open(f'{RAW}/../keyframes_g3/{slug}_walk.png').getchannel('A')) > 40; r = np.flatnonzero(a.any(1))
    k = 90 * a.shape[0] / (r[-1] - r[0] + 1); small = (round(k * 16 / 9 / 2) * 2, round(k / 2) * 2)
    W, H = 4 * 640, 46 + 2 * 386; out = Out(f'{D}/walk_compare2_{slug}.mp4', W, H, 48)
    for (w, h), name in (((640, 360), 'half clip size'), (small, 'unit about 90 px high (estimated battle size)')):
        cl = [load(p, w, h) for _, p in items]
        for speed in (1, 2):
            base, pos = grid(8, 4, w, h, W, H, [l for l, _ in items], f'{slug}: {"filmed" if speed == 1 else "DOUBLE"} speed, {name}')
            for i in range(8 * 48):
                f = base.copy()
                for c, (x, y) in zip(cl, pos): f[y:y+h, x:x+w] = c[i * speed // 2 % len(c)]
                out.w(f)
    out.close()
