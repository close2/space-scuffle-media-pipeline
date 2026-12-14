#!/usr/bin/env bash
# Mattes every g3 clip with the production source matanyone2_haze, seeded with the clip's own keyframe alpha.
# Skips clips that already have a plate set; logs one line per clip; a refused or failed clip is logged and skipped.
set -u
WT=/home/cl/.t3/worktrees/space-scuffle/t3-703cb06b-4a25be8660cfbea5
K=/home/cl/scratch/video-qa/keyframes_g3
V=/home/cl/scratch/video-qa/videos_g3
ROOT=/home/cl/scratch/media-plates/g3
LOG=/home/cl/scratch/matting-env/runs/g3_batch.log
OUT=/home/cl/scratch/matting-env/runs/g3_batch_out
mkdir -p "$ROOT" "$OUT"
export MATTING_ASSET_BAKER=/home/cl/scratch/matting-env/bin/asset_baker
echo "== start $(date -Is) tool tree $(cd "$WT" && git rev-parse --short HEAD)" >> "$LOG"
python3 -c "
import json
C = json.load(open('$K/clips_g3.json'))
for n in sorted(C, key=lambda n: (['idle','walk','attack','construct','damaged'].index(n.rsplit('_',1)[1]), n)):
    print(n, C[n]['frame'])
" | while read -r name frame; do
  if [ -d "$ROOT/$name" ] && [ -n "$(ls -A "$ROOT/$name" 2>/dev/null)" ]; then continue; fi
  t0=$(date +%s)
  if (cd "$WT" && tools/matting/run matte --clip "$V/$name.mp4" --source matanyone2_haze \
        --plates-root "$ROOT" --seed-mask "$K/$frame.png") > "$OUT/$name.log" 2>&1; then
    echo "ok $name $(( $(date +%s) - t0 ))s" >> "$LOG"
  else
    echo "FAIL $name $(( $(date +%s) - t0 ))s $(grep -m1 -E 'refused|Error|error' "$OUT/$name.log" | cut -c1-200)" >> "$LOG"
  fi
done
echo "BATCH_DONE $(date -Is)" >> "$LOG"
