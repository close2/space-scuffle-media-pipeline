#!/bin/bash
for c in dread_gargoyle_walk aether_automaton_attack siege_workshop_damaged_idle flesh_forge_idle; do
  free -g | awk 'NR==2{print "avail GB", $7}'
  /home/cl/scratch/video-qa/matanyone2/scripts/run_clip_L2.sh $c || echo FAIL $c
done
