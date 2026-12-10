"""State keyframe prompts (from the approved idle keyframe as reference) and clip prompts, g3, four factions.

Owner notes applied: idle calm (no fast glow, no building-like activity), walk clearly differs from idle with its
own keyframe (mechanical flyers: mild rear exhaust; creature flyers: thrust strokes), attack shows a bright cue in
the first frames in the faction's one attack colour, melee vs ranged differ, construction differs from production,
damaged loops for units and buildings, hard cuts between states are fine.
"""
import json

R = json.load(open("roster.json"))
COLOUR = {"automaton_directorate": "electric cyan-white", "cosmic_enclave": "violet",
          "sylvan_swarm": "acid-green", "nocturne_coven": "blood-red"}
BUILD = {
    "automaton_directorate": "steel scaffolding and yellow construction cranes around it, bare metal frames where plates are still missing, cyan welding sparks at the seams",
    "cosmic_enclave": "only partly materialised: its lower half solid chrome, its upper half a glowing violet wireframe outline still forming",
    "sylvan_swarm": "still growing out of a glistening green slimy cocoon of moss and roots, half of it covered in translucent membrane",
    "nocturne_coven": "half raised from the earth: bare black-stone walls with missing upper parts, bone scaffolding, blood-red runes glowing on the stones",
}
DAMAGE = {
    "automaton_directorate": "dented and scorched armour plates, a cracked seam spitting cyan sparks, small fires and dark smoke",
    "cosmic_enclave": "cracked chrome panels, a fractured violet crystal flickering, small fires and dark smoke",
    "sylvan_swarm": "torn chitin, oozing green slime from wounds, small fires and dark smoke",
    "nocturne_coven": "cracked stone and bone, bleeding blood-red embers from the cracks, small fires and dark smoke",
}
SAME = "The same {name} as in the reference image: exactly the same design, colours, proportions, size and 3/4 view toward the lower right. Do not add legs, wheels, wings or any part the reference does not have."
KF_END = ("Stylized hand-painted 3D game art, painterly, clean dark outlines, not photorealistic. The whole subject fully in "
          "frame and centred with a clear empty margin. Transparent background (PNG with alpha channel): only the subject, "
          "no backdrop, no floor, no platform, no ground shadow, no text. 16:9 landscape.")
CLIP_END = ("Static locked-off camera, no camera movement, no zoom, no cuts. The background stays a perfectly flat uniform "
            "neutral mid-grey (#808080) throughout: no floor, no shadows, no gradient, no lighting changes. The subject stays "
            "in place, keeps its size and its 3/4 view toward the lower right. Stylized hand-painted game art exactly like the "
            "start frame. Seamless loop: the last frame matches the first.")


KFP = json.load(open("kf_g3.json"))
def hover_drawn(e): return any(w in KFP[e["slug"] + "_idle"]["prompt"].split("Faction look")[0].lower() for w in ("hover", "float", "levitat", "drifting", "saucer", "balloon"))
def flyer(e): return "flying" in e["tags"] or hover_drawn(e)
def mech(e): return "mechanical" in e["tags"]
def fixed(e): return any(w in e["slug"] for w in ("cocoon", "egg"))


def walk_kf(e):
    if flyer(e) and mech(e):
        pose = "now flying fast forward toward the lower right: body pitched slightly forward, engines tilted back with a small soft exhaust glow at the rear (dim, not a flash)"
    elif flyer(e):
        pose = "now flying fast forward toward the lower right: body stretched and pitched forward, wings in a strong downstroke"
    else:
        pose = "now in mid-stride moving forward toward the lower right: body leaning forward, one leg pushing off, the other reaching forward"
    return pose[0].upper() + pose[1:] + ", weapons not firing."


def attack_kf(e):
    c = COLOUR[e["faction"]]
    if "melee" in e["tags"]:
        return f"Now striking at close range toward the lower right: claws, blades or weapon swung forward at full extension, a bright {c} impact flash right in front of it."
    return f"Now firing toward the lower right: weapon aimed forward, a bright {c} muzzle flash at the weapon and a projectile glowing {c} just leaving it."


