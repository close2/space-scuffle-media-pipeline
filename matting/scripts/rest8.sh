#!/bin/bash
R=/home/cl/scratch/video-qa/matanyone2; cd $R
for c in aether_automaton_damaged_idle aether_automaton_idle aether_automaton_walk dread_gargoyle_attack dread_gargoyle_damaged_idle dread_gargoyle_idle flesh_forge_damaged_idle siege_workshop_idle; do
  free -g | awk 'NR==2{print "avail GB", $7}'
  scripts/run_clip_L2.sh $c || { echo FAIL $c; continue; }
  nice -n 10 .venv/bin/python -I scripts/compare_abc.py $c B2 C2 > logs/cmp2_$c.log 2>&1 && echo cmp_done $c || echo FAIL cmp $c
done
echo ALL_DONE
