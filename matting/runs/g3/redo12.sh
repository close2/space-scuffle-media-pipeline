#!/usr/bin/env bash
# redo12: the 15 damaged clips that had no plate set (docs/media/missing-media.md §3.2 of space-scuffle).
# Same command as redo11.sh; clip and seed keyframe come from this repository (raw/videos_g3, raw/keyframes_g3).
set -u
WT=/home/cl/projects/space-scuffle
M=/home/cl/scratch/media-pipeline
ROOT=/home/cl/scratch/media-plates/g3; LOG=/home/cl/scratch/matting-env/runs/g3_batch.log; OUT=/home/cl/scratch/matting-env/runs/g3_batch_out
export MATTING_ASSET_BAKER=/home/cl/scratch/matting-env/bin/asset_baker
mkdir -p "$OUT"
for slug in blighted_bloater_shroud burial_shroud crypt_grub dread_nosferatu_shroud grave_burrower_shroud \
            grave_cairn moss_seedpod_dome napalm_brawler necro_mortar_shroud shadow_maw soul_ferry \
            soul_ferry_shroud star_dreadnought tunnel_maw_dome twin_soul_avatar; do
  name=${slug}_damaged
  t0=$(date +%s)
  if (cd "$WT" && tools/matting/run matte --clip "$M/raw/videos_g3/$name.mp4" --source matanyone2_haze --plates-root "$ROOT" --seed-mask "$M/raw/keyframes_g3/$name.png") > "$OUT/$name.log" 2>&1; then
    echo "ok(redo) $name $(( $(date +%s) - t0 ))s" >> "$LOG"
  else echo "FAIL(redo) $name $(( $(date +%s) - t0 ))s" >> "$LOG"; fi
done
echo REDO_DONE >> "$LOG"
