# Sound effects

What to make and the rules: `docs/media/missing-audio.md` of the game repository. `trial/` holds the 12-sound trial of
2026-12-29, two takes each, and `mix.wav`. **Take 01 is cut from Google Flow clips, take 02 is built from CC0 recordings and
own synthesis.** `manifest.json` names every source. Nobody had listened to the clips when they were handed in; they were
judged by spectrogram, envelope and numbers only.

## Running

Python environment: `/home/cl/scratch/audio-venv` (Python 3.12: numpy 2.6.0, scipy 1.18.1, soundfile, matplotlib, playwright);
`ffmpeg` on the path. Source material: `/home/cl/scratch/audio-cache` (`dl/` CC0 packs, `fs/` Freesound previews with the page
of each, `flow/raw/` Flow clips, `flow/ledger.tsv` credits spent). It is not in this repository; keep it, the build needs it.

| Script (`tools/`) | Does |
|---|---|
| `flow_sound.py flow_jobs.json` | Makes every clip of the job file that does not exist yet; add prompts there |
| `look.py out.png a.wav b.ogg ...` | Spectrogram, envelope and numbers: how to find events and judge a result |
| `flowcuts.py`, `studio.py` | One recipe per sound: cuts from Flow clips; CC0 layers and synthesis (`synth.py`) |
| `make_trial.py` | Builds `trial/`, `mix.wav` and `manifest.json`; same bytes on every run |
| `check.py` | Checks all files and the manifest; exit status 1 on a broken rule |
| `dsp.py`, `sources.py`, `flow_run.py` | Helpers: signal functions; origins and licences; the shared browser |

## Flow

- Flow has no sound-only mode. A `/video` without a picture, 360p, 3 s, x1 costs **3 credits** (4 s: 4; 720p, 4 s: 12). The
  audio track is the same kind of 48 kHz stereo AAC, 128 kbit/s, at either size. A clip takes about 40 to 80 s.
- Ask for the event "three separate times, one second apart": one clip then gives up to three variants. Say what it is
  **not** ("not a spray, not a hiss"), and end with the dry-foley sentence of `flow_jobs.json`.
- Flow often ignores order and number ("exactly three strokes" gave one or two) and rarely puts two different events into
  one short clip. Ask for single events and join them in a recipe.
- A clip is recognised by the prompt on its page, never by "the newest tile": Flow draws old tiles late.
- Never use a browser download: the folder is one setting for the whole shared Chrome and parallel clients lose files.
  Fetch the clip by its address. Connect with `no_defaults=True`.
- The other agents' driver takes the first Flow tab it sees. `flow_run.py` therefore holds their lock file while its tab exists.

## What works for what (by analysis, not by ear)

| Kind | Better source |
|---|---|
| Glass, creatures, insects, blades, servo, big guns | Flow: natural detail that synthesis does not reach |
| Rifle shots | CC0: the firearm library has 90 ms of reflection-free shot; Flow is close |
| Explosions | Either; both need the sub-bass lowered and 300 Hz to 3 kHz raised for small loudspeakers |
| Bells, interface, alerts | Synthesis: exact pitch, so the family stays in one key. Flow bells have arbitrary pitch |
| Plasma and other unreal sounds | Either; Flow gives a clean "water drop", synthesis can be steered |

- Give both takes the same loudness (`finish`), or the louder one wins every comparison.
- Freesound originals need an account; the previews used here are lossy OGG. No clip whose page does not show CC0 is used.
- Not used: Stable Audio Open (needs a sign-in; its licence has conditions on commercial use).
