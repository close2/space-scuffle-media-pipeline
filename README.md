# Space Scuffle — media pipeline and raw material

The unit and building media of [close2/space-scuffle](https://github.com/close2/space-scuffle) are made here:
keyframes with Google Flow (Nano Banana 3), 4-second clips with Flow (Omni 1.2 Flash, Frames mode, the keyframe as
start and end frame), all on a flat #808080 grey backdrop. The alpha matte is computed later by MatAnyone 2 (see
the main repository's plan `docs/plans/2026-12-09-grey-backdrop-ml-matting.md`). The game repository receives only
the baked runtime output.

This is a snapshot of the working directory of the third generation ("g3"). The scripts use the absolute paths of
the machine they ran on.

## Layout

- `prompts/`: prompt generators and their output.
  - `roster.py` → `roster.json`: every unit and building of the four factions, read from the game's catalog.
  - `tags.py`: catalog tags.
  - `kf_g3.py` → `kf_g3.json`: idle keyframe prompts.
  - `states_g3.py` → `kf_states_g3.json` (walk, construct and damaged keyframes made from the idle keyframe) and
    `clips_g3.json` (clip prompts: idle, walk, attack, construct, damaged; attack clips start from the idle frame).
- `flow/`: the Playwright driver for Flow. It attaches to a Chrome with remote debugging on port 9222 that is
  signed in to Flow. Set `FLOW_PROJECT_URL` to your Flow project.
  - `run.py <snippet>`: runs a snippet against the Flow tab.
  - `kf_g3.py`, `kf_states.py`, `flatten_g3.py`, `clips_g3.py`: one step each.
  - `chain_g3.sh`: runs the steps in order. Every step skips files that already exist.
- `matting/`: MatAnyone 2 scripts and the comparison report. The model weights are not included; MatAnyone 2 is
  licensed for non-commercial use only (`MatAnyone2-LICENSE.txt`).
- `raw/keyframes_g3/`: generated keyframes (2K RGBA PNG) with the prompts used and the generation log.
  `unused_attack/` holds attack keyframes that were set aside; attack clips start from the idle frame instead.
- `raw/videos_g3/`: generated clips (1280x720, 96 frames) with `log.md`. Clips that failed are listed in
  `redo_next_month.md`.
