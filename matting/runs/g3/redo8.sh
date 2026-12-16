#!/usr/bin/env bash
set -u
WT=/home/cl/.t3/worktrees/space-scuffle/refused-triage
K=/home/cl/scratch/video-qa/keyframes_g3; V=/home/cl/scratch/video-qa/videos_g3
ROOT=/home/cl/scratch/media-plates/g3; LOG=/home/cl/scratch/matting-env/runs/g3_batch.log; OUT=/home/cl/scratch/matting-env/runs/g3_batch_out
export MATTING_ASSET_BAKER=/home/cl/scratch/matting-env/bin/asset_baker
for name in soul_ferry_idle crypt_grub_idle burial_shroud_idle blighted_bloater_shroud_idle necro_mortar_shroud_idle grave_burrower_shroud_idle dread_nosferatu_shroud_idle soul_ferry_shroud_idle grave_cairn_idle shadow_maw_idle soul_ferry_walk crypt_grub_walk dread_nosferatu_shroud_walk soul_ferry_shroud_walk grave_cairn_construct shadow_maw_construct; do
  frame=$(python3 -c "import json;print(json.load(open('$K/clips_g3.json'))['$name']['frame'])")
  t0=$(date +%s)
  if (cd "$WT" && tools/matting/run matte --clip "$V/$name.mp4" --source matanyone2_haze --plates-root "$ROOT" --seed-mask "$K/$frame.png") > "$OUT/$name.log" 2>&1; then
    echo "ok(redo) $name $(( $(date +%s) - t0 ))s" >> "$LOG"
  else echo "FAIL(redo) $name $(( $(date +%s) - t0 ))s" >> "$LOG"; fi
done
echo REDO_DONE >> "$LOG"
