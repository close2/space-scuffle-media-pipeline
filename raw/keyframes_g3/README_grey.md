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
