#!/usr/bin/env bash
set -u
WT=/home/cl/.t3/worktrees/space-scuffle/refused-triage
K=/home/cl/scratch/video-qa/keyframes_g3; V=/home/cl/scratch/video-qa/videos_g3
ROOT=/home/cl/scratch/media-plates/g3; LOG=/home/cl/scratch/matting-env/runs/g3_batch.log; OUT=/home/cl/scratch/matting-env/runs/g3_batch_out
export MATTING_ASSET_BAKER=/home/cl/scratch/matting-env/bin/asset_baker
for name in nectar_worker_cast sky_leviathan_attack burrow_scorpion_attack amber_ferry_cocoon_walk brood_lord_cocoon_walk moss_seedpod_dome_idle moss_seedpod_dome_construct tunnel_maw_dome_idle tunnel_maw_dome_construct; do
  frame=$(python3 -c "import json;print(json.load(open('$K/clips_g3.json'))['$name']['frame'])")
  t0=$(date +%s)
  if (cd "$WT" && tools/matting/run matte --clip "$V/$name.mp4" --source matanyone2_haze --plates-root "$ROOT" --seed-mask "$K/$frame.png") > "$OUT/$name.log" 2>&1; then
    echo "ok(redo) $name $(( $(date +%s) - t0 ))s" >> "$LOG"
  else echo "FAIL(redo) $name $(( $(date +%s) - t0 ))s" >> "$LOG"; fi
done
echo REDO_DONE >> "$LOG"
