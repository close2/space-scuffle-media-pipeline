#!/usr/bin/env bash
# matte_list.sh <list> <tag>: mattes every clip of <list>, one line per clip: "<stem> <clip.mp4> <seed keyframe.png>"
# (paths relative to this repository's root). The same command as redo11.sh/redo12.sh, one `tools/matting/run matte` per
# clip, seeded from the clip's start keyframe. Results go to batch.log as "ok(<tag>) <stem> <s>" / "FAIL(<tag>) ...",
# then "<TAG>_DONE"; per-clip tool output to g3_batch_out/<stem>.log; accepted sets to the scratch plates store.
set -u
LIST=$1; TAG=$2
WT=/home/cl/projects/space-scuffle
M=/home/cl/scratch/media-pipeline
ROOT=/home/cl/scratch/media-plates/g3; LOG=/home/cl/scratch/matting-env/runs/g3_batch.log; OUT=/home/cl/scratch/matting-env/runs/g3_batch_out
export MATTING_ASSET_BAKER=/home/cl/scratch/matting-env/bin/asset_baker
mkdir -p "$OUT"
while read -r stem clip seed; do
  [ -z "$stem" ] && continue
  case "$stem" in \#*) continue;; esac
  t0=$(date +%s)
  if (cd "$WT" && tools/matting/run matte --clip "$M/$clip" --source matanyone2_haze --plates-root "$ROOT" --seed-mask "$M/$seed") > "$OUT/$stem.log" 2>&1; then
    echo "ok($TAG) $stem $(( $(date +%s) - t0 ))s" >> "$LOG"
  else echo "FAIL($TAG) $stem $(( $(date +%s) - t0 ))s" >> "$LOG"; fi
done < "$LIST"
echo "${TAG^^}_DONE" >> "$LOG"
