# MatAnyone 2 vs BiRefNet: matting trial (2026-12-09)

Everything is in `/home/cl/scratch/video-qa/matanyone2/`. The original pipeline (`../matting_v3/pipeline.py`) and its
outputs were not modified. No change was made to the game repository.

**Recommendation: adopt the hybrid (variant C2).** Use MatAnyone 2, run twice round the loop, as the solid-subject
alpha. Keep the existing haze pass and linear-light decontamination for effects. Keep BiRefNet only for the
first-frame mask, or use the keyframe alpha once one exists. Do **not** use MatAnyone 2 alone (B/B2), because it
drops most effects. Reasons, costs and caveats are in §6.

## 1. Licence and owner decision
- MatAnyone 2 (code: https://github.com/pq-yang/MatAnyone2; weights: release v1.0.0 `matanyone2.pth`) is under the
  **S-Lab License 1.0**. It allows redistribution and use for **non-commercial purposes only**; commercial use
  needs permission from the authors (NTU S-Lab). A verbatim copy of the licence is in `licence_check/LICENSE.txt`.
  The weights have no licence of their own, so S-Lab 1.0 covers them too. The paper (arXiv 2512.11782) is CC BY 4.0,
  which covers the text only.
- **Owner decision (2026-12-09): the game is non-commercial, so S-Lab License 1.0 is acceptable.** This trial was
  run on that basis. Before adopting the model, record the licence next to the bake tooling. If the game ever becomes
  commercial, the MatAnyone 2 dependency, and possibly assets baked with it, must be revisited (ask the authors).
- The previous run stopped at the licence check; its report is replaced by this one.

## 2. Setup
| item | value |
|---|---|
| code | `src_dl/repo`, git clone pinned at `0079197acd6d16a741f71558809c06c586c579e0` (2026-07-27) |
| weights | `weights_dl/matanyone2.pth`, 141,429,115 bytes, **sha256 `5e9821e4…af5914` matches GitHub's release digest** (computed locally) |
| venv | `.venv`, Python 3.12, CPU torch 2.15.0+cpu / torchvision 0.29.2+cpu (same as matting_v3). Inference-only deps, full freeze in `requirements.lock.txt`: numpy, opencv-headless, scipy, omegaconf, hydra-core, huggingface_hub 0.36.2, imageio 2.25.0, Pillow, tqdm. **No gradio, PySide6, tensorboard, pycocotools or thinplate.** |
| own scripts | `scripts/` (outside the downloaded tree), always run with `python -I`. `torch.load(..., weights_only=True)`. |
| driver | `scripts/ma2_run.py`: re-implements the repo's `inference_matanyone2.py` loop. Mask dilate(10)→erode(10), 10 warm-up steps on frame 0, `cfg.model.pretrained_resnet=False`. |
| precision | **fp32**. The repo's script runs under CPU bf16 autocast. bf16 was 1.7× faster (0.77 vs 1.31 s/step) but changed 0.16 % of alpha pixels by more than 0.05 (max 0.997), so I used fp32. |
| resolution | **native 1280×720, no crop or downscale** (`--max_size` not used). Peak RSS 4.6 GB. |
| threads | 20 (`nice -n 10`), one model job at a time |

Untrusted-download notes:
- The first fp32 probe let torchvision fetch ImageNet ResNet-18/50 init weights from download.pytorch.org into
  `~/.cache/torch/hub` (the backbone is built with `pretrained=True` before the checkpoint overwrites it). Their
  sha256 prefixes matched the official file names (`5c106cde…`, `19c8e357…`). I deleted them and set
  `pretrained_resnet=False`; the output was bit-identical (max diff 0.0) and nothing else was downloaded.

## 3. Method
- **First-frame mask:** BiRefNet's cached frame-0 model alpha (`matting_v3/out_grey/<clip>/cache/alpha_model.npy`,
  before temporal smoothing), thresholded at **α > 0.5** (`scripts/make_mask.py`, `masks/<clip>.png`). There are no
  pilot_v4_alpha keyframes yet (the directory does not exist), so keyframe alpha was not used.
