"""Compose g3 idle keyframe prompts (Nano Banana 3, transparent PNG) for the four factions."""
import json, re

SUFFIX = ("Art style: stylized hand-painted 3D game art, painterly, bold chunky proportions and a clear readable "
          "silhouette, clean dark outlines; not photorealistic, not a photo. Isometric 3/4 view from above, facing "
          "toward the lower right. The whole subject fully in frame and centred, with a clear empty margin on all "
          "sides. Even neutral white light from the front. Transparent background (PNG with alpha channel): only the "
          "subject, no backdrop, no floor, no ground, no platform, no base, no ground shadow, no text. 16:9 landscape.")

FACTION = {
    "automaton_directorate": "Faction look (Automaton Directorate): rugged industrial robots and machines of chunky "
        "yellow, cobalt-blue and gunmetal armour plates with rivets and hazard stripes, round cyan optics. Its energy "
        "and weapon glows are always electric cyan-white, with small sparks as its signature.",
    "cosmic_enclave": "Faction look (Cosmic Enclave): sleek retro-futuristic alien technology of polished chrome and "
        "pearl-white silver with deep violet trim, faceted glowing violet crystals and diamonds set into it as its "
        "signature. Its energy and weapon glows are always violet.",
    "sylvan_swarm": "Faction look (Sylvan Swarm): forest insects, larvae and living plants of emerald green and dark "
        "iridescent chitin with amber accents, bioluminescent glowing green orbs and glistening slimy green ooze as "
        "its signature. Its attack glows are always acid green.",
    "nocturne_coven": "Faction look (Nocturne Coven): gothic undead, vampires and bat-winged creatures, black stone, "
        "bone-white bone, dark iron and crimson leather. Its glows are always blood-red (eyes, runes, windows, blood), "
        "never green.",
}

POSE = {
    ("unit", "flying", "mechanical"): "Pose: hovering calmly in place, engines and turbines pointing downward, weapons "
        "lowered and dark, no exhaust flame, no muzzle flash, no effects in the air.",
    ("unit", "flying", "biological"): "Pose: hovering calmly in place, wings spread and held still, no attack, no "
        "effects in the air.",
    ("unit", "ground", None): "Pose: standing calmly at rest, weapons lowered and not firing, no muzzle flash, no "
        "effects in the air.",
    ("structure",): "A complete, intact building at rest: no scaffolding, no construction, no workers, no smoke, no "
        "production activity.",
}

