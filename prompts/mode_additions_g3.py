"""Add-only g3 prompts for mode atlases: mode keyframes and mode clips (space-scuffle docs/media/missing-media.md §2).

A unit with a catalog mode shows a separate mode atlas `<slug>-<mode>` while in the mode: the slices the mode needs
(`asset_baker::mode_media::required_mode_slices`: idle always, walk if it can move, attack if armed, cast if it
harvests or builds) plus the morphs `enter` and `leave`. Each slice is one 4 s clip, named `<slug>-<mode>_<slice>`
(missing-media.md §2.1), made in Flow (/animate, Omni 1.2 Flash, 720p, 4 s) and chained by its start and end pictures:

    enter   unit's Idle keyframe -> mode keyframe          (once, holds its last frame)
    idle    mode keyframe -> mode keyframe                  (seamless loop)
    walk    mode keyframe -> mode keyframe                  (seamless loop)
    attack  mode keyframe -> mode keyframe                  (once)
    cast    mode keyframe -> mode keyframe                  (once)
    leave   mode keyframe -> unit's Idle keyframe           (once, holds its last frame)

The mode keyframe `<slug>-<mode>.png` is made by Nano Banana 3 in Flow (/image, 2K, thinking medium) from the Idle
keyframe as reference, with states_g3.py's KF_END, as kf_states.py made state keyframes. `railgun_crawler` /
`siege_mode` has a `reframe` (media_style.ron: 700 per mille): its clips start on the reframed Idle picture, which
`asset_baker reframe-mode-picture` writes from the grey Idle keyframe (raw/keyframes_g3/README_grey.md), and its
mode keyframe is made from the RGBA twin of that picture (`railgun_crawler-siege_mode_reframed_idle`).

Every clip prompt ends with states_g3.py's CLIP_END word for word (the g3 sentence of media_style.ron). Rows 1 and 2
follow the texts of media_style.ron `modes`, changed only where a g3 rule asks: the spikes end inside the frame, the
weapon class is named (close range or projectile, as the catalog's weapon data say), and the effect stays in frame.
Rows 3 to 27 follow the same pattern; the burrowed stance is a low mound of loose dark earth, as the scorpion's.
Cloaked modes (rows 28, 29) are not made: the client draws the cloak (missing-media.md §2.2).

Usage: python3 mode_additions_g3.py <state keyframe json> <clip json>
Entries: keyframes {"<slug>-<mode>": {"ref": <reference keyframe>, "prompt"}}; clips {"<stem>": {"frame": <start
picture>, "end_frame": <end picture>, "faction", "prompt"}} (pictures are keyframe stems; grey/<stem>.png was sent).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from coven_additions_g3 import S, add  # noqa: E402

AD, CE, SS, NC = "automaton_directorate", "cosmic_enclave", "sylvan_swarm", "nocturne_coven"
COLOUR = S["COLOUR"]
KF_END, CLIP_END = S["KF_END"], S["CLIP_END"]

# ---- rows 1 and 2: the texts sent on 2026-12-17 -------------------------------------------------------------------
ROW12_KF = {
    "railgun_crawler-siege_mode": ("railgun_crawler-siege_mode_reframed_idle",
        "The same Railgun Crawler as in the reference image: exactly the same design, colours, proportions, size, place in the frame and 3/4 view toward the lower right, and just as small in the frame, with the same wide empty margin around it. But now deployed in artillery siege mode: four heavy hydraulic stabilizer legs swung out from the hull corners and braced down, the hull lowered and locked, and the twin rail barrels tilted up to a steep firing angle, glowing steadily blue, the muzzles well inside the frame. Not firing: no sparks, no lightning, no muzzle flash. "),
    "burrow_scorpion-burrowed": ("burrow_scorpion_idle",
        "The same Subterranean Ambush Scorpion as in the reference image, the same colours, size and 3/4 view toward the lower right, in the same place in the frame. But now burrowed: it is buried in a low round mound of loose dark earth about as wide as its body, and only the glowing amber bands of its back and the tip of its spined tail show through the soil; its legs, claws and head are hidden under the earth. Only the mound and what shows through it, nothing else. "),
}
ROW12_CLIPS = {
    ("railgun_crawler", "siege_mode", AD, "railgun_crawler-siege_mode_reframed_idle"): {
        "enter": "The Railgun Crawler deploys into artillery siege mode: four heavy hydraulic stabilizer legs swing out from the hull corners and brace down, the hull lowers and locks, and the twin rail barrels tilt up to a steep firing angle, glowing steadily blue, the muzzles inside the frame. The tank keeps its place, size and three-quarter facing. Nothing fires: no sparks, no lightning, no discharge. It ends fully deployed and still, exactly as the end frame.",
        "idle": "The deployed Railgun Crawler stands anchored on its four braced stabilizer legs with the long twin rail barrels raised, completely still; only the blue glow along the rails pulses slowly and thin smoke drifts from its stacks. It keeps the same size, pose and place in the frame from start to end. Nothing fires: no sparks, no lightning.",
        "attack": "The deployed Railgun Crawler fires one massive projectile shot: the twin rail barrels stay locked at their steep upward angle the whole time and never lower or turn; a short recoil runs along the barrels, a compact bright blue muzzle flash appears at their tips and stays inside the frame, a puff of smoke rises and fades, then the glow settles. The shell itself is not shown: no tracer, no trail. The tank keeps its place in the frame on its braced legs.",
        "leave": "The deployed Railgun Crawler packs up for travel: the long twin rail barrels tilt down level, pointing forward, the hull rises, and the four stabilizer legs fold back into the hull corners. The tank keeps its place, size and three-quarter facing. Nothing fires. It ends still, ready to drive, exactly as the end frame.",
    },
    ("burrow_scorpion", "burrowed", SS, "burrow_scorpion_idle"): {
        "enter": "The Subterranean Ambush Scorpion digs straight down on the spot, staying one whole, intact body with every leg and claw attached: its legs and claws churn and fling loose dark earth that stays close to it, and it sinks into a growing mound of soil until only a low round mound of dark earth remains, the glowing amber bands of its back and the tip of its spined tail showing through. It ends still, exactly as the end frame.",
        "idle": "A low round mound of loose dark earth hides the buried Subterranean Ambush Scorpion: only the glowing amber bands of its back and the tip of its spined tail show through the soil, completely still, the amber glow pulsing softly. The mound keeps the same size and place in the frame.",
        "attack": "The buried Subterranean Ambush Scorpion attacks at range: the mound heaves and a short row of jagged bone spikes bursts up from the soil at the mound's front edge toward the lower right, stays close to the mound, well inside the frame, then the spikes sink away and the mound settles back to its starting look. No projectiles.",
        "leave": "The mound of dark earth bursts open and the Subterranean Ambush Scorpion heaves itself up out of the soil, shaking off loose earth, unfolding its legs and claws and raising its spined tail; the soil falls away and vanishes until it crouches alone and still in empty space, exactly as the end frame.",
    },
}

# ---- rows 3 to 23: burrowed -------------------------------------------------------------------------------------
# slug: (faction, name, what shows through the soil, the glow that pulses, attack, slices, structure?)
# attack: None, ("melee", <what strikes>), ("ranged", <what fires>) or ("spines",) (the Lurker analogue's spine line),
# from the catalog's burrowed weapon (melee = range below 1, ranged = a projectile or a ranged hit).
BURROWED = {
    "rhino_beetle": (SS, "Bombardier Rhino-Beetle", "the tip of its curved horn and the glowing green ridges of its shell", "the green glow", ("ranged", "its horned head"), "idle walk attack enter leave", False),
    "nectar_worker": (SS, "Forager Ant", "its two antennae and the glowing amber sacs of its abdomen", "the amber glow", ("melee", "its mandibles"), "idle attack cast enter leave", False),
    "razor_mantis": (SS, "Razor Mantis", "the tips of its two folded scythe forelegs and its antennae", "a faint green glow", ("melee", "its two scythe forelegs"), "idle attack enter leave", False),
    "volatile_tick": (SS, "Acid-Burst Beetle", "the top of its glowing acid-green blistered back", "the acid-green glow", ("melee", "its glowing acid-green back, which bursts in a short spray of acid"), "idle attack enter leave", False),
    "mortar_stag": (SS, "Bile-Artillery Beetle", "the open mouth of the bark mortar tube on its back", "a faint green glow", ("ranged", "the bark mortar tube on its back"), "idle attack enter leave", False),
    "thorn_viper": (SS, "Spine-Spitter Cobra", "the top of its hooded head and a few green dorsal spines", "the green glow", None, "idle enter leave", False),
    "stag_behemoth": (SS, "Armored Stag Behemoth", "the tips of its scythe tusks and the mossy armored ridge of its back", "the green glow", ("melee", "its huge scythe tusks"), "idle attack enter leave", False),
    "hive_matron": (SS, "Hive Matron", "the orange leafy crest of her head", "the orange glow", None, "idle enter leave", False),
    "mycelium_shaman": (SS, "Mycelium Shaman", "the mushroom caps and glowing green spots on its back", "the green glow", None, "idle walk enter leave", False),
    "moss_seedpod_dome": (SS, "Moss Seedpod", "the mossy green top of the pod with its glowing green core", "the green core", None, "idle enter leave", True),
    "ghoul_thrall": (NC, "Ghoul Thrall", "its glowing red spiked scalp and the tips of its clawed fingers", "the red glow", ("melee", "its claws"), "idle attack cast enter leave", False),
    "crypt_stalker": (NC, "Feral Ghoul", "its red hood and the tips of its bony claws", "a faint red glow", ("melee", "its bony claws"), "idle attack enter leave", False),
    "blighted_bloater": (NC, "Blighted Bloater", "the top of its swollen stitched belly with its glowing red boils", "the red boils", ("melee", "its swollen belly, which bursts in a short spray of blood-red bile"), "idle attack enter leave", False),
    "necro_mortar": (NC, "Plague Mortar", "the skull-rimmed muzzle of its bone mortar", "a faint red glow", ("ranged", "its skull-rimmed bone mortar"), "idle attack enter leave", False),
    "bone_juggernaut": (NC, "Bone Juggernaut", "the horns of its helmet and the top edge of its shield", "a faint red glow", ("ranged", "its horned helmeted head, spitting"), "idle walk attack enter leave", False),
    "blood_spitter": (NC, "Gargoyle Fiend", "the tips of its folded bat wings and its horns", "a faint red glow", None, "idle enter leave", False),
    "grave_burrower": (NC, "Crypt Fiend", "its horned skull head and a few spined coils of its body", "the red glow of its eyes", ("spines",), "idle attack enter leave", False),
    "abomination_behemoth": (NC, "Abomination Behemoth", "its bony spined back and the tips of its tusks", "a faint red glow", ("melee", "its tusks"), "idle attack enter leave", False),
    "vampire_matriarch": (NC, "Vampire Matriarch", "the tips of her folded red wings and her horned crown", "a faint red glow", None, "idle enter leave", False),
    "necro_acolyte": (NC, "Necromancer Acolyte", "the top of its dark hood and the skull at the top of its staff", "the red glow of the skull", None, "idle walk enter leave", False),
    "grave_cairn": (NC, "Grave Cairn", "the topmost skulls and bones of the cairn with their red glow", "the red glow", None, "idle enter leave", True),
}


def burrowed_kf(name, shows, structure):
    if structure:
        body = (f"The same {name} as in the reference image, the same colours, size and 3/4 view toward the lower right, in "
                f"the same place in the frame. But now burrowed: it has sunk into the ground, and only {shows} peek out of a "
                f"low round mound of loose dark earth about as wide as it is. Only the mound and what shows through it, "
                f"nothing else. ")
    else:
        body = (f"The same {name} as in the reference image, the same colours, size and 3/4 view toward the lower right, in "
                f"the same place in the frame. But now burrowed: it is buried in a low round mound of loose dark earth about "
                f"as wide as its body, and only {shows} show through the soil; the rest of its body is hidden under the "
                f"earth. Only the mound and what shows through it, nothing else. ")
    return body


def burrowed_clip(slice_, fac, name, shows, glow, attack, structure):
    c = COLOUR[fac]
    if slice_ == "enter":
        if structure:
            return (f"The {name} sinks slowly straight down into the ground on the spot, loose dark earth heaping up around "
                    f"it, until only {shows} peek out of a low round mound of soil. It ends still, exactly as the end frame.")
        return (f"The {name} digs straight down on the spot, staying one whole, intact body: it churns and flings loose dark "
                f"earth that stays close to it, and it sinks into a growing mound of soil until only {shows} show through. "
                f"It ends still, exactly as the end frame.")
    if slice_ == "idle":
        return (f"A low round mound of loose dark earth hides the buried {name}: only {shows} show through the soil, "
                f"completely still, {glow} pulsing softly. The mound keeps the same size and place in the frame.")
    if slice_ == "walk":
        return (f"The mound of loose dark earth hiding the buried {name} tunnels forward toward the lower right while "
                f"staying in place in the frame: the soil heaves and ripples along its front edge and settles behind it in a "
                f"steady rhythm, and only {shows} show through. The mound keeps its size and place.")
    if slice_ == "attack":
        if attack[0] == "melee":
            return (f"The buried {name} strikes at close range: it lunges partly up out of the front of the mound toward the "
                    f"lower right with {attack[1]}, a bright {c} impact flash right in front of the mound, well inside the "
                    f"frame, then it sinks back and the mound settles to its starting look. No projectiles.")
        if attack[0] == "ranged":
            return (f"The buried {name} fires a projectile from inside the mound: {attack[1]} pushes up through the soil and "
                    f"fires toward the lower right with a compact bright {c} flash right at the mound's front edge, well "
                    f"inside the frame; the projectile itself is not shown, no trail. Then it sinks back and the mound "
                    f"settles to its starting look.")
        return (f"The buried {name} attacks at range: the mound heaves and a short row of jagged bone spikes with a {c} glow "
                f"bursts up from the soil at the mound's front edge toward the lower right, stays close to the mound, well "
                f"inside the frame, then the spikes sink away and the mound settles back to its starting look. No projectiles.")
    if slice_ == "cast":
        return (f"The buried {name} works from inside the mound: the soil churns and shifts as it digs, small clods of earth "
                f"puff up and fall back onto the mound, and a soft {c} glow pulses once through the soil. Nothing leaves the "
                f"mound, and it settles to its starting look.")
    if slice_ == "leave":
        if structure:
            return (f"The {name} rises slowly straight up out of the ground on the spot, loose dark earth sliding off it, "
                    f"until it stands whole and still in empty space with no soil left, exactly as the end frame.")
        return (f"The mound of dark earth bursts open and the {name} heaves itself up out of the soil, shaking off loose "
                f"earth; the soil falls away and vanishes until it stands alone and still in empty space, exactly as the end "
                f"frame.")
    raise ValueError(slice_)


# ---- rows 24 to 27: other modes ---------------------------------------------------------------------------------
NO_STREAKS = "No speed lines, no air streaks, no motion lines."
OTHER = {
    ("colossus_mech", "high_impact", AD, "Titan AA-Walker"): {
        "kf": "But now in high-impact mode: the rocket pods on its shoulders have folded open into two long heavy cannons pointing up at a steep angle, the muzzles well inside the frame. Standing still, not firing. ",
        "enter": "The Titan AA-Walker reconfigures its shoulder weapons: the rocket pods on its shoulders unlock and fold open into two long heavy cannons that tilt up to a steep angle, the muzzles inside the frame. It keeps its place, size and three-quarter facing. Nothing fires. It ends still, exactly as the end frame.",
        "idle": "The Titan AA-Walker stands still in high-impact mode with its two long shoulder cannons raised; only a faint cyan glow along the cannons pulses slowly. It keeps the same size, pose and place in the frame. Nothing fires.",
        "walk": "The Titan AA-Walker in high-impact mode moves forward toward the lower right while walking in place: heavy stomping strides, the body rocking with each step, the two long shoulder cannons staying raised. It keeps its size and place in the frame. Nothing fires.",
        "attack": "The Titan AA-Walker in high-impact mode fires a projectile from each raised shoulder cannon, one after the other: a short recoil, a compact bright electric cyan-white muzzle flash at each tip that stays inside the frame, a puff of smoke, then the glow settles. The shells themselves are not shown: no tracer, no trail.",
        "leave": "The Titan AA-Walker folds its two long shoulder cannons back down and closes them into rocket pods on its shoulders. It keeps its place, size and three-quarter facing. Nothing fires. It ends still, exactly as the end frame.",
    },
    ("vector_interceptor", "assault_mode", AD, "Vector Interceptor"): {
        "kf": "But now landed in assault mode: the jet has transformed into a two-legged walking mech standing on the ground, its wings folded up against its back, two sturdy armored legs unfolded beneath the fuselage, and a twin-barrelled gun pointing forward under its nose. Standing still, not firing. ",
        "enter": "The Vector Interceptor lands and transforms on the spot: its wings fold up against its back, two sturdy armored legs unfold from beneath the fuselage and plant on the ground, and a twin-barrelled gun swings down under its nose. It keeps its place, size and three-quarter facing. Nothing fires. It ends still, standing, exactly as the end frame. " + NO_STREAKS,
        "idle": "The landed Vector Interceptor stands on its two armored legs in assault mode, completely still; only its cyan engine lights pulse slowly. It keeps the same size, pose and place in the frame. Nothing fires.",
        "walk": "The landed Vector Interceptor moves forward toward the lower right while walking in place on its two armored legs: a clear striding mech gait, the body bobbing with each step, wings folded on its back. It keeps its size and place in the frame. Nothing fires.",
        "attack": "The landed Vector Interceptor fires a burst of projectiles from its twin-barrelled gun toward the lower right: rapid compact electric cyan-white muzzle flashes right at the barrels, well inside the frame, the barrels spinning; the bullets themselves are not shown, no tracers, no trails.",
        "leave": "The landed Vector Interceptor transforms back into a jet on the spot: the twin-barrelled gun swings up, the two legs fold back into the fuselage, and the wings unfold out to the sides as it lifts into a hover. It keeps its place, size and three-quarter facing. Nothing fires. It ends still, hovering, exactly as the end frame. " + NO_STREAKS,
    },
    ("sky_bastion", "defender_mode", AD, "Sky Bastion"): {
        "kf": "But now in defender mode: hovering in place, a heavy cannon has unfolded from its belly and points straight down below it, a small ring of cyan light glowing at the cannon's muzzle, well inside the frame. Not firing. ",
        "enter": "The Sky Bastion deploys into defender mode while hovering in place: a heavy cannon unfolds from its belly and swings to point straight down below it, and a small ring of cyan light lights up at its muzzle. It keeps its place, size and three-quarter facing. Nothing fires. It ends still, exactly as the end frame. " + NO_STREAKS,
        "idle": "The Sky Bastion hovers in place in defender mode with its belly cannon pointing straight down, a slight slow bob, the small cyan ring at the muzzle pulsing slowly. It keeps the same size, pose and place in the frame. Nothing fires. " + NO_STREAKS,
        "attack": "The Sky Bastion in defender mode fires a projectile straight down from its belly cannon: a short recoil and a compact bright electric cyan-white muzzle flash just below the cannon, well inside the frame, then the glow settles. The shell itself is not shown: no tracer, no trail. " + NO_STREAKS,
        "leave": "The Sky Bastion leaves defender mode while hovering in place: the cyan ring at the muzzle goes out and the belly cannon folds back up into its hull. It keeps its place, size and three-quarter facing. Nothing fires. It ends still, exactly as the end frame. " + NO_STREAKS,
    },
    ("stealth_eye_orb", "surveillance", CE, "Stealth Eye Orb"): {
        "kf": "But now in surveillance mode: hovering perfectly still, its silver outer ring has opened out into a wider ring of thin sensor vanes around the orb, and its violet lens glows brighter. ",
        "enter": "The Stealth Eye Orb enters surveillance mode while hovering in place: its silver outer ring opens out into a wider ring of thin sensor vanes around the orb, and its violet lens brightens. It keeps its place, size and three-quarter facing. It ends still, exactly as the end frame. " + NO_STREAKS,
        "idle": "The Stealth Eye Orb hovers perfectly still in surveillance mode, its ring of sensor vanes spread around it; only the violet lens pulses slowly. It keeps the same size, pose and place in the frame. " + NO_STREAKS,
        "leave": "The Stealth Eye Orb leaves surveillance mode while hovering in place: its ring of sensor vanes folds back into its silver outer ring, and its violet lens dims to its normal glow. It keeps its place, size and three-quarter facing. It ends still, exactly as the end frame. " + NO_STREAKS,
    },
}
OTHER_SLICES = {"colossus_mech": "idle walk attack enter leave", "vector_interceptor": "idle walk attack enter leave",
                "sky_bastion": "idle attack enter leave", "stealth_eye_orb": "idle enter leave"}
SAME_MODE = ("The same {name} as in the reference image: exactly the same design, colours, proportions, size, place in the "
             "frame and 3/4 view toward the lower right. ")


def chain(slug, mode, slice_, idle):
    """Start and end picture (keyframe stems) of a mode slice."""
    m = f"{slug}-{mode}"
    return {"enter": (idle, m), "leave": (m, idle)}.get(slice_, (m, m))


def build():
    kf, clips = {}, {}

    def clip(slug, mode, fac, idle, slice_, text):
        start, end = chain(slug, mode, slice_, idle)
        clips[f"{slug}-{mode}_{slice_}"] = {"frame": start, "end_frame": end, "faction": fac, "prompt": text + " " + CLIP_END}

    for m, (ref, body) in ROW12_KF.items():
        kf[m] = {"ref": ref, "prompt": body + KF_END}
    for (slug, mode, fac, idle), texts in ROW12_CLIPS.items():
        for slice_, text in texts.items():
            clip(slug, mode, fac, idle, slice_, text)
    for slug, (fac, name, shows, glow, attack, slices, structure) in BURROWED.items():
        kf[f"{slug}-burrowed"] = {"ref": f"{slug}_idle", "prompt": burrowed_kf(name, shows, structure) + KF_END}
        for slice_ in slices.split():
            clip(slug, "burrowed", fac, f"{slug}_idle", slice_, burrowed_clip(slice_, fac, name, shows, glow, attack, structure))
    for (slug, mode, fac, name), t in OTHER.items():
        kf[f"{slug}-{mode}"] = {"ref": f"{slug}_idle", "prompt": SAME_MODE.format(name=name) + t["kf"] + KF_END}
        for slice_ in OTHER_SLICES[slug].split():
            clip(slug, mode, fac, f"{slug}_idle", slice_, t[slice_])
    return kf, clips


if __name__ == "__main__":
    kf, clips = build()
    assert len(kf) == 27, len(kf)
    assert len(clips) == 8 + 82 + 17, len(clips)
    add(sys.argv[1], kf)
    add(sys.argv[2], clips)