- **Variants** (all use the same post-processing, choke 0.5 and backdrop fit):
  - **A**: the existing matting_v3 output (BiRefNet @768² crop + 3-tap motion-gated smoothing + haze + decontamination),
    read from its cache, not re-run.
  - **B**: MatAnyone 2 alpha + the same decontamination, haze **off** (`pipeline_alpha.py --no-haze`).
  - **C**: hybrid: MatAnyone 2 as the subject alpha + the existing haze pass + decontamination.
  - **B2 / C2**: the same as B / C, but MatAnyone 2 runs **two passes round the loop**. The first pass warms the
    memory; frame 0 of the kept pass is predicted with memory from frame 95. I added this after finding a first-frame
    transient (§5). Model cost is 2×.
  - `scripts/pipeline_alpha.py` is a **copy** of pipeline.py with `--alpha-npy` swapping the subject-alpha source. It
    applies no BiRefNet crop feather and, by default, no 3-tap smoothing (MatAnyone 2 is already temporal). The diff
    against the original is about 15 lines.
- **Metrics** (`scripts/compare_abc.py`, all on the final RGBA alpha, 96 frames):
  - *edge flicker*: mean |α_t − α_{t−1}| on edge-band pixels (0.02 < α < 0.98, dilated 2 px, union over all
    variants so every variant is scored on the same pixels) where the **source is static** (blurred luma change
    < 1.5/255, eroded 2 px). This gates out real motion without motion compensation.
  - *all flicker*: the same over every static pixel that any variant covers (α > 0.02).
  - *effect survival*: Σα over A's effect region (A final α > 0.03 where A's subject alpha < 0.3, i.e. A's haze-only
    pixels), divided by A's Σα there.
  - *seam ratio*: mean |α_95 − α_0| ÷ median consecutive-frame |Δα|. **The source clips themselves jump at the loop
    point** (`scripts/source_seam.py`, luma ratio: gargoyle_walk 1.93, aether_attack 0.41, siege_damaged 3.82,
    flesh_forge 5.05), so this mostly measures the generator.
  - *fringe*: α-weighted share of outer-ring pixels (0.02 < α < 0.9, ≤ 3 px from α ≥ 0.9) whose decontaminated
    colour is within OKLab 0.03 of the backdrop, i.e. leftover grey rim.
  - *holes*: share of the filled silhouette (eroded 3 px) with α < 0.5. *lost vs A*: share of A's solid core (eroded
    4 px) where the variant has α < 0.5. *soft px*: semi-transparent pixels per unit of outline length, i.e. the mean
    width of the soft edge band. *veil*: α mass more than 4 px away from anything A keeps, frames 0–5 vs 6–95.
- **Visuals** in `sheets/<clip>/`:
  - `*_sheet_*.png`: source; each variant over a dark starfield, over a checker, and its alpha; 4 frames, always
    including the frame with the most effect.
  - `*_worst_edges_*.png`: for each variant, the 96×96 window with the most static-edge flicker, at the frame where
    it peaks. Shows source, every variant over dark, and the static |Δα|×8 (moving pixels tinted blue, not scored).
  - `*_A_…webm`: animated side by side over dark, two loops.

## 4. Results: the 4 trial clips, all variants
Metric definitions are in §3. Lower is better for flicker, fringe, holes and veil. Effect survival near 1 means
A's effects are kept. Seam ratios mostly track the source clip (§3).

**aether_automaton_attack** (static pixel-pairs 81%, effect region 47384 px/frame)

