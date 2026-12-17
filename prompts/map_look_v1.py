"""Compose the map-look v1 image requests (plan docs/plans/2026-12-16-map-look.md D-11/D-12, route V).

Writes prompts/map_look_v1.json: {name: prompt}. Reads the g3 art-style sentence from kf_g3.py's source with `ast`
(importing kf_g3.py would rewrite kf_g3.json).  Usage: python3 prompts/map_look_v1.py  (from the repository root).
"""
import ast
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent


def g3_style_sentence():
    """The 'Art style: ...' sentence of kf_g3.py's SUFFIX, verbatim."""
    tree = ast.parse((HERE / "kf_g3.py").read_text())
    for node in tree.body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "SUFFIX":
            suffix = ast.literal_eval(node.value)
            start = suffix.index("Art style:")
            return suffix[start: suffix.index("not a photo.") + len("not a photo.")]
    raise SystemExit("SUFFIX not found in kf_g3.py")


STYLE = g3_style_sentence()

# D-12: ground and cliff textures (opaque, seamless, top-down, square).
GROUND = ("Stylized hand-painted sci-fi RTS ground texture, even diffuse lighting, no shadows, no perspective, no text, "
          "no watermark, square, seamless and tileable on all four edges. Low contrast so small units stay readable. "
          "Palette: grey-brown regolith, gunmetal, teal and cyan accents, basalt blue-black.")
OPAQUE = {
    "regolith_cracked": "Seamless tileable top-down texture of dry grey-brown alien regolith split by a network of fine shallow cracks, a few small pebbles.",
    "regolith_gravel": "Seamless tileable top-down texture of coarse grey-brown gravel and small angular rocks densely packed, alien regolith.",
    "lumen_moss_patchy": "Seamless tileable top-down texture of short teal alien moss thinning into bare grey-brown regolith in irregular patches, faint glowing spores.",
    "deck_plating_grid": "Seamless tileable top-down texture of clean sci-fi metal deck plating, exactly a 4 by 4 grid of equal square panels filling the image edge to edge, every panel bordered by a straight dark seam groove, rivets at the corners, subtle scratches, brushed gunmetal with faint cyan accent lines, medium-dark value.",
    "deck_plating_worn": "Seamless tileable top-down texture of worn scorched sci-fi metal deck plating, exactly a 4 by 4 grid of equal square panels filling the image edge to edge with straight seams, rivets, soot, scratches, darker gunmetal with faint cyan accent lines.",
    "basalt_wall_mossy": "Seamless tileable texture of a vertical dark basalt cliff face with layered strata, teal alien moss and dust collected on the ledges, front view.",
    "terrain_macro": "Seamless tileable top-down texture of very soft large-scale mottling in muted grey-brown, slate blue and faint teal, like aerial photography of dusty ground from very high altitude, low contrast, no small details.",
    "ground_detail": "Seamless tileable top-down greyscale texture of fine sand grain and tiny pebble relief, uniform density, no large features, neutral grey.",
}

# D-12: decals (native alpha).
DECAL_RULE = ("Seen straight from above, flat, no perspective, no cast shadow, on a transparent background (PNG with "
              "alpha channel): only the subject, no backdrop, no ground, no text, no watermark, nothing touching the "
              "image border, with a clear empty margin on all sides. Square.")
DECALS = {
    "crack_web": "A web of dark fractures in rocky ground, only the cracks and their dark edges.",
    "crack_line": "A single long jagged fissure in rocky ground.",
    "scorch_mark": "A sooty black blast scorch mark with a faint burnt-orange rim.",
    "oil_stain": "A dark iridescent oil and coolant stain with drips.",
    "moss_patch": "An irregular patch of short teal glowing alien moss.",
    "rubble_scatter": "A loose scatter of small grey rock chips and metal scraps.",
    "tread_tracks": "Two parallel worn vehicle tread tracks pressed into dust, a short straight stretch.",
}

# D-12: sprites (native alpha).
SPRITE_RULE = ("One object, centred, seen from a high three-quarter view about 58 degrees from above, soft key light "
               "from the upper left, no cast shadow, no ground, no platform, on a transparent background (PNG with "
               "alpha channel): only the object, no backdrop, nothing touching the image border, with a clear empty "
               "margin on all sides, no text, no watermark. Square.")
SPRITES = {
    "spire_tree": "A tall slender alien tree with a twisted dark trunk and clusters of glowing teal seed pods.",
    "fungal_tree": "A large alien mushroom tree with a broad violet cap and a pale stalk.",
    "crystal_pillar": "A tall cluster of jagged pale cyan crystal pillars growing from a rock base.",
    "ruined_column": "A broken sci-fi stone and metal column, weathered, half collapsed, with exposed cables.",
    "antenna_mast": "A bent abandoned sci-fi antenna mast with a broken dish and dangling cables.",
    "boulder_large": "One large rounded grey-brown boulder with dark cracks.",
    "boulder_cluster": "A cluster of three grey-brown boulders of different sizes.",
    "rock_small": "A few small flat grey stones.",
    "crystal_shards": "A small cluster of glowing cyan crystal shards sticking out of the ground.",
    "shrub_teal": "A low round alien shrub with teal leaves and tiny glowing buds.",
    "shrub_dry": "A low dry thorny alien shrub with grey-brown twigs.",
    "grass_tuft_a": "A tuft of tall thin teal alien grass blades.",
    "grass_tuft_b": "A tuft of short curly olive alien grass with tiny pale flowers.",
    "glow_flowers": "A small bed of low alien flowers with softly glowing magenta petals.",
    "debris_plates": "A pile of bent scrap metal plates and bolts.",
    "pipe_segment": "A short broken industrial pipe segment lying on its side.",
    "crate_wreck": "A crushed sci-fi cargo crate, dented, lid open.",
    "ruin_wall": "A ruined fragment of a sci-fi wall with a broken window frame.",
}

out = {}
for name, subject in OPAQUE.items():
    out[name] = f"{subject} {GROUND}"
for name, subject in DECALS.items():
    out[name] = f"{subject} {STYLE} {DECAL_RULE}"
for name, subject in SPRITES.items():
    out[name] = f"{subject} {STYLE} {SPRITE_RULE}"
assert len(out) == 33, len(out)
(HERE / "map_look_v1.json").write_text(json.dumps(out, indent=1) + "\n")
print(len(out))
