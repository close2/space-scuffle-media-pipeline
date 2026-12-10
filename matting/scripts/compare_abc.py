#!/usr/bin/env python3
"""A/B/C comparison for one clip: metrics JSON, contact sheet, side-by-side webm, worst-edge crops.

A = matting_v3/out_grey/<clip> (BiRefNet + haze + decontamination, unchanged)
B = out/<clip>/B (MatAnyone 2 alpha + same decontamination, haze off)
C = out/<clip>/C (MatAnyone 2 alpha + haze + decontamination)
B2/C2 = the same with MatAnyone 2 run twice around the loop (--loops 2).
Usage: python -I compare_abc.py <clip> [variant ...]   (default: B C B2 C2; A is always included)
"""
import json, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import cv2
import numpy as np
from scipy import ndimage as ndi
import pipeline_alpha as P

VQ = ROOT.parent
c = sys.argv[1]
VS = ["A"] + (sys.argv[2:] or ["B", "C", "B2", "C2"])
OTHER = VS[1:]
OUT = ROOT / "sheets" / c
OUT.mkdir(parents=True, exist_ok=True)
H, W = P.H, P.W

frames = P.decode(VQ / "pilot_v3_grey" / "videos" / f"{c}.mp4")
n = len(frames)
a_dir = VQ / "matting_v3" / "out_grey" / c
crop = json.loads((a_dir / "cache" / "crop.json").read_text())
subjA = P.temporal_smooth(P.feather_crop(np.load(a_dir / "cache" / "alpha_model.npy").astype(np.float32), crop))
rgba = {"A": np.load(a_dir / "cache" / "rgba.npy")}
subj = {"A": subjA}
for v in OTHER:
    rgba[v] = np.load(ROOT / "out" / c / v / "cache" / "rgba.npy")
    subj[v] = np.load(ROOT / "out" / c / v / "cache" / "subject_alpha.npy").astype(np.float32)
alpha = {v: rgba[v][..., 3].astype(np.float32) / 255 for v in VS}
logA = json.loads((a_dir / "log.json").read_text())
B_lin = np.asarray(logA["backdrop_lin"], np.float32)
labB = P.lin_to_oklab(B_lin[None])[0]