| variant | edge flicker | all flicker | effect surv. | seam ratio | fringe | holes | lost vs A | soft px | veil f0-5 | veil f6+ |
|---|---|---|---|---|---|---|---|---|---|---|
| A | 0.0070 | 0.0055 | 1.00 | 0.17 | 0.031 | 0.017 | 0.0000 | 11.2 | 0 | 0 |
| B | 0.0009 | 0.0004 | 0.02 | 0.27 | 0.002 | 0.013 | 0.0005 | 2.7 | 0 | 0 |
| C | 0.0064 | 0.0053 | 1.01 | 0.11 | 0.003 | 0.016 | 0.0004 | 9.0 | 0 | 0 |
| B2 | 0.0009 | 0.0005 | 0.02 | 0.22 | 0.002 | 0.013 | 0.0005 | 2.7 | 0 | 0 |
| C2 | 0.0064 | 0.0053 | 1.01 | 0.10 | 0.003 | 0.016 | 0.0004 | 9.0 | 0 | 0 |

**dread_gargoyle_walk** (static pixel-pairs 72%, effect region 22651 px/frame)

| variant | edge flicker | all flicker | effect surv. | seam ratio | fringe | holes | lost vs A | soft px | veil f0-5 | veil f6+ |
|---|---|---|---|---|---|---|---|---|---|---|
| A | 0.0058 | 0.0094 | 1.00 | 1.51 | 0.038 | 0.031 | 0.0000 | 8.9 | 0 | 0 |
| B | 0.0004 | 0.0007 | 0.10 | 1.72 | 0.007 | 0.032 | 0.0010 | 2.9 | 57 | 0 |
| C | 0.0005 | 0.0009 | 0.76 | 1.57 | 0.009 | 0.033 | 0.0009 | 5.0 | 57 | 0 |
| B2 | 0.0001 | 0.0002 | 0.10 | 1.85 | 0.006 | 0.032 | 0.0010 | 2.7 | 0 | 0 |
| C2 | 0.0002 | 0.0004 | 0.76 | 1.63 | 0.008 | 0.032 | 0.0009 | 4.9 | 0 | 0 |

**flesh_forge_idle** (static pixel-pairs 93%, effect region 7905 px/frame)

| variant | edge flicker | all flicker | effect surv. | seam ratio | fringe | holes | lost vs A | soft px | veil f0-5 | veil f6+ |
|---|---|---|---|---|---|---|---|---|---|---|
| A | 0.0028 | 0.0004 | 1.00 | 3.02 | 0.045 | 0.015 | 0.0000 | 4.8 | 0 | 0 |
| B | 0.0018 | 0.0003 | 0.26 | 3.27 | 0.005 | 0.013 | 0.0015 | 2.6 | 0 | 0 |
| C | 0.0018 | 0.0003 | 0.76 | 3.12 | 0.008 | 0.018 | 0.0007 | 3.3 | 0 | 0 |
| B2 | 0.0019 | 0.0003 | 0.27 | 2.84 | 0.005 | 0.013 | 0.0016 | 2.6 | 0 | 2 |
| C2 | 0.0019 | 0.0003 | 0.76 | 2.78 | 0.008 | 0.018 | 0.0007 | 3.3 | 0 | 2 |

**siege_workshop_damaged_idle** (static pixel-pairs 91%, effect region 16913 px/frame)

| variant | edge flicker | all flicker | effect surv. | seam ratio | fringe | holes | lost vs A | soft px | veil f0-5 | veil f6+ |
|---|---|---|---|---|---|---|---|---|---|---|
| A | 0.0061 | 0.0021 | 1.00 | 2.03 | 0.022 | 0.006 | 0.0000 | 15.9 | 0 | 0 |
| B | 0.0020 | 0.0005 | 0.90 | 3.02 | 0.012 | 0.002 | 0.0000 | 3.5 | 0 | 350 |
| C | 0.0021 | 0.0006 | 1.26 | 2.43 | 0.012 | 0.005 | 0.0000 | 4.5 | 0 | 350 |
| B2 | 0.0020 | 0.0005 | 0.87 | 2.51 | 0.011 | 0.003 | 0.0000 | 3.5 | 0 | 341 |
| C2 | 0.0022 | 0.0006 | 1.23 | 2.26 | 0.011 | 0.005 | 0.0000 | 4.5 | 0 | 341 |

