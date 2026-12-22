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
  - `kf_v2.py`, `clips_v2.py` (2026-12-17): the same steps for Flow's new UI (an agent chat box; keyframes by
    the `/image` command, clips by `/animate` with Start and End frames). They take a job file (`JOBS`), upload
    pictures under content-addressed names, and refuse a grid tile seen before in the run or a download equal to an
    earlier one (a stale tile once shifted keyframe names by one).
  - `omni_api.py` (2026-12-17): the same clips without Flow, while Flow had no credits: Omni 1.2 Flash on Vertex
    AI's Interactions API (OAuth through gcloud), sending exactly the request of the game repository's
    `crates/asset_baker/src/omni_client.rs` with the same prompt and grey start/end pictures Flow gets. It takes
    the same job file as `clips_v2.py`, checks every download with ffprobe, and writes one line per started
    (paid) request to `raw/videos_g3/api_spend.md`. Several workers may share a job file (claim files).
- `matting/`: MatAnyone 2 scripts and the comparison report. The model weights are not included; MatAnyone 2 is
  licensed for non-commercial use only (`MatAnyone2-LICENSE.txt`).
- `raw/keyframes_g3/`: generated keyframes (2K RGBA PNG) with the prompts used and the generation log.
  `unused_attack/` holds attack keyframes that were set aside; attack clips start from the idle frame instead.
- `raw/videos_g3/`: generated clips (1280x720, 96 frames) with `log.md`. Clips that failed in the first run and
  were made later are listed in `redo_2026-12-11_resolved.md`. Clips regenerated after a refused matte are listed,
  with their old and new SHA-256 and the reason, in `replaced_<date>.md`; the old clips stay in history.
- `compare/<date>-<name>/`: clips made only for the owner to compare, with their own `log.md`; never taken in by the game.
- `plates/g3/`: the accepted alpha plate sets, one directory per set (see below).
- `matting/runs/g3/`: the scripts and logs of the g3 matting run (see below).

## Plate sets: `plates/g3/`

`plates/g3/<clip stem>/<plate-set id>/` holds `plates.ron` and `alpha/000000.png` … (one 8-bit alpha plane per
frame), exactly as the matting tool (`tools/matting/` in the main repository) wrote them. The layout is the one the
baker's `rebake --plates-store` expects, so a checkout bakes with `--plates-store plates/g3 --videos-dir
raw/videos_g3`.

- `plates.ron` records the clip's SHA-256, the decode, the model input, the tool and its tree hash, the alpha source
  (MatAnyone 2, weights hash, licence, seed mask hash), the parameters and every plane's SHA-256. The plate-set id is
  the first 16 hex digits of `plates_sha256`, the hash of the concatenated planes, so a directory is
  content-addressed and is never edited. A re-matte adds a new id beside the old one, and the old one stays while
  any atlas in the main repository's history cites it.
- Every set here passed the baker's acceptance checks (`asset_baker plates verify`, P-1 to P-9) when it was made,
  and its recorded clip SHA-256 equals the clip in `raw/videos_g3/` at the commit that added it.
- `damaged` sets are raw material for a later damaged state; the game does not bake them yet.
- Under the main repository's plan, its atlases cite a set by this repository's URL, a commit, and the paths of the
  clip and the set (`media` in each state's provenance), and its CI re-checks them against that commit.
- Where they come from and how they are checked: the main repository's plan
  `docs/plans/2026-12-09-grey-backdrop-ml-matting.md`, Amendment 7 (what lives where), Amendments 3 to 6 and 8 (the
  checks).

## Matting run logs: `matting/runs/g3/`

- `batch.sh`: the production run over every clip, one `tools/matting/run matte` per clip, seeded from the clip's
  keyframe. `redo.sh`, `redo2.sh`, `redo3.sh`: re-runs of the clips the batch refused, after the baker's checks were
  amended or the clip was regenerated.
- `batch.log`: one line per clip (`ok`, `FAIL` with the refusal, `ok(redo)`), and the points where the baker binary
  was swapped (each with its commit and `PLATES_ALGORITHM_VERSION`).
- `clips/<clip>.log`: the tool's full output for that clip's latest run.
- The scripts use the absolute paths of the machine they ran on. Previews and the tool's work directory are derived
  and not kept.
