#!/bin/bash
# run_clip_L2.sh <clip> : MatAnyone 2 with 2 passes around the loop, then variants B2 (no haze) and C2 (haze)
set -euo pipefail
R=/home/cl/scratch/video-qa/matanyone2; c=$1; PY="$R/.venv/bin/python -I"
cd $R; mkdir -p work/$c out/$c logs
[ -f work/$c/ma2_alpha_L2.npy ] || nice -n 10 $PY scripts/ma2_run.py ../pilot_v3_grey/videos/$c.mp4 masks/$c.png work/$c/ma2_alpha_L2.npy --loops 2 > logs/$c.ma2_L2.log 2>&1
for v in B2 C2; do
  extra=""; [ $v = B2 ] && extra="--no-haze"
  s=$(date +%s.%N)
  nice -n 10 $PY scripts/pipeline_alpha.py ../pilot_v3_grey/videos/$c.mp4 out/$c/$v --alpha-npy work/$c/ma2_alpha_L2.npy $extra --workers 10 > logs/$c.$v.log 2>&1
  echo "$c $v post_sec $(echo "$(date +%s.%N) - $s" | bc)" >> logs/post_times.txt
done
echo done_L2 $c
