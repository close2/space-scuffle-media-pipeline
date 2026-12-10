#!/bin/bash
R=/home/cl/scratch/video-qa/matanyone2; cd $R
for c in siege_workshop_damaged_idle flesh_forge_idle; do
  free -g | awk 'NR==2{print "avail GB", $7}'
  scripts/run_clip_L2.sh $c || echo FAIL $c
done
for c in dread_gargoyle_walk aether_automaton_attack siege_workshop_damaged_idle flesh_forge_idle; do
  nice -n 10 .venv/bin/python -I scripts/compare_abc.py $c > logs/cmp2_$c.log 2>&1 && echo cmp_done $c || echo FAIL cmp $c
done
echo ALL_DONE