## 5. Visual findings
- **Subject edges are clearly steadier and tighter with MatAnyone 2.**
  - Static edge-band flicker drops 1.5–29× (gargoyle_walk 0.0058 → 0.0002 with C2). On aether_attack it does not
    drop, because haze dominates the band there (see below).
  - Measured only at the contour itself, the gain is 1.2–1.8× (§5b).
  - The soft edge band narrows from 5–16 px (A) to 3–5 px (9 px on aether_attack, where haze dominates).
  - The leftover grey rim ("fringe") drops 2–15×.
  - Ink outlines stay crisp over dark and checker.
- **A has flicker inside the subject that MatAnyone 2 fixes:**
  - siege_workshop: the dark-blue window panes flicker heavily, and A even turns them partly see-through (worst-edge
    crop A, f54).
  - flesh_forge: the right edge of the green glass tube flickers.
  - B/C are solid and stable at both places.
- **MatAnyone 2 alone (B/B2) loses most effects:**
  - the aether_attack fireball and muzzle flash: survival 0.02;
  - the gargoyle_walk air streaks: 0.10;
  - the forge steam: 0.26.

  Effects are not part of the "object" it tracks. The hybrid C/C2 gets them back through the haze pass (survival
  0.76–1.26 vs A).
- **Smoke as subject:** on siege_workshop_damaged_idle, MatAnyone 2 treats the chimney smoke as solid subject.
  - Its alpha mass there is about 15k α-px against A's 10k, so effect survival is 0.90 even without haze.
  - Over dark, the smoke reads as a semi-opaque grey cloud. That is arguably better than A, where mid-grey smoke
    nearly vanishes.
  - It also shows more of the hard cut where the smoke column leaves the top of the frame (a generator problem
    already noted in matting_v3).
  - MatAnyone 2 lets go of that smoke over the last ~8 frames (88–95) and is back to the frame-0 state at the loop.
    That is a gradual fade, not a single-frame pop.
  - The "veil f6+" of ~340 px/frame on this clip is this smoke, which A does not keep.
- **First-frame transient (single pass):** in gargoyle_walk frames 0–3, MatAnyone 2 puts a faint diffuse veil
  (α ≤ 0.14, 57 px-equivalents) over the air-streak area next to the mask. It fades out by frame ~4. In C it shows
  as blotchy grey patches over dark. **Two passes round the loop remove it completely** (veil 0). On gargoyle_walk
  they also halve the remaining flicker again; on the other clips the second pass changes little. C2 is therefore the variant I recommend over C.
- **Remaining flicker in C/C2 comes from the haze pass, not MatAnyone 2:**
  - On aether_attack, C/C2's edge flicker (0.0064) is about A's (0.0070), because sparks and thin grey smoke
    dominate the common band there.
  - The worst windows for A and C are the same thin mid-grey smoke, which is nearly invisible over dark.
  - Temporal smoothing of the haze alpha (already listed as a next step in matting_v3) is the lever for that.
    MatAnyone 2 does not change it.
- **Holes / lost core:** no meaningful difference. Holes are 0.2–3 % for every variant, mostly real gaps such as
  wing membranes and chain links. Less than 0.2 % of A's core is lost.

## 5b. Wider check: 5 clips, A vs C2
I planned all 12 clips, but stopped after 5 (the 4 trial clips plus aether_automaton_damaged_idle). See §7: the
laptop went on battery at 18 %, the model slowed to about 4 s/step, and 7 more clips would have taken about 1.7 h
and drained it. `scripts/rest8.sh` skips finished MatAnyone 2 runs, so it can resume on AC power.

The "outline flicker" here is a stricter flicker measure: only pixels within 2 px of the α = 0.5 contour of either
subject alpha, source-static (`scripts/outline_flicker.py`). It excludes the wide soft fringe and the haze areas.

