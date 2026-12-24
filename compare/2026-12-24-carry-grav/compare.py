"""Comparison video of the Levitation Drone's new loads: today's walk, minerals (2 takes) and gas (2 takes), looped three
times per part. Usage: compare.py <this dir> <raw/videos_g3 dir>. Parts: half clip size, then the drone about 50 px high.
Nothing is redrawn or interpolated."""
import os, sys, numpy as np
from PIL import Image
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../2026-12-21-demo'))
from compare import D, RAW, Out, grid, load
slug = 'grav_harvester'
items = [("today's walk, no load", f'{RAW}/{slug}_walk.mp4')]
items += [(f'{n}, take {k}', f'{D}/clips/{slug}-{n}_walk_take{k}.mp4') for n in ('minerals', 'gas') for k in (1, 2)]
a = np.asarray(Image.open(f'{RAW}/../keyframes_g3/{slug}_walk.png').getchannel('A')) > 40; r = np.flatnonzero(a.any(1))
k = 50 * a.shape[0] / (r[-1] - r[0] + 1); small = (round(k * 16 / 9 / 2) * 2, round(k / 2) * 2)
W, H = 3 * 640, 46 + 2 * 386; out = Out(f'{D}/carry_compare_{slug}.mp4', W, H, 48)
for (w, h), name in (((640, 360), 'half clip size'), (small, 'worker about 50 px high (estimated battle size)')):
    cl = [load(p, w, h) for _, p in items]
    base, pos = grid(5, 3, w, h, W, H, [l for l, _ in items], f'{slug}: filmed speed, {name}')
    for i in range(3 * 96 * 2):
        f = base.copy()
        for c, (x, y) in zip(cl, pos): f[y:y+h, x:x+w] = c[i // 2 % len(c)]
        out.w(f)
out.close()