COVEN = {
    "bone_juggernaut": "Bone Juggernaut: a hulking armoured skeleton warrior, ribcage and skull inside heavy black iron plate armour with bone spikes, horned helm with glowing red eyes, a spiked mace in one hand and a tall bone-and-wood tower shield in the other.",
    "ghoul_thrall": "Ghoul Thrall: a hunched, pale grey ghoul labourer with long clawed hands, ragged crimson loincloth and bandages, a small cluster of dark red blood crystals growing on its back, red eyes.",
    "crypt_stalker": "Crypt Stalker: a lean, crouching skeletal ghoul in a torn crimson hood, grinning skull face with red eyes, very long bony arms ending in hooked claws, ready to pounce.",
    "blighted_bloater": "Blighted Bloater: a swollen, stitched-together undead brute with a huge round belly sac of bubbling glowing blood-red boils, small head with red eyes, short thick legs.",
    "necro_mortar": "Necro Mortar: a skeletal four-legged crawler carrying a heavy bound iron-and-bone siege mortar on its back, the mortar's skull-shaped muzzle glowing blood-red inside, iron bands and spikes.",
    "blood_spitter": "Blood Spitter: a hunched, horned gargoyle-like demon of dark grey stone hide with folded leathery bat wings, a wide jaw glowing blood-red from within.",
    "grave_burrower": "Grave Burrower: a long armoured bone wyrm, a serpentine body of overlapping dark bone plates with a spined tail, a horned dragon-like skull head with red eyes.",
    "vampire_bat_fiend": "Vampire Bat Fiend: a lean winged demon bat with wide crimson membrane wings, a dark furred body, small horns, a fanged face with glowing red eyes.",
    "dread_gargoyle": "Dread Gargoyle: a heavy winged gargoyle of black stone and dark iron armour plates, horned head, huge tattered black bat wings, clawed hands and feet, faint red eyes.",
    "dread_nosferatu": "Dread Nosferatu: a tall pale bald vampire lord with pointed ears, a high-collared black-and-crimson armoured coat, a long tattered cloak flaring into bat-wing shapes, red eyes.",
    "abomination_behemoth": "Abomination Behemoth: an enormous four-legged stitched flesh abomination, pale bloated muscle covered in stitches and iron staples, chains across its back, two big curved bone tusks, red eyes.",
    "vampire_matriarch": "Vampire Matriarch: a regal horned vampire queen with huge crimson bat wings dotted with glowing red gems, black spiked armour and a long flowing blood-red gown.",
    "necro_acolyte": "Necro Acolyte: a small hooded necromancer in a tattered purple-black robe, face hidden in shadow, holding a crooked wooden staff topped with a small skull glowing faint red.",
    "spectral_lasher": "Spectral Lasher: a floating hooded wraith of translucent grey-violet rags with a skull face, several long whip-like blood-red spectral tendrils trailing from its body.",
    "soul_lantern": "Soul Lantern: a large floating spherical iron cage lantern with skulls and spikes around its rim and a ring on top, a swirling blood-red soul flame burning inside.",
    "blood_batling": "Blood Batling: a small chubby red vampire bat with spread crimson wings, big ears, tiny fangs and glowing red eyes.",
    "crypt_citadel": "Crypt Citadel: a large sprawling gothic cathedral fortress of black stone with many sharp spires and pointed arches, a central courtyard with a glowing blood-red crystal heart, red-lit stained-glass windows.",
    "vampire_keep": "Vampire Keep: a gothic black-stone castle keep with tall pointed spires, red stained-glass windows, a grand staircase and a blood fountain in front.",
    "cathedral_of_night": "Cathedral of Night: a towering dark-red gothic cathedral with twin needle spires, a large glowing red rose window and flying buttresses.",
    "blood_well": "Blood Well: a wide round well of carved dark stone with gargoyle statues and chains on its rim, a swirling vortex of glowing blood inside.",
    "graveyard_pit": "Graveyard Pit: a sunken graveyard pit with crumbling tombstones, an iron fence and dead trees around a deep open grave glowing with blood-red mist.",
    "alchemical_ossuary": "Alchemical Ossuary: a small gothic chapel of grey stone and slate decorated with skulls and bones, red glass potion bottles on the roof and a glowing red doorway.",
    "bone_turret": "Bone Spine Turret: a tall upright tower of fused golden-brown bones and ribs with long spikes, glowing blood-red inside, standing on a round stone plinth.",
    "gargoyle_perch": "Gargoyle Perch: a slender gothic stone watchtower with gargoyle statues on its corners and a glowing red crystal beacon on top.",
    "flesh_forge": "Flesh Forge: a hunched gothic workshop with a steep dark slate roof, huge curved bone ribs arching over it, a horned skull above the door, hanging chains and a glowing red furnace grate.",
    "plague_vat": "Plague Vat: a giant round iron-bound stone cauldron with skull decorations and pipes, filled with bubbling glowing blood-red liquid.",
    "gargoyle_rookery": "Gargoyle Rookery: a tall jagged gothic rookery tower of dark red stone with many arched nesting niches lit blood-red inside.",
    "catacomb_shaft": "Catacomb Shaft: a small stone crypt entrance with a carved skull frieze, mossy stone steps and an open iron door glowing red within.",
    "belfry_spire": "Belfry Spire: a very tall thin gothic bell tower of black stone with narrow red-lit windows and a sharp pointed roof.",
    "blood_belfry": "Blood Belfry: a tall ornate gothic spire cluster of dark crimson stone with hanging chains and many small pointed towers glowing blood-red.",
    "necromancy_sanctum": "Necromancy Sanctum: an open circular gothic shrine of dark stone arches with large skulls on its pillars, a black altar in the centre with a blood-red flame.",
    "shadow_tunnel": "Shadow Tunnel: a massive stone gateway arch lined with skulls and spikes, framing a swirling dark portal with a blood-red glow.",
    "abomination_vault": "Abomination Vault: a squat crenellated black-stone fortress with two giant curved bone tusks flanking a chained red-glowing iron gate.",
}

