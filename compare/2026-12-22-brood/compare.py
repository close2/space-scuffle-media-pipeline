"""brood_compare.mp4. Usage: compare.py <this dir> <raw/videos_g3>. First part: filmed speed. Second part: the attack tiles at game
speed (4 s clip in 1.8 s). Tiles are the clips' own frames, scaled and labelled only."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../2026-12-21-demo'))
from compare import D, RAW, Out, grid, load
S = 'spore_matriarch'; c = lambda n: f'{D}/clips/{S}_{n}.mp4'; items = []
for s in ('idle', 'walk'):
    items += [(f"{s}: today's", f'{RAW}/{S}_{s}.mp4')] + [(f'{s} {v}, take {k}', c(f'{s}_{v}_take{k}')) for v in ('front', 'wings') for k in (1, 2)]
items += [("attack: today's", f'{RAW}/{S}_attack.mp4'), ('attack front, worm, take 1', c('attack_front-worm_take1')), ('attack front, worm, take 2 (faulty)', c('attack_front-worm_take2')),
          ('attack wings, take 1', c('attack_wings_take1')), ('attack wings, take 2', c('attack_wings_take2')),
          ('attack front, bud', c('attack_front-bud_take1'))] + [(f'{s} back (dropped by the owner)', c(f'{s}_strings_take1')) for s in ('idle', 'walk', 'attack')]
F = {'idle wings, take 1', 'walk wings, take 2'}; items = [(l + (' (faulty)' if l in F else ''), p) for l, p in items]
w, h = 512, 288; W, H = 5 * w, 46 + 4 * (h + 26); out = Out(f'{D}/brood_compare.mp4', W, H, 48); cl = [load(p, w, h) for _, p in items]
for game in (False, True):
    base, pos = grid(len(items), 5, w, h, W, H, [l for l, _ in items], 'spore_matriarch: ' + ('attacks at GAME speed (1.8 s), the rest as filmed' if game else 'filmed speed'))
    for i in range(12 * 48):
        f = base.copy()
        for k, (x, y), (l, _) in zip(cl, pos, items):
            f[y:y+h, x:x+w] = k[int(i / 48 * 24 * (4 / 1.8 if game and l.startswith('attack') else 1)) % len(k)]
        out.w(f)
out.close()
