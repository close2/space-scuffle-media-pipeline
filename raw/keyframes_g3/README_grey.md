# Grey-flattened start frames (not stored)

Flow received each clip's start/end frame as `<keyframe>_grey.png`: the RGBA keyframe in this folder composited
onto opaque #808080 by `flow/flatten_g3.py`. The 399 flattened files (754 MB) are not committed because they are
fully reproducible: re-running the script on these keyframes gives pixel-identical images (checked 2026-12-14 for
all 399). `grey_flattened.sha256` lists the SHA-256 of the exact PNG files that were uploaded.

2026-12-15: 16 Nocturne Coven keyframes added (prompts/coven_additions_g3.py); their grey frames are listed too (415 in
all then), and re-flattening them was checked pixel-identical.
2026-12-16: 6 Sylvan Swarm keyframes added (prompts/swarm_additions_g3.py), 421 grey frames in all, checked the same way.
2026-12-16: 6 keyframes of napalm_brawler, star_dreadnought and twin_soul_avatar added (prompts/hab_additions_g3.py), 427 grey frames in all, checked the same way.
2026-12-16: 15 damaged keyframes added (prompts/damaged_additions_g3.py), 442 grey frames in all, checked the same way.
2026-12-17: 27 mode keyframes added (prompts/mode_additions_g3.py; `<slug>-<mode>.png`). Grey frames of the two whose
clips were made (railgun_crawler-siege_mode, burrow_scorpion-burrowed) are listed, checked the same way, 445 in all.
The third new line, `railgun_crawler-siege_mode_reframed_idle_grey.png`, is not a flattened keyframe: it is the
reframed Idle picture of the siege mode (media_style.ron `reframe`, 700 per mille), written by the game repository's
`asset_baker reframe-mode-picture --unit railgun_crawler --mode siege_mode --keyframes-dir <dir>` from a directory
holding `railgun_crawler_idle.png` = the grey `railgun_crawler_idle_grey.png` (deterministic; SHA-256 a8153393…,
margin exactly #808080). `railgun_crawler-siege_mode_reframed_idle.png` in this folder is its RGBA twin (the RGBA
idle keyframe scaled to 1904x1070 with Lanczos and centred on a transparent canvas, the baker's geometry; flattened on
grey it differs from the baker's picture by 0.08 sRGB steps on average): the reference of the siege keyframe and the
seed mask of the enter clip.