ENCLAVE_BUILDINGS = {
    "citadel_nexus_dome": "Citadel Nexus: a large stepped alien pyramid of polished chrome and pearl-white panels, a floating violet crystal at its apex and glowing violet seams.",
    "psi_pylon_dome": "Psi Pylon: a slender floating violet crystal obelisk held between curved chrome fins above a small silver pedestal.",
    "rift_siphon_dome": "Rift Siphon: a squat chrome extractor ring with three curved silver arms around a glowing violet energy vent.",
    "warp_gate_dome": "Warp Gate: a tall chrome archway gate with violet crystal pylons on each side and a shimmering violet portal surface.",
    "phase_gate_dome": "Phase Gate: a round chrome portal disc standing upright on a curved silver frame, rimmed with small violet crystals.",
    "crystalline_forge_dome": "Crystalline Forge: a chrome dome workshop with large faceted violet crystals growing through its roof.",
    "tesla_sentinel_dome": "Tesla Sentinel: a tall chrome defence spire with stacked silver rings and a violet crystal tip.",
    "harmonic_recharge_dome": "Harmonic Recharge: a low round chrome battery shrine with a ring of small violet crystals around a glowing violet core.",
    "cybernetics_conduit_dome": "Cybernetics Conduit: a chrome tower of interlocking silver conduits and panels with violet crystal nodes.",
    "templar_conclave_dome": "Templar Conclave: an elegant chrome temple with tall curved silver pillars and a floating violet crystal disc above it.",
    "stellar_portal_dome": "Stellar Portal: a wide chrome landing ring with two tall curved silver arms and a large violet crystal at the centre.",
    "robotic_foundry_dome": "Robotic Foundry: a broad chrome factory hall with smooth domed roofs, robotic arms and violet light strips.",
    "psionic_archives_dome": "Psionic Archives: a tall chrome and pearl-white library spire with stacked rings of floating violet crystal tablets.",
    "void_sanctuary_dome": "Void Sanctuary: a dark chrome cloister with pointed silver arches around a dim violet crystal shrine.",
    "robotic_assembly_bay_dome": "Robotic Assembly Bay: a chrome workshop with a large open bay door, crane arm and violet indicator crystals.",
    "celestial_beacon_dome": "Celestial Beacon: a tall chrome tower with an open silver ring at the top holding a bright violet star crystal.",
}

SWARM_EXTRA = {
    "ravager_cocoon": "Mortar Stag Cocoon: a hardened, glossy dark-green chitin husk, oval and upright, cracked seams oozing glistening green slime.",
    "lurker_egg": "Burrow Scorpion Egg: a large leathery dark-green egg with amber veins, half wrapped in moss, a faint glowing green orb shape inside.",
    "brood_lord_cocoon": "Spore Matriarch Cocoon: a large drifting chitin pod of dark green plates with amber spore pods along its seams, hovering.",
    "baneling_cocoon": "Acid-Burst Beetle Cocoon: a small swollen acid-green husk, translucent and glistening with slime, a curled insect shape inside.",
    "amber_ferry_dome": "Amber Ferry Balloon: a huge buoyant spore balloon of amber and green membrane with hanging ventral carrier sacs and short tentacles, hovering.",
    "amber_ferry_cocoon": "Amber Ferry Balloon Cocoon: a sagging amber husk with green veins, hanging ventral sacs half grown, hovering.",
    "grove_larva": "Grove Larva: a small soft pale-green grub with segmented body, tiny legs and amber spots.",
    "grove_larva_egg": "Grove Larva Egg: a round rind-hard green egg with amber cracks and a faint glowing green orb inside.",
}

DROP = re.compile(r",?\s*[^,.]*(frame|no characters|no other|fully visible|empty space|whole and c|backdrop|lit softly|ready stance|no floor|no shadow)[^,.]*", re.I)


def clean(t):
    t = DROP.sub("", t).strip()
    return t if t.endswith(".") else t + "."


def pose(e):
    if e["kind"] == "structure":
        return POSE[("structure",)]
    if "flying" in e["tags"]:
        return POSE[("unit", "flying", "mechanical" if "mechanical" in e["tags"] else "biological")]
    return POSE[("unit", "ground", None)]


roster = json.load(open("roster.json"))
out = {}
for e in roster:
    s = e["slug"]
    desc = COVEN.get(s) or ENCLAVE_BUILDINGS.get(s) or SWARM_EXTRA.get(s)
    if not desc:
        desc = clean(e["prompts"]["Idle"]) if e["prompts"].get("Idle") else f"{e['name']}: {e['lore']}"
    out[f"{s}_idle"] = {"faction": e["faction"], "kind": e["kind"],
                        "prompt": " ".join([desc, FACTION[e["faction"]], pose(e), SUFFIX])}
json.dump(out, open("kf_g3.json", "w"), indent=1)
print(len(out))
