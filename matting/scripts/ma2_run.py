#!/usr/bin/env python3
"""Run MatAnyone 2 (pinned clone in ../src_dl/repo, verified weights) on one 1280x720 clip, CPU only.

Usage (always with python -I):  ma2_run.py <in.mp4> <first_frame_mask.png|npy> <out.npy> [--fp bf16|fp32]
        [--max-size N] [--warmup 10] [--frames N] [--threads 20]
Writes alpha as float16 (n,H,W) npy plus <out>.json with timing. Mirrors inference_matanyone2.py of the repo:
mask dilate(10)->erode(10) (both fixed kernels, no randomness since min==max), 10 warm-up steps on frame 0.
Frames are decoded with the same accurate BT.601 path as matting_v3/pipeline.py.
"""
import argparse, json, resource, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src_dl" / "repo"))

import cv2
import numpy as np
import torch
import torch.nn.functional as F

W, H = 1280, 720


def decode(path):
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-i", str(path), "-an", "-sn",
           "-vf", "scale=in_color_matrix=bt601:in_range=tv:out_range=pc:flags=spline+accurate_rnd+full_chroma_int",
           "-f", "rawvideo", "-pix_fmt", "rgb48le", "-"]
    raw = subprocess.check_output(cmd)
    n = len(raw) // (W * H * 6)
    return np.frombuffer(raw[: n * W * H * 6], np.uint16).reshape(n, H, W, 3).astype(np.float32) / 65535.0


def load_model(threads):
    torch.set_num_threads(threads)
    from hydra import compose, initialize_config_dir
    from omegaconf import open_dict
    from matanyone2.model.matanyone2 import MatAnyone2
    from matanyone2.inference.inference_core import InferenceCore
    with initialize_config_dir(version_base="1.3.2", config_dir=str(ROOT / "src_dl/repo/matanyone2/config"),
                               job_name="ma2"):
        cfg = compose(config_name="eval_matanyone_config")
    with open_dict(cfg):
        cfg["weights"] = str(ROOT / "weights_dl" / "matanyone2.pth")
        cfg.model["pretrained_resnet"] = False  # ImageNet init is overwritten by the checkpoint; do not download it
    net = MatAnyone2(cfg, single_object=True).to("cpu").eval()
    sd = torch.load(cfg.weights, map_location="cpu", weights_only=True)  # untrusted file: tensors only
    net.load_weights(sd)
    return InferenceCore(net, cfg=net.cfg, device=torch.device("cpu"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("inp"); ap.add_argument("mask"); ap.add_argument("out")
    ap.add_argument("--fp", default="fp32", choices=["fp32", "bf16"])
    ap.add_argument("--max-size", type=int, default=-1)
    ap.add_argument("--warmup", type=int, default=10)
    ap.add_argument("--frames", type=int, default=0)
    ap.add_argument("--threads", type=int, default=20)
    ap.add_argument("--loops", type=int, default=1, help="passes around the (seamlessly looping) clip; outputs of the last pass are kept, so frame 0 is predicted with memory from frame n-1")
    a = ap.parse_args()
    t0 = time.time()
    frames = decode(a.inp)
    if a.frames:
        frames = frames[: a.frames]
    n = len(frames)
    m = np.load(a.mask) if a.mask.endswith(".npy") else cv2.imread(a.mask, cv2.IMREAD_GRAYSCALE)
    m = ((m > 127) if m.dtype == np.uint8 else (m > 0.5)).astype(np.float32)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (10, 10))
    m = cv2.dilate(m, k) * 255  # == repo gen_dilate(.,10,10)
    m = cv2.erode((m == 255).astype(np.float32), k) * 255  # == repo gen_erosion(.,10,10)
    proc = load_model(a.threads)
    vid = torch.from_numpy(frames).permute(0, 3, 1, 2).contiguous()  # n,3,H,W in [0,1]
    mask = torch.from_numpy(m)
    h, w = H, W
    if a.max_size > 0 and min(H, W) > a.max_size:
        h, w = int(H / min(H, W) * a.max_size), int(W / min(H, W) * a.max_size)
        vid = F.interpolate(vid, size=(h, w), mode="area")
        mask = F.interpolate(mask[None, None], size=(h, w), mode="nearest")[0, 0]
    out = np.zeros((n, H, W), np.float16)
    ctx = torch.autocast("cpu", dtype=torch.bfloat16, enabled=(a.fp == "bf16"))
    t1 = time.time()
    steps = [0] * (a.warmup + 1) + list(range(1, n)) + list(range(n)) * (a.loops - 1)  # warm-up on frame 0, then frames 1..n-1, then extra loops
    per = []
    with torch.inference_mode(), ctx:
        for si, fi in enumerate(steps):
            ts = time.time()
            img = vid[fi].float()
            if si == 0:
                proc.step(img, mask, objects=[1])
                prob = proc.step(img, first_frame_pred=True)
            elif si <= a.warmup:
                prob = proc.step(img, first_frame_pred=True)
            else:
                prob = proc.step(img)
            pha = proc.output_prob_to_mask(prob).float()
            if si >= a.warmup + (a.loops - 1) * n:  # keep only the last pass
                if (h, w) != (H, W):
                    pha = F.interpolate(pha[None, None], size=(H, W), mode="bilinear", align_corners=False)[0, 0]
                out[fi] = np.clip(pha.numpy(), 0, 1).astype(np.float16)
            per.append(time.time() - ts)
            if si % 12 == 0:
                print(f"  step {si}/{len(steps)} frame {fi} {np.mean(per):.2f}s/step", flush=True)
    t2 = time.time()
    np.save(a.out, out)
    log = dict(input=a.inp, mask=a.mask, fp=a.fp, proc_size=[h, w], warmup=a.warmup, loops=a.loops, n=n, steps=len(steps),
               sec_per_step=(t2 - t1) / len(steps), sec_per_output_frame=(t2 - t1) / n, model_total_sec=t2 - t1,
               total_sec=time.time() - t0, peak_rss_gb=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6,
               threads=a.threads, mask_area_px=int((m > 0).sum()))
    Path(a.out).with_suffix(".json").write_text(json.dumps(log, indent=1))
    print(json.dumps(log), flush=True)


if __name__ == "__main__":
    main()