def clip(e, state):
    c = COLOUR[e["faction"]]
    if state == "idle" and e["kind"] == "structure":
        return ("The complete building stands still. Only slow, quiet ambient life: a soft slow glow pulse in its windows, "
                "lights or crystals, a thin wisp of smoke from a chimney if it has one. Nothing is being built: no sparks, no "
                "scaffolding, no flashes.")
    if state == "idle":
        if flyer(e) and mech(e):
            move = "hovers calmly in place with a slight slow bob, turbines pointing downward, no exhaust flame"
        elif flyer(e):
            move = "hovers calmly in place with slow gentle wing movements and a slight bob"
        elif fixed(e):
            move = "rests still, pulsing very slowly and softly"
        else:
            move = "stands calmly in place with slow gentle breathing, the head turning slightly and back"
        return f"The {e['name']} {move}. Calm and slow: any glow pulses at most once, slowly. No firing, no flashes, no muzzle effects, no walking."
    if state == "walk":
        if flyer(e) and mech(e):
            move = "flies fast forward toward the lower right while holding its place in the frame, body pitched forward, a small soft steady exhaust glow at the rear (dim, never a flash), faint air streaks rushing backward"
        elif flyer(e):
            move = "flies fast forward toward the lower right while holding its place in the frame, wings beating in strong thrusting strokes, faint air streaks rushing backward"
        else:
            move = "moves forward toward the lower right while walking in place: a clear striding gait, the body leaning forward and bobbing with each step, legs pushing off, a little dust kicked back at its feet"
        return f"The {e['name']} {move}. It never fires: no flashes, no projectiles."
    if state == "attack":
        if "melee" in e["tags"]:
            act = f"strikes at close range toward the lower right: a bright {c} impact flash right in front of it within the first few frames, then it pulls back and strikes again"
        else:
            act = f"fires toward the lower right: a bright {c} muzzle flash and a projectile glowing {c} leave its weapon within the first few frames, a short recoil, then it fires again"
        return f"The {e['name']} {act}. The bright {c} flash is the clearest thing in the clip."
    if state == "construct":
        return (f"The unfinished building stays half built and keeps its shape: construction continues slowly but never finishes "
                f"({BUILD[e['faction']].split(':')[0]}). Construction activity only, nothing is produced or launched.")
    if state == "damaged":
        return (f"The damaged {e['name']} stays in place{' hovering' if flyer(e) else ''}. Small flickering fires burn, dark grey smoke "
                f"rises, sparks and embers drift. It does not fire.")


kf, clips = {}, {}
for e in R:
    s, name = e["slug"], e["name"]
    same = SAME.format(name=name)
    ref = f"{s}_idle"
    states = ["idle", "damaged"]
    if e["kind"] == "structure":
        states += ["construct"]
        kf[f"{s}_construct"] = {"ref": ref, "prompt": f"{same} But unfinished and under construction: {BUILD[e['faction']]}. {KF_END}"}
    else:
        if not fixed(e):
            states += ["walk"]
            kf[f"{s}_walk"] = {"ref": ref, "prompt": f"{same} {walk_kf(e)} {KF_END}"}
        if "fighting" in e["tags"]:
            states += ["attack"]
            kf[f"{s}_attack"] = {"ref": ref, "prompt": f"{same} {attack_kf(e)} {KF_END}"}
    kf[f"{s}_damaged"] = {"ref": ref, "prompt": f"{same} But battle-damaged: {DAMAGE[e['faction']]}. Same pose as the reference. {KF_END}"}
    for st in states:
        clips[f"{s}_{st}"] = {"frame": f"{s}_{st}", "faction": e["faction"], "prompt": clip(e, st) + " " + CLIP_END}

json.dump(kf, open("kf_states_g3.json", "w"), indent=1)
json.dump(clips, open("clips_g3.json", "w"), indent=1)
from collections import Counter
print(len(kf), "state keyframes;", len(clips), "clips", Counter(k.rsplit("_", 1)[1] for k in clips))