| clip | edge flicker A → C2 | outline flicker A → C2 (final α) | outline flicker BiRefNet → MA2 (subject α) | effect surv. C2 | fringe A → C2 | soft px A → C2 | holes A / C2 |
|---|---|---|---|---|---|---|---|
| aether_automaton_attack | 0.0070 → 0.0064 (1.1×) | 0.0038 → 0.0029 (1.30×) | 0.0042 → 0.0031 (1.34×) | 1.01 | 0.031 → 0.003 | 11.2 → 9.0 | 0.017 / 0.016 |
| aether_automaton_damaged_idle | 0.0040 → 0.0016 (2.5×) | 0.0049 → 0.0027 (1.81×) | 0.0054 → 0.0029 (1.85×) | 1.05 | 0.036 → 0.002 | 8.3 → 4.6 | 0.029 / 0.022 |
| dread_gargoyle_walk | 0.0058 → 0.0002 (29.2×) | 0.0255 → 0.0206 (1.23×) | 0.0358 → 0.0227 (1.58×) | 0.76 | 0.038 → 0.008 | 8.9 → 4.9 | 0.031 / 0.032 |
| flesh_forge_idle | 0.0028 → 0.0019 (1.5×) | 0.0041 → 0.0027 (1.50×) | 0.0043 → 0.0030 (1.44×) | 0.76 | 0.045 → 0.008 | 4.8 → 3.3 | 0.015 / 0.018 |
| siege_workshop_damaged_idle | 0.0061 → 0.0022 (2.8×) | 0.0062 → 0.0048 (1.30×) | 0.0065 → 0.0050 (1.30×) | 1.23 | 0.022 → 0.011 | 15.9 → 4.5 | 0.006 / 0.005 |

- **Broad edge-band flicker** (which includes A's wide, low-α shimmering fringe) improves 1.1–29×.
- **Contour flicker** improves a more modest **1.2–1.8×**, consistently on all 5 clips. That holds for the final
  alpha and for the raw subject alpha (BiRefNet smoothed vs MatAnyone 2).
- So the big visible win is a stable, narrow edge instead of A's 5–16 px shimmering soft band, plus the fixed
  interior flicker. The exact outline position steadies by about 1.5×.


## 6. Recommendation: hybrid C2
**Adopt as the subject-alpha source of the grey-backdrop pipeline.** Reasons:
1. Steadier subject edges and interiors:
   - 1.5–29× less flicker in the static edge band where haze does not dominate;
   - 1.2–1.8× less at the exact contour, on all 5 clips;
   - A's window and glass-tube flicker is gone.
2. Tighter, cleaner edges: soft band 3–9 px instead of 5–16 px, and 2–15× less grey rim, with the ink outlines
   kept.
3. Effects are kept by the existing haze pass (survival 0.76–1.26 of A). B alone would lose fireballs, streaks and
   steam.
4. Cheaper. The model takes 1.5–1.9 s per step at native 720p on AC power. C2 (2 passes + warm-up) is ~5.5–6.5 min
   per clip including post-processing, against BiRefNet's ~10.5 min per clip single-job (6.6 s/frame @768² crop).
   Peak RSS is 4.6 GB, so two jobs fit comfortably.

Caveats and costs:
- **Licence:** non-commercial only (S-Lab 1.0). Acceptable per the owner's decision of 2026-12-09; revisit if that
  changes.
- **Needs a first-frame mask.** BiRefNet on frame 0 (or the keyframe alpha from Nano Banana 3 when available) is
  still required. Errors in that mask propagate; e.g. near-body air streaks included in the mask cause the frame-0
  veil, which the second pass removes.
- Mid-grey smoke becomes "solid subject". On damaged buildings that is a visible change, and it makes frame-edge
  clipping more obvious. It supports the matting_v3 advice to prompt damaged buildings without smoke and add the
  plume in the engine.
- The haze shimmer is unchanged. Add temporal smoothing of the haze alpha next.
- The loop seams follow the source clips, which do not loop perfectly (source seam ratios 0.4–5).

## 7. Costs and timings
All times are wall-clock with 20 threads, `nice -n 10`, one model job at a time, CPU only.

| step | time |
|---|---|
| MatAnyone 2 fp32 @1280×720, on AC power | **1.5–1.9 s/step**: single pass 106 steps = 2.7–3.2 min/clip; C2's 2 passes 202 steps = 5.3–6.3 min/clip |
| the same on battery (from ~18:45) | 3.95 s/step, 13.3 min/clip for 2 passes (aether_automaton_damaged_idle) |
| MatAnyone 2 bf16 autocast (probe only) | 0.77 s/step; not used, see §2 |
| post-processing per variant (haze, decontamination, webm, sheets; 10 workers) | B ≈ 16 s, C ≈ 24–27 s |
| compare/metrics per clip (all variants) | ~2–3 min, single-threaded |
| BiRefNet (A), for reference, from matting_v3 logs | 6.6 s/frame single job @768²; 9.7–12.4 s/frame/job with 2 parallel jobs; ~10.5–17 min/clip |
| peak RSS, MatAnyone 2 | **4.6 GB** (fp32, native 720p, 5 memory frames) |

- flesh_forge_idle's 2-pass log says 178 s/frame. That is invalid: the machine was paused (about 4.7 h,
  suspend/sleep) during its first step. The other 201 steps averaged about 1.6 s.
