#!/bin/bash
# run_clip.sh <clip> : MatAnyone 2 alpha (fp32, 720p native) then variants B (no haze) and C (haze) via pipeline_alpha.py
set -euo pipefail
R=/home/cl/scratch/video-qa/matanyone2; c=$1; PY="$R/.venv/bin/python -I"
mkdir -p $R/work/$c $R/out/$c $R/logs
cd $R
[ -f work/$c/ma2_alpha.npy ] || nice -n 10 $PY scripts/ma2_run.py ../pilot_v3_grey/videos/$c.mp4 masks/$c.png work/$c/ma2_alpha.npy > logs/$c.ma2.log 2>&1
for v in B C; do
  extra=""; [ $v = B ] && extra="--no-haze"
  s=$(date +%s.%N)
  nice -n 10 $PY scripts/pipeline_alpha.py ../pilot_v3_grey/videos/$c.mp4 out/$c/$v --alpha-npy work/$c/ma2_alpha.npy $extra --workers 10 > logs/$c.$v.log 2>&1
  echo "$c $v post_sec $(echo "$(date +%s.%N) - $s" | bc)" >> logs/post_times.txt
done
echo done $c
