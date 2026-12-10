#!/bin/bash
# Full g3 run: missing idle keyframes, state keyframes, grey frames, clips. Each step skips finished files.
cd /home/cl/scratch/video-qa/flow-driver
L=/home/cl/scratch/video-qa/chain_g3.log
echo "== idle $(date)" >> $L; .venv/bin/python run.py kf_g3.py >> $L 2>&1
echo "== states $(date)" >> $L; .venv/bin/python run.py kf_states.py >> $L 2>&1
echo "== flatten $(date)" >> $L; python3 flatten_g3.py >> $L 2>&1
echo "== clips $(date)" >> $L; .venv/bin/python run.py clips_g3.py >> $L 2>&1
echo "CHAIN_DONE $(date)" >> $L
