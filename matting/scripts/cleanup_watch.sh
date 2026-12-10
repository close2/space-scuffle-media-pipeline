#!/bin/bash
# after each cmp_done in rest8.log, drop the bulky caches of that clip (keep C2 rgba.npy)
R=/home/cl/scratch/video-qa/matanyone2; cd $R
while true; do
  for c in $(grep -o "cmp_done [a-z_]*" logs/rest8.log | cut -d' ' -f2); do
    rm -rf out/$c/B2/cache; rm -f out/$c/C2/cache/haze.npy out/$c/C2/cache/subject_alpha.npy
  done
  grep -q ALL_DONE logs/rest8.log && break
  sleep 30
done