- Model time per clip, C2 vs A on AC: about 6 min vs about 10.5 min. A single pass (C) would take about 3 min, but
  it keeps the frame-0 transient.
- Incident: while I was writing this report, a shell quoting mistake started `rest8.sh` once more. It only redid the
  (deterministic) B2/C2 post-processing of aether_automaton_damaged_idle and was killed within about 1 min. No new
  model run started. That clip's comparison was regenerated afterwards.


## 8. Files and disk
- `REPORT.md` (this file); `scripts/` (driver, copied pipeline, metrics/sheets, batch scripts); `logs/`;
  `masks/<clip>.png`; `sheets/<clip>/` (metrics JSON, contact sheets, worst-edge crops, side-by-side webm).
- `out/<clip>/<variant>/`: `<clip>.webm` (VP9 yuva420p), `png_premul/`, `_preview.png`, `log.json`. Only C2 keeps
  `cache/rgba.npy` (the full RGBA clip); the other bulky caches were deleted after the metrics were computed.
- `work/<clip>/ma2_alpha*.npy`: raw MatAnyone 2 alpha (float16), kept so the alpha can be re-used or re-tuned
  without re-inference.
- Disk now: **4.7G** in total (1.8G out; 1.5G work; 64M sheets; 1.3G .venv; 135M weights_dl; 34M src_dl; 192K logs; 124K masks). The peak during the run was about 12 GB.
- Removed: the out/*/{B,C,B2} caches, C2's haze/subject caches, the probe outputs, and the ImageNet init weights in `~/.cache/torch/hub`.

## 9. pilot_v4_alpha (appeared during the trial; not run)
- At about 19:10, `../pilot_v4_alpha/` held:
  - 10 Nano Banana 3 keyframes with real alpha (`keyframes_alpha/*.png`, RGBA, 2720×1530);
  - their grey versions;
  - 6 of 12 clips (1280×720, 24 fps, 96 frames).

  It was still being produced (newest file 18:51).
- **Not run here.** The laptop was on battery (15 %, discharging), and model runs were at about 4 s/step. On AC
  power, each clip is about 6 min with C2.
- **Problem for the v4 producer:** `videos/dread_gargoyle_idle.mp4` and `videos/dread_gargoyle_walk.mp4` are
  byte-identical to `videos/aether_automaton_damaged_idle.mp4` (md5 `c7f52a30…`, 2,034,264 bytes each). They look
  like wrong downloads and need regenerating or re-downloading before anyone mattes them.
- How to run it later: make the first-frame mask from the keyframe alpha, i.e. resize `keyframes_alpha/<clip>.png`
  alpha to 1280×720 (INTER_AREA) and threshold at > 127. Then run `scripts/ma2_run.py <v4 clip> <mask.png>
  <out.npy> --loops 2` and `scripts/pipeline_alpha.py ... --alpha-npy <out.npy>`.
  - The keyframe matches frame 0 only if the clip starts on that keyframe. Attack clips start on `*_idle`.
  - A v4 run needs no BiRefNet at all, not even for the mask.
