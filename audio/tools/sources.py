"""Where every recording comes from: CC0 packs and clips in audio-cache/, Flow clips in audio-cache/flow/raw/.

`Clip` collects the origins a recipe uses, so that the manifest cannot forget one.
"""
import json
import os

from dsp import load

CACHE = "/home/cl/scratch/audio-cache/"
CC0 = "CC0 1.0 (https://creativecommons.org/publicdomain/zero/1.0/)"
FLOW_TOOL = "Google Flow, Omni 1.2 Flash, text to video 360p 3 s x1 (3 credits); only the audio track is used"
FLOW_TERMS = ("Google Terms of Service, effective 2026-07-30 (https://policies.google.com/terms): Google claims no ownership "
              "of generated content; Flow's help page answers the question of commercial use with these terms "
              "(https://support.google.com/flow/answer/16353333). No attribution asked. Carries a SynthID watermark")
OGA = "https://opengameart.org/content/"
PACKS = {  # directory or file prefix in audio-cache/dl/ : page
    "25-CC0-bang-sfx/": OGA + "25-cc0-bang-firework-sfx",
    "80-CC0-creature-SFX_0/": OGA + "80-cc0-creature-sfx",
    "80-CC0-creature-sfx-2/": OGA + "80-cc0-creture-sfx-2",
    "sfx_breaking_and_falling/": OGA + "75-cc0-breaking-falling-hit-sfx",
    "water-splash-slime-sfx/": OGA + "40-cc0-water-splash-slime-sfx",
    "100-CC0-wood-metal-SFX/": OGA + "100-cc0-metal-and-wood-sfx",
    "sci-fi-sfx/": OGA + "50-cc0-sci-fi-sfx",
    "Prepared_SFX_Library/": OGA + "the-free-firearm-sound-library",
    "monster-snarl": OGA + "monster-snarls",
    "dog_0/": OGA + "dog-snarl-grunt-grumble",
    "monster-sounds-volume-2/": OGA + "monster-sound-pack-volume-1",
}


class Clip:
    """Loads material for one output file and remembers its origins."""

    def __init__(self):
        self.origins = []
        self.synth = False

    def _add(self, entry):
        if entry not in self.origins:
            self.origins.append(entry)

    def pack(self, name, start=0.0, length=None):
        page = next(v for k, v in PACKS.items() if name.startswith(k))
        self._add(dict(source=page + " : " + name.split("/", 1)[-1], licence=CC0))
        return load(CACHE + "dl/" + name, start, length)

    def freesound(self, number, start=0.0, length=None):
        """The public high-quality OGG preview of a CC0 clip (the original needs an account)."""
        self._add(dict(source=f"https://freesound.org/s/{number}/ (high-quality preview)", licence=CC0))
        return load(f"{CACHE}fs/{number}.ogg", start, length)

    def flow(self, name, start=0.0, length=None):
        jobs = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "flow_jobs.json")))
        self._add(dict(source=f"Flow clip {name}", tool=FLOW_TOOL, prompt=jobs[name], licence=FLOW_TERMS))
        return load(f"{CACHE}flow/raw/{name}.wav", start, length)
