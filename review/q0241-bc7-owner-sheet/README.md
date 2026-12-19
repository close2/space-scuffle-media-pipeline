# Q0241 (a): BC7 owner sheet

Game repository question `docs/questions/open/0241-bc7-sheet-history-and-small-gpus.md` (a). Made by `asset_baker encode-gpu --all --owner-sheet` on branch `media-memory-wp1` (`a0d9d61e`, pushed to the game repository's origin), evidence `docs/evidence/2026-12-16-flipbook-media-memory.md` §7 on that branch.

Start with `sheet.md`. Rows 0–7 are 8 identities drawn at random (seed 237); rows 8–15 are the 8 frames BC7 changed most (99th-percentile ΔE₀₀ 7.6–8.4 against 4.2–6.3 for the random rows), each with a 2-second side-by-side clip (`.mp4`). Look first at rows 8–15 at 262 and 58 px: is there visible loss against the PNG master? All 153 atlases encoded as BC7, none needed the RGBA8 fallback, and `--check --exact` re-encoded every one byte for byte.

This branch is a review drop only, not raw media; delete it after the answer.