# ---- static-source mask per consecutive pair (luma change < 1.5/255 after blur, eroded 2 px)
luma = (frames @ np.array([0.2126, 0.7152, 0.0722], np.float32))
static = np.zeros((n, H, W), bool)  # static[t] refers to pair (t-1, t); static[0] = pair (n-1, 0) seam
for t in range(n):
    d = np.abs(cv2.GaussianBlur(luma[t], (0, 0), 1.0) - cv2.GaussianBlur(luma[t - 1], (0, 0), 1.0))
    static[t] = cv2.erode((d < 1.5 / 255).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0


def band(a):
    return cv2.dilate(((a > 0.02) & (a < 0.98)).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0


m = {v: {} for v in VS}
# common edge band (union over variants, either frame of the pair) so variants are judged on the same pixels
fl_edge = {v: [] for v in VS}; fl_all = {v: [] for v in VS}; fl_map = {v: np.zeros((H, W), np.float32) for v in VS}
cons = {v: [] for v in VS}
for t in range(1, n):
    bd = np.zeros((H, W), bool)
    anyv = np.zeros((H, W), bool)
    for v in VS:
        bd |= band(alpha[v][t]) | band(alpha[v][t - 1])
        anyv |= (alpha[v][t] > 0.02) | (alpha[v][t - 1] > 0.02)
    e = bd & static[t]
    s = anyv & static[t]
    for v in VS:
        d = np.abs(alpha[v][t] - alpha[v][t - 1])
        fl_edge[v].append(float(d[e].mean()) if e.any() else np.nan)
        fl_all[v].append(float(d[s].mean()) if s.any() else np.nan)
        fl_map[v] += np.where(e, d, 0)
        cons[v].append(float(d[anyv].mean()))
static_frac = float(np.mean([static[t].mean() for t in range(1, n)]))

# ---- effect region: A's haze-only pixels (A final alpha > 0.03 where A's subject alpha < 0.3)
E = (alpha["A"] > 0.03) & (subjA < 0.3)
massA = float(alpha["A"][E].sum())
for v in VS:
    mv = m[v]
    mv["flicker_edge_static"] = float(np.nanmean(fl_edge[v]))
    mv["flicker_all_static"] = float(np.nanmean(fl_all[v]))
    mv["effect_survival_vs_A"] = float(alpha[v][E].sum() / max(massA, 1e-6))
    mv["effect_subject_alpha_mass_vs_A"] = float(subj[v][E].sum() / max(massA, 1e-6))
    # seam: frame 95 -> frame 0 vs typical consecutive change
    anyv = (alpha[v][0] > 0.02) | (alpha[v][-1] > 0.02)
    seam = float(np.abs(alpha[v][0] - alpha[v][-1])[anyv].mean())
    mv["loop_seam"] = seam
    mv["loop_seam_ratio"] = seam / float(np.median(cons[v]))
    # fringe, holes, softness on 12 sampled frames
    fr, ho, lost, extra, soft = [], [], [], [], []
    for t in np.linspace(0, n - 1, 12).astype(int):
        a = alpha[v][t]
        solid = a >= 0.9
        dout = ndi.distance_transform_edt(~solid)
        ring = (a > 0.02) & (a < 0.9) & (dout <= 3)
        if ring.any():
            F = P.srgb_to_linear(rgba[v][t][..., :3] / 255.0)
            dl = np.linalg.norm(P.lin_to_oklab(F[ring]) - labB, axis=-1)
            w = a[ring]
            fr.append(float(np.sum(w * (dl < 0.03)) / np.sum(w)))
            per = (cv2.morphologyEx((a > 0.5).astype(np.uint8), cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)) > 0).sum() / 2
            soft.append(float(((a > 0.02) & (a < 0.98)).sum() / max(per, 1)))
        inside = cv2.erode(ndi.binary_fill_holes(a > 0.5).astype(np.uint8), np.ones((7, 7), np.uint8)) > 0
        ho.append(float((a[inside] < 0.5).mean()) if inside.any() else 0.0)
        coreA = cv2.erode((subjA[t] > 0.9).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
        lost.append(float((a[coreA] < 0.5).mean()) if coreA.any() else 0.0)
        nearA = cv2.dilate((alpha["A"][t] > 0.05).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
        extra.append(float(((a > 0.5) & ~nearA).sum() / max((alpha["A"][t] > 0.5).sum(), 1)))
    # veil: alpha mass far (>4 px) from anything A keeps, per frame, frames 0-5 vs the rest (first-frame transient)
    veil = []
    for t in range(n):
        farA = cv2.dilate((alpha["A"][t] > 0.01).astype(np.uint8), np.ones((9, 9), np.uint8)) == 0
        veil.append(float(alpha[v][t][farA].sum()))
    mv["veil_px_f0_5"] = float(np.mean(veil[:6])); mv["veil_px_f6_end"] = float(np.mean(veil[6:]))
    mv.update(edge_fringe_backdroplike=float(np.mean(fr)), holes_inside=float(np.mean(ho)),
              lost_vs_A_core=float(np.mean(lost)), extra_vs_A=float(np.mean(extra)), edge_softness_px=float(np.mean(soft)))
info = dict(clip=c, n=n, static_pair_frac=static_frac, effect_region_px_per_frame=float(E.sum() / n), metrics=m)
(OUT / f"metrics_{'_'.join(VS)}.json").write_text(json.dumps(info, indent=1))
print(json.dumps(info))

# ---- visuals
x0, y0, x1, y1 = P.subject_bbox(np.concatenate([rgba[v][::8] for v in VS]))
SP = np.asarray(P.SPACE, np.float32)


def space_bg(h, w):
    yy, xx = np.mgrid[0:h, 0:w]
    r = np.hypot((yy - h / 2) / h, (xx - w / 2) / w)
    bg = SP * (1.5 - 1.2 * r[..., None])
    rng = np.random.default_rng(7)
    for _ in range(h * w // 2500):
        bg[rng.integers(0, h), rng.integers(0, w)] = 0.45
    return bg


bgS = space_bg(y1 - y0, x1 - x0)
ck = P.checker(y1 - y0, x1 - x0)
hz_area = (E.reshape(n, -1).sum(1))
idx = sorted(set(list(np.linspace(0, n - 1, 4).astype(int)[:3]) + [int(np.argmax(hz_area))]))
th = 250
rows = []
for t in idx:
    tiles = [P.label(P.fit_tile(np.round(frames[t, y0:y1, x0:x1] * 255).astype(np.uint8), th), f"src f{t}")]
    for v in VS:
        tiles.append(P.label(P.fit_tile(P.comp_over(rgba[v][t, y0:y1, x0:x1], bgS), th), f"{v} dark"))
    for v in VS:
        tiles.append(P.label(P.fit_tile(P.comp_over(rgba[v][t, y0:y1, x0:x1], ck), th), f"{v} checker"))
    for v in VS:
        al = rgba[v][t, y0:y1, x0:x1, 3]
        tiles.append(P.label(P.fit_tile(np.dstack([al] * 3), th), f"{v} alpha"))
    rows.append(np.hstack(tiles))
head = np.full((28, rows[0].shape[1], 3), 24, np.uint8)
cv2.putText(head, f"{c}: A=BiRefNet pipeline  B=MA2+decon (no haze)  C=MA2+haze+decon  (2 = MA2 two passes round the loop)", (8, 20),
            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1, cv2.LINE_AA)
cv2.imwrite(str(OUT / f"{c}_sheet_{'_'.join(VS)}.png"), cv2.cvtColor(np.vstack([head] + rows), cv2.COLOR_RGB2BGR))

# worst-edge crops: 96x96 window with the largest summed static-edge flicker, per variant
crops = []
for v in VS:
    s = cv2.boxFilter(fl_map[v], -1, (96, 96), normalize=False)
    cy, cx = np.unravel_index(np.argmax(s), s.shape)
    cy, cx = int(np.clip(cy, 48, H - 48)), int(np.clip(cx, 48, W - 48))
    win = (slice(cy - 48, cy + 48), slice(cx - 48, cx + 48))
    t = int(np.argmax([(np.abs(alpha[v][k] - alpha[v][k - 1])[win] * static[k][win]).sum() for k in range(1, n)])) + 1
    row = [P.label(cv2.resize(np.round(frames[t, cy - 48:cy + 48, cx - 48:cx + 48] * 255).astype(np.uint8), (288, 288), interpolation=cv2.INTER_NEAREST), f"worst {v}: f{t} ({cx},{cy}) src")]
    for u in VS:
        sub = rgba[u][t, cy - 48:cy + 48, cx - 48:cx + 48]
        row.append(P.label(cv2.resize(P.comp_over(sub, space_bg(96, 96)), (288, 288), interpolation=cv2.INTER_NEAREST), f"{u} dark"))
        da = np.abs(alpha[u][t] - alpha[u][t - 1])[win] * static[t][win]
        g = np.round(np.clip(da * 8, 0, 1) * 255).astype(np.uint8)
        mov = (~static[t][win]).astype(np.uint8) * 60  # moving pixels (not scored) tinted blue
        row.append(P.label(cv2.resize(np.dstack([g, g, np.maximum(g, mov)]), (288, 288), interpolation=cv2.INTER_NEAREST), f"{u} static|da|x8"))
    crops.append(np.hstack(row))
cv2.imwrite(str(OUT / f"{c}_worst_edges_{'_'.join(VS)}.png"), cv2.cvtColor(np.vstack(crops), cv2.COLOR_RGB2BGR))

# side-by-side animation A|B|C over dark space, half size, VP9 webm
hh, ww = (y1 - y0) // 2 * 2, (x1 - x0) // 2 * 2
sc = min(1.0, 420 / max(hh, ww))
tw, tht = int(ww * sc) // 2 * 2, int(hh * sc) // 2 * 2
cmd = ["ffmpeg", "-y", "-nostdin", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{tw * len(VS)}x{tht + 24}",
       "-r", "24", "-i", "-", "-c:v", "libvpx-vp9", "-pix_fmt", "yuv420p", "-b:v", "0", "-crf", "30", "-row-mt", "1",
       str(OUT / f"{c}_{'_'.join(VS)}.webm")]
p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
for loop in range(2):
    for t in range(n):
        tiles = []
        for v in VS:
            img = cv2.resize(P.comp_over(rgba[v][t, y0:y0 + hh, x0:x0 + ww], bgS[:hh, :ww]), (tw, tht), interpolation=cv2.INTER_AREA)
            img = np.vstack([np.full((24, tw, 3), 24, np.uint8), img])
            cv2.putText(img, v, (6, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1, cv2.LINE_AA)
            tiles.append(img)
        p.stdin.write(np.hstack(tiles).tobytes())
p.stdin.close(); p.wait()
print("sheets in", OUT)
