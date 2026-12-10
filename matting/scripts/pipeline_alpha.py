#!/usr/bin/env python3
"""COPY of matting_v3/pipeline.py for the MatAnyone 2 trial: --alpha-npy swaps the subject-alpha source
(no BiRefNet, no crop feather; --tsmooth applies the original 3-tap smoothing, off by default for external alpha).
Also saves cache/subject_alpha.npy and cache/haze.npy for metrics.

Matting pipeline v3: generated sprite clip (flat backdrop) -> RGBA clip without backdrop fringes.

Usage: pipeline.py <in.mp4> <out_dir> [--choke 1.0] [--res 768] [--no-haze] [--frames N]

Stages
  1. decode   ffmpeg, BT.601 limited -> RGB48 with full-chroma-interpolated spline upsampling.
  2. backdrop per-frame robust quadratic surface fit (linear RGB) to the frame border, smoothed in time;
              noise floor = p99.5 of the OKLab distance of border inliers to that surface.
  3. subject  BiRefNet-matting (CPU) on a square crop around the subject; motion-gated 3-tap temporal smoothing.
              Cached in <out_dir>/cache/alpha_model.npy so post-processing can be re-tuned without re-inference.
  4. haze     per-pixel "minimum alpha" that explains C as a mix of the known backdrop B and SOME colour in
              [0,1]^3 (linear light), gated by a soft OKLab-distance ramp above the noise floor, kept only for
              components touching the (dilated) subject.
  5. combine  a = max(a_subject, a_haze); known-background decontamination F = (C - (1-a) B) / a in linear light;
              residual-hue clamp (remove backdrop-chroma excess vs. the subject core) on the edge ring; alpha choke;
              RGB of transparent pixels filled from the nearest visible pixel (so 4:2:0 alpha video does not bleed).
  6. output   VP9 yuva420p webm, premultiplied PNGs for 4 frames, preview sheet (dark/bright/checker/bubble).
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import cv2
import numpy as np
from scipy import ndimage as ndi

W, H, FPS = 1280, 720, 24

# ----------------------------------------------------------------------------------------------- colour


def srgb_to_linear(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4).astype(np.float32)


def linear_to_srgb(c):
    c = np.clip(c, 0.0, 1.0)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(c, 1 / 2.4) - 0.055).astype(np.float32)


_M1 = np.array([[0.4122214708, 0.5363325363, 0.0514459929],
                [0.2119034982, 0.6806995451, 0.1073969566],
                [0.0883024619, 0.2817188376, 0.6299787005]], np.float32)
_M2 = np.array([[0.2104542553, 0.7936177850, -0.0040720468],
                [1.9779984951, -2.4285922050, 0.4505937099],
                [0.0259040371, 0.7827717662, -0.8086757660]], np.float32)
_M2I = np.linalg.inv(_M2).astype(np.float32)
_M1I = np.linalg.inv(_M1).astype(np.float32)


def lin_to_oklab(lin):
    lms = np.cbrt(np.maximum(lin @ _M1.T, 0.0))
    return (lms @ _M2.T).astype(np.float32)


def oklab_to_lin(lab):
    lms = (lab @ _M2I.T) ** 3
    return (lms @ _M1I.T).astype(np.float32)


# ----------------------------------------------------------------------------------------------- decode/encode


def decode(path: Path) -> np.ndarray:
    """Return (n, H, W, 3) float32 sRGB in [0,1]."""
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-i", str(path), "-an", "-sn",
           "-vf", "scale=in_color_matrix=bt601:in_range=tv:out_range=pc:flags=spline+accurate_rnd+full_chroma_int",
           "-f", "rawvideo", "-pix_fmt", "rgb48le", "-"]
    raw = subprocess.check_output(cmd)
    n = len(raw) // (W * H * 6)
    return (np.frombuffer(raw[: n * W * H * 6], np.uint16).reshape(n, H, W, 3).astype(np.float32) / 65535.0)


def decode_webm_rgba(path: Path) -> np.ndarray:
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-c:v", "libvpx-vp9", "-i", str(path), "-f", "rawvideo",
           "-pix_fmt", "rgba", "-"]
    raw = subprocess.check_output(cmd)
    n = len(raw) // (W * H * 4)
    return np.frombuffer(raw[: n * W * H * 4], np.uint8).reshape(n, H, W, 4)


def encode_webm(frames_rgba: np.ndarray, out: Path) -> None:
    cmd = ["ffmpeg", "-y", "-nostdin", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-b:v", "0", "-crf", "24",
           "-auto-alt-ref", "0", "-deadline", "good", "-cpu-used", "2", "-row-mt", "1", str(out)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in frames_rgba:
        p.stdin.write(np.ascontiguousarray(f).tobytes())
    p.stdin.close()
    if p.wait() != 0:
        raise RuntimeError(f"ffmpeg webm encode failed: {out}")


# ----------------------------------------------------------------------------------------------- backdrop


def _poly_basis(x, y):
    return np.stack([np.ones_like(x), x, y, x * y, x * x, y * y], -1)


def fit_backdrop(frames_lin: np.ndarray, strip: int = 40):
    """Per-frame robust quadratic surface fit to border strips. Returns coeffs (n,6,3) and border mask."""
    yy, xx = np.mgrid[0:H, 0:W]
    border = np.zeros((H, W), bool)
    border[:strip], border[-strip:], border[:, :strip], border[:, -strip:] = True, True, True, True
    sub = border & ((yy % 3 == 0) & (xx % 3 == 0))
    bx, by = (xx[sub] / W - 0.5) * 2, (yy[sub] / H - 0.5) * 2
    A = _poly_basis(bx, by)
    coeffs = []
    for f in frames_lin:
        c = f[sub]
        keep = np.ones(len(c), bool)
        for _ in range(3):
            sol, *_ = np.linalg.lstsq(A[keep], c[keep], rcond=None)
            r = np.linalg.norm(c - A @ sol, axis=1)
            mad = np.median(r[keep]) + 1e-5
            keep = r < max(4.0 * 1.4826 * mad, 0.004)
        coeffs.append(sol)
    coeffs = np.array(coeffs, np.float32)
    # temporal median (9 frames) against flicker of the fit
    sm = np.stack([np.median(coeffs[max(0, i - 4): i + 5], axis=0) for i in range(len(coeffs))])
    return sm, border


def backdrop_surface(coef):
    yy, xx = np.mgrid[0:H, 0:W]
    A = _poly_basis((xx / W - 0.5) * 2, (yy / H - 0.5) * 2).astype(np.float32)
    return np.clip(A @ coef, 0.0, 1.0)


# ----------------------------------------------------------------------------------------------- model


class Matter:
    def __init__(self, repo: str, res: int, threads: int):
        import torch
        from transformers import AutoModelForImageSegmentation
        torch.set_num_threads(threads)
        self.torch = torch
        self.res = res
        self.model = AutoModelForImageSegmentation.from_pretrained(repo, trust_remote_code=True).eval().float()
        self.mean = torch.tensor([0.485, 0.456, 0.406])[:, None, None]
        self.std = torch.tensor([0.229, 0.224, 0.225])[:, None, None]

    def __call__(self, img_srgb: np.ndarray) -> np.ndarray:
        """img (h,w,3) float sRGB -> alpha (h,w) float32."""
        torch = self.torch
        h, w = img_srgb.shape[:2]
        x = cv2.resize(img_srgb, (self.res, self.res), interpolation=cv2.INTER_AREA if h > self.res else cv2.INTER_CUBIC)
        x = (torch.from_numpy(x).permute(2, 0, 1) - self.mean) / self.std
        with torch.inference_mode():
            y = self.model(x[None].float())[-1].sigmoid()[0, 0].numpy()
        return np.clip(cv2.resize(y, (w, h), interpolation=cv2.INTER_CUBIC), 0, 1).astype(np.float32)


def crop_box(alphas_full, margin=0.14):
    m = np.max(alphas_full, axis=0) > 0.1
    ys, xs = np.nonzero(m)
    if len(xs) == 0:
        return 0, 0, W
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    side = int(max(x1 - x0, y1 - y0) * (1 + 2 * margin) + 48)
    side = max(side, 512)
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    return int(cx - side // 2), int(cy - side // 2), side


def extract_square(frame, bgcol, x0, y0, side):
    out = np.empty((side, side, 3), np.float32)
    out[:] = bgcol
    sx0, sy0 = max(x0, 0), max(y0, 0)
    sx1, sy1 = min(x0 + side, W), min(y0 + side, H)
    out[sy0 - y0: sy1 - y0, sx0 - x0: sx1 - x0] = frame[sy0:sy1, sx0:sx1]
    return out


def paste_square(alpha_sq, x0, y0, side):
    out = np.zeros((H, W), np.float32)
    sx0, sy0 = max(x0, 0), max(y0, 0)
    sx1, sy1 = min(x0 + side, W), min(y0 + side, H)
    out[sy0:sy1, sx0:sx1] = alpha_sq[sy0 - y0: sy1 - y0, sx0 - x0: sx1 - x0]
    return out


def bbox_pass(m, frames, bgcol_srgb):
    """Model on 5 letterboxed full frames -> square crop (x0, y0, side) around the subject."""
    n = len(frames)
    full = []
    for i in sorted(set(np.linspace(0, n - 1, 5).astype(int))):
        sq = extract_square(frames[i], bgcol_srgb, 0, (H - W) // 2, W)  # letterbox to square
        full.append(paste_square(m(sq), 0, (H - W) // 2, W))
    return crop_box(np.array(full))


def feather_crop(alpha, crop, px=32):
    """Fade model alpha to 0 towards crop-square edges that lie inside the frame, so effects reaching past the
    crop (explosions) do not end in a hard line; the haze alpha takes over there."""
    x0, y0, side = crop
    xx, yy = np.arange(W)[None, :], np.arange(H)[:, None]
    dist = np.full((H, W), 1e9, np.float32)
    if x0 > 0:
        dist = np.minimum(dist, xx - x0)
    if x0 + side < W:
        dist = np.minimum(dist, x0 + side - 1 - xx)
    if y0 > 0:
        dist = np.minimum(dist, yy - y0)
    if y0 + side < H:
        dist = np.minimum(dist, y0 + side - 1 - yy)
    return alpha * np.clip(dist / px, 0, 1)[None]


def run_model(frames, bgcol_srgb, args, cache: Path, log):
    crop_file = cache.with_name("crop.json")
    if cache.exists():
        a = np.load(cache).astype(np.float32)
        if len(a) == len(frames):
            log["model_cached"] = True
            if not crop_file.exists():  # caches from before crop.json existed: redo the (deterministic) bbox pass
                crop_file.write_text(json.dumps(list(bbox_pass(Matter(args.model, args.res, args.threads), frames, bgcol_srgb))))
            log["crop"] = json.loads(crop_file.read_text())
            return feather_crop(a, log["crop"])
    m = Matter(args.model, args.res, args.threads)
    n = len(frames)
    t0 = time.time()
    x0, y0, side = bbox_pass(m, frames, bgcol_srgb)
    log["crop"] = [x0, y0, side]
    crop_file.write_text(json.dumps(log["crop"]))
    out = np.zeros((n, H, W), np.float32)
    t1 = time.time()
    for i in range(n):
        out[i] = paste_square(m(extract_square(frames[i], bgcol_srgb, x0, y0, side)), x0, y0, side)
        if i % 12 == 0:
            print(f"  model frame {i}/{n}  {(time.time() - t1) / (i + 1):.2f}s/frame", flush=True)
    log["model_sec_per_frame"] = (time.time() - t1) / n
    log["model_bbox_pass_sec"] = t1 - t0
    # warn if subject touches crop edge
    edge = np.concatenate([out[:, max(y0, 0), :].ravel(), out[:, min(y0 + side, H) - 1, :].ravel()])
    log["crop_edge_alpha_max"] = float(edge.max()) if y0 > 0 or y0 + side < H else 0.0
    np.save(cache, out.astype(np.float16))
    return feather_crop(out, log["crop"])


def temporal_smooth(a, thr=0.2):
    out = a.copy()
    for i in range(1, len(a) - 1):
        p, c, nx = a[i - 1], a[i], a[i + 1]
        ok = (np.abs(p - c) < thr) & (np.abs(nx - c) < thr)
        out[i] = np.where(ok, 0.25 * p + 0.5 * c + 0.25 * nx, c)
    return out


# ----------------------------------------------------------------------------------------------- per-frame compose

G = {}


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / max(e1 - e0, 1e-6), 0, 1)
    return t * t * (3 - 2 * t)


def haze_raw(i):
    """Minimum alpha s.t. F=(C-(1-a)B)/a lies in [0,1]^3 (linear light), gated by OKLab distance above the floor."""
    C = srgb_to_linear(G["frames"][i])
    B = backdrop_surface(G["coef"][i])
    P = G["params"]
    d = np.linalg.norm(lin_to_oklab(C) - lin_to_oklab(B), axis=-1)
    up = np.where(C > B, (C - B) / np.maximum(1 - B, 1e-4), 0)
    dn = np.where(C < B, (B - C) / np.maximum(B, 1e-4), 0)
    amin = np.clip(np.max(np.maximum(up, dn), axis=-1), 0, 1)
    gate = smoothstep(P["d0"], P["d1"], cv2.GaussianBlur(d, (0, 0), 1.0))
    return cv2.GaussianBlur(amin * gate, (0, 0), 0.7).astype(np.float16)


def filter_haze(haze_all, alpha, reach, passes=2):
    """Keep haze components connected to the subject, or to haze kept in the previous frame (so smoke that drifts
    away from the subject is tracked). The clips loop, so the forward pass runs twice around the loop."""
    n = len(haze_all)
    out = np.zeros_like(haze_all)
    prev = np.zeros((H, W), bool)
    for p in range(passes):
        for i in range(n):
            h = haze_all[i].astype(np.float32)
            a_s = alpha[i]
            seed = ndi.binary_dilation(a_s > 0.5, iterations=reach) if a_s.max() > 0.5 else np.zeros((H, W), bool)
            seed |= ndi.binary_dilation(prev, iterations=4)
            lab, nl = ndi.label(h > 0.04)
            keep = np.zeros((H, W), bool)
            if nl:
                ids = np.unique(lab[seed & (lab > 0)])
                keep = np.isin(lab, ids[ids > 0])
            out[i] = np.where(keep, h, 0).astype(np.float16)
            prev = keep
    return out


def compose_frame(i):
    a_s = G["alpha"][i]
    C = srgb_to_linear(G["frames"][i])
    B = backdrop_surface(G["coef"][i])
    P = G["params"]
    labC, labB = lin_to_oklab(C), lin_to_oklab(B)
    d = np.linalg.norm(labC - labB, axis=-1)

    if P["haze"]:
        haze = G["haze"][i].astype(np.float32)
        # near the subject outline the model alpha is authoritative: fade haze in from edge_lo..edge_hi px
        # outside it, so haze does not re-grow the backdrop-contaminated rim the model (and the choke) removed
        if a_s.max() > 0.5:
            dout = ndi.distance_transform_edt(a_s <= 0.5)
            haze *= smoothstep(P["edge_lo"], P["edge_hi"], dout)
        haze[haze < 0.03] = 0
    else:
        haze = np.zeros_like(a_s)
    # holes: model alpha says "solid" but the pixel IS the backdrop colour (e.g. see-through wing membranes).
    # Only for chromatic backdrops; on a neutral grey backdrop grey metal would be punched out.
    if P["holes"]:
        a_s = a_s * smoothstep(P["d0"] - P["haze_margin"] * 0.5, P["d1"], d)
    a = np.maximum(a_s, haze)
    a[a < 0.01] = 0

    # --- known-background decontamination (linear light)
    ad = np.maximum(a, 0.05)[..., None]
    F = np.clip((C - (1 - a[..., None]) * B) / ad, 0, 1)
    F = np.where((a >= 0.995)[..., None], C, F)

    # --- residual-hue clamp on the edge ring (relative to the subject core)
    solid = a_s >= 0.98
    dist_in = ndi.distance_transform_edt(solid)
    ring = (a > 0) & (dist_in <= P["ring"])
    core = dist_in > P["ring"] + 2
    labF = lin_to_oklab(F)
    bab = labB[..., 1:]
    bnorm = np.linalg.norm(bab, axis=-1, keepdims=True)
    if core.any() and float(bnorm.mean()) > 0.02:
        u = bab / np.maximum(bnorm, 1e-6)
        _, (iy, ix) = ndi.distance_transform_edt(~core, return_indices=True)
        ref = labF[iy, ix]
        p = np.sum(labF[..., 1:] * u, -1)
        pr = np.where(haze > a_s, 0.0, np.sum(ref[..., 1:] * u, -1))
        hi = np.maximum(pr, 0.0) + 0.01   # no more backdrop chroma than the core (kills spill)
        lo = np.minimum(pr, 0.0) - 0.01   # no less either (kills complementary over-subtraction fringes)
        shift = np.where(ring, np.clip(p, lo, hi) - p, 0)
        labF[..., 1:] += shift[..., None] * u
        F = np.clip(oklab_to_lin(labF), 0, 1)

    # --- choke (fractional erosion by `choke` px)
    if P["choke"] > 0:
        k = P["choke"]
        er = cv2.erode(a, np.ones((3, 3), np.uint8))
        whole, frac = int(k), k - int(k)
        for _ in range(whole):
            a = cv2.erode(a, np.ones((3, 3), np.uint8))
        if frac:
            a = a * (1 - frac) + cv2.erode(a, np.ones((3, 3), np.uint8)) * frac
        del er
        a[a < 0.01] = 0

    # --- fill RGB under transparent pixels from nearest visible pixel
    vis = a > 0.1
    if vis.any():
        _, (iy, ix) = ndi.distance_transform_edt(~vis, return_indices=True)
        F = np.where(vis[..., None], F, F[iy, ix])
    rgb = np.round(linear_to_srgb(F) * 255).astype(np.uint8)
    rgba = np.dstack([rgb, np.round(a * 255).astype(np.uint8)])
    return rgba, np.where(haze > a_s + 0.02, haze, 0).astype(np.float16)  # haze-only part, for display


# ----------------------------------------------------------------------------------------------- previews

DARK, BRIGHT, SPACE = (0.006, 0.007, 0.010), (0.80, 0.80, 0.78), (0.004, 0.006, 0.018)


def comp_over(rgba_u8, bg_lin):
    """Composite straight RGBA (sRGB u8) over a linear background image/colour; returns sRGB u8."""
    F = srgb_to_linear(rgba_u8[..., :3] / 255.0)
    a = rgba_u8[..., 3:4] / 255.0
    bg = np.broadcast_to(np.asarray(bg_lin, np.float32), F.shape)
    return np.round(linear_to_srgb(F * a + bg * (1 - a)) * 255).astype(np.uint8)


def checker(h, w, s=16):
    yy, xx = np.mgrid[0:h, 0:w]
    c = ((yy // s + xx // s) % 2).astype(np.float32)
    v = srgb_to_linear(np.where(c > 0, 0.75, 0.45))
    return np.repeat(v[..., None], 3, -1)


def resize_rgba(rgba_u8, size):
    """Premultiplied-linear area resize of straight RGBA u8 to (w,h)."""
    F = srgb_to_linear(rgba_u8[..., :3] / 255.0)
    a = rgba_u8[..., 3:4] / 255.0
    pm = cv2.resize(np.dstack([F * a, a]), size, interpolation=cv2.INTER_AREA)
    a2 = pm[..., 3:4]
    F2 = np.where(a2 > 1e-4, pm[..., :3] / np.maximum(a2, 1e-4), 0)
    return np.dstack([np.round(linear_to_srgb(F2) * 255), np.round(np.clip(a2, 0, 1) * 255)]).astype(np.uint8)


def bubble(rgba_crop, diam=160, fill=0.86):
    h, w = rgba_crop.shape[:2]
    s = diam * fill / max(h, w)
    sp = resize_rgba(rgba_crop, (max(1, round(w * s)), max(1, round(h * s))))
    yy, xx = np.mgrid[0:diam, 0:diam]
    r = np.hypot(yy - diam / 2 + 0.5, xx - diam / 2 + 0.5) / (diam / 2)
    bg = np.asarray(SPACE, np.float32) * (1.3 - 0.5 * r[..., None] ** 2)
    rng = np.random.default_rng(3)
    for _ in range(14):
        bg[rng.integers(0, diam), rng.integers(0, diam)] = 0.5
    canvas = np.zeros((diam, diam, 4), np.uint8)
    oy, ox = (diam - sp.shape[0]) // 2, (diam - sp.shape[1]) // 2
    canvas[oy:oy + sp.shape[0], ox:ox + sp.shape[1]] = sp
    out = comp_over(canvas, bg)
    ring = (r > 0.97) & (r <= 1.0)
    out[ring] = (90, 160, 230)
    out[r > 1.0] = (24, 24, 28)
    return out


def label(img, text):
    img = img.copy()
    cv2.putText(img, text, (6, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 3, cv2.LINE_AA)
    cv2.putText(img, text, (6, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1, cv2.LINE_AA)
    return img


def fit_tile(img, th):
    h, w = img.shape[:2]
    return cv2.resize(img, (max(1, round(w * th / h)), th), interpolation=cv2.INTER_AREA)


def subject_bbox(rgba_all, margin=16):
    m = rgba_all[..., 3].max(axis=0) > 5
    ys, xs = np.nonzero(m)
    if len(xs) == 0:
        return 0, 0, W, H
    return max(xs.min() - margin, 0), max(ys.min() - margin, 0), min(xs.max() + margin, W), min(ys.max() + margin, H)


def preview_sheet(frames_srgb, rgba_all, haze_all, out_png, title):
    x0, y0, x1, y1 = subject_bbox(rgba_all)
    idx = list(np.linspace(0, len(rgba_all) - 1, 4).astype(int)[:3])
    hz_area = (haze_all > 0.03).reshape(len(haze_all), -1).sum(1)
    idx = sorted(set(idx + [int(np.argmax(hz_area))]))  # always show the frame with the most haze
    th = 260
    rows = []
    for i in idx:
        rgba = rgba_all[i, y0:y1, x0:x1]
        src = np.round(frames_srgb[i, y0:y1, x0:x1] * 255).astype(np.uint8)
        al = np.repeat(rgba[..., 3:4], 3, -1)
        hz = np.round(np.clip(haze_all[i, y0:y1, x0:x1].astype(np.float32), 0, 1) * 255).astype(np.uint8)
        hz = np.dstack([hz, hz // 2, np.zeros_like(hz)])
        hzal = np.maximum(al // 2, hz)
        tiles = [label(fit_tile(src, th), f"src f{i}"), label(fit_tile(hzal, th), "alpha (orange=haze)"),
                 label(fit_tile(comp_over(rgba, DARK), th), "dark"), label(fit_tile(comp_over(rgba, BRIGHT), th), "bright"),
                 label(fit_tile(comp_over(rgba, checker(*rgba.shape[:2])), th), "checker")]
        b = bubble(rgba)
        b1 = np.full((th, 170, 3), 24, np.uint8)
        b1[(th - 160) // 2:(th - 160) // 2 + 160, 5:165] = b
        tiles.append(label(b1, "bubble 1:1"))
        tiles.append(label(cv2.resize(b[30:130, 30:130], (th, th), interpolation=cv2.INTER_NEAREST), "bubble x2.6"))
        rows.append(np.hstack(tiles))
    wmax = max(r.shape[1] for r in rows)
    rows = [np.pad(r, ((0, 0), (0, wmax - r.shape[1]), (0, 0)), constant_values=24) for r in rows]
    head = np.full((28, wmax, 3), 24, np.uint8)
    cv2.putText(head, title, (8, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1, cv2.LINE_AA)
    cv2.imwrite(str(out_png), cv2.cvtColor(np.vstack([head] + rows), cv2.COLOR_RGB2BGR))


# ----------------------------------------------------------------------------------------------- metrics


def backdrop_residue(rgba_u8, B_lin, alpha_s=None, ring_px=3):
    """Alpha-weighted mean fraction of backdrop colour left in edge-ring pixels.

    For each ring pixel, project (F - F_core) onto (B - F_core) in OKLab; 0 = no backdrop contamination,
    1 = pixel colour equals the backdrop. F_core is the colour of the nearest deep-interior pixel."""
    a = rgba_u8[..., 3] / 255.0
    solid = a >= 0.98
    dist_in = ndi.distance_transform_edt(solid)
    core = dist_in > ring_px + 2
    ring = (a > 0.1) & (dist_in <= ring_px)
    if not core.any() or not ring.any():
        return float("nan")
    labF = lin_to_oklab(srgb_to_linear(rgba_u8[..., :3] / 255.0))
    labB = lin_to_oklab(np.broadcast_to(B_lin, labF.shape).astype(np.float32))
    _, (iy, ix) = ndi.distance_transform_edt(~core, return_indices=True)
    ref = labF[iy, ix]
    v = labB - ref
    vv = np.sum(v * v, -1)
    t = np.sum((labF - ref) * v, -1) / np.maximum(vv, 1e-4)
    ring &= vv > 0.08 ** 2  # only where core and backdrop differ clearly (else the projection is ill-conditioned)
    if not ring.any():
        return float("nan")
    w = a[ring]
    return float(np.sum(np.clip(t[ring], 0, 1) * w) / np.sum(w))


# ----------------------------------------------------------------------------------------------- main


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("inp", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--model", default="ZhengPeng7/BiRefNet-matting")
    ap.add_argument("--res", type=int, default=768)
    ap.add_argument("--threads", type=int, default=20)
    ap.add_argument("--choke", type=float, default=None,
                    help="alpha choke in px (default: 1.0 for chromatic backdrops, 0.5 for neutral grey)")
    ap.add_argument("--ring", type=int, default=3, help="edge ring width (px) for the hue clamp")
    ap.add_argument("--haze-reach", type=int, default=40, help="px: haze components must touch subject dilated by this")
    ap.add_argument("--haze-margin", type=float, default=0.012, help="OKLab dist above noise floor where haze starts")
    ap.add_argument("--haze-ramp", type=float, default=0.05, help="OKLab dist over which haze gate ramps to 1")
    ap.add_argument("--no-haze", action="store_true")
    ap.add_argument("--holes", choices=["auto", "on", "off"], default="auto",
                    help="punch backdrop-coloured holes the model filled (auto: only for chromatic backdrops)")
    ap.add_argument("--haze-edge", type=float, nargs=2, default=None,
                    help="px outside the subject outline over which haze fades in (default: 2 6 for chromatic "
                         "backdrops, where the rim is spill-lit; 0 0 for neutral grey, where the min-alpha restores "
                         "dark ink outlines the model softens)")
    ap.add_argument("--frames", type=int, default=0, help="limit frames (debug)")
    ap.add_argument("--alpha-npy", type=Path, default=None, help="external subject alpha (n,H,W) instead of BiRefNet")
    ap.add_argument("--tsmooth", action="store_true", help="apply 3-tap temporal smoothing to external alpha")
    ap.add_argument("--workers", type=int, default=12)
    args = ap.parse_args()

    out = args.out
    (out / "cache").mkdir(parents=True, exist_ok=True)
    (out / "png_premul").mkdir(exist_ok=True)
    log = {"input": str(args.inp), "model": args.model, "res": args.res}
    t0 = time.time()
    frames = decode(args.inp)
    if args.frames:
        frames = frames[: args.frames]
    n = len(frames)
    lin = srgb_to_linear(frames)
    coef, border = fit_backdrop(lin)
    # noise floor from border inliers
    ds = []
    for i in range(0, n, max(1, n // 12)):
        B = backdrop_surface(coef[i])
        d = np.linalg.norm(lin_to_oklab(lin[i][border]) - lin_to_oklab(B[border]), axis=-1)
        ds.append(d)
    ds = np.concatenate(ds)
    # robust floor: effects (smoke, sparks) may reach the border, so use median + 5 sigma(MAD), not a percentile
    med = float(np.median(ds))
    floor = med + 5.0 * 1.4826 * float(np.median(np.abs(ds - med)))
    log["noise_floor_p995_naive"] = float(np.percentile(ds, 99.5))
    Bmean = coef[:, 0, :].mean(0)
    log.update(backdrop_lin=Bmean.tolist(), backdrop_srgb8=np.round(linear_to_srgb(Bmean) * 255).astype(int).tolist(),
               backdrop_drift_lin=float(np.abs(coef[:, 0, :] - Bmean).max()), noise_floor_oklab=floor,
               backdrop_spatial_range_lin=float(np.ptp(backdrop_surface(coef[n // 2]).reshape(-1, 3), axis=0).max()))
    print(f"[{args.inp.name}] n={n} B={log['backdrop_srgb8']} floor={floor:.4f}", flush=True)

    if args.alpha_npy is not None:
        alpha = np.load(args.alpha_npy).astype(np.float32)[:n]
        log["alpha_source"] = str(args.alpha_npy)
        if args.tsmooth:
            alpha = temporal_smooth(alpha)
        log["tsmooth"] = bool(args.tsmooth)
    else:
        alpha = run_model(frames, linear_to_srgb(Bmean), args, out / "cache" / "alpha_model.npy", log)
        alpha = temporal_smooth(alpha)
    np.save(out / "cache" / "subject_alpha.npy", alpha.astype(np.float16))
    t1 = time.time()

    labB0 = lin_to_oklab(Bmean[None].astype(np.float32))[0]
    chroma_b = float(np.hypot(labB0[1], labB0[2]))
    log["backdrop_oklab_chroma"] = chroma_b
    chromatic = chroma_b > 0.05
    if args.choke is None:
        args.choke = 1.0 if chromatic else 0.5
    if args.haze_edge is None:
        args.haze_edge = (2.0, 6.0) if chromatic else (0.0, 0.0)
    log.update(choke=args.choke, haze_edge=list(args.haze_edge))
    G.update(frames=frames, alpha=alpha, coef=coef,
             params=dict(haze=not args.no_haze, d0=floor + args.haze_margin, d1=floor + args.haze_margin + args.haze_ramp,
                         haze_reach=args.haze_reach, ring=args.ring, choke=args.choke,
                         edge_lo=args.haze_edge[0], edge_hi=args.haze_edge[1], haze_margin=args.haze_margin,
                         holes=(args.holes == "on") or (args.holes == "auto" and chroma_b > 0.05)))
    log["holes"] = G["params"]["holes"]
    with Pool(args.workers) as pool:
        if not args.no_haze:
            hz = np.array(pool.map(haze_raw, range(n), chunksize=2))
            G["haze"] = filter_haze(hz, alpha, args.haze_reach)
            del hz
    with Pool(args.workers) as pool:  # new pool: workers fork after G["haze"] exists
        res = pool.map(compose_frame, range(n), chunksize=2)
    rgba = np.array([r[0] for r in res])
    haze = np.array([r[1] for r in res])
    # temporal smoothing of the haze part only (it is noisy; subject alpha already smoothed)
    log["compose_sec"] = time.time() - t1

    encode_webm(rgba, out / (args.inp.stem + ".webm"))
    for i in sorted(set(np.linspace(0, n - 1, 4).astype(int))):
        f = rgba[i].astype(np.float32)
        pm = np.dstack([np.round(f[..., :3] * f[..., 3:4] / 255), f[..., 3:4]]).astype(np.uint8)
        cv2.imwrite(str(out / "png_premul" / f"{args.inp.stem}_{i:03d}.png"), cv2.cvtColor(pm, cv2.COLOR_RGBA2BGRA))
    np.save(out / "cache" / "rgba.npy", rgba)
    np.save(out / "cache" / "haze.npy", haze)
    preview_sheet(frames, rgba, haze, out / f"{args.inp.stem}_preview.png", f"{args.inp.stem}  ({(args.alpha_npy.stem if args.alpha_npy else args.model.split('/')[-1])}, haze {'off' if args.no_haze else 'on'}, choke {args.choke})")
    resid = [backdrop_residue(rgba[i], Bmean) for i in range(0, n, max(1, n // 8))]
    log["backdrop_residue_new"] = float(np.nanmean(resid))
    log["haze_pixel_fraction"] = float((haze > 0.03).mean())
    log["total_sec"] = time.time() - t0
    (out / "log.json").write_text(json.dumps(log, indent=1))
    print(json.dumps(log), flush=True)


if __name__ == "__main__":
    main()
