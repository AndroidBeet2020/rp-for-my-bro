#!/usr/bin/env python3
"""Rebuild the six Aurora items from the original StormRise resource pack."""

import argparse
from copy import deepcopy
from pathlib import Path
import json
import zipfile

from PIL import Image, ImageDraw


ROOT = Path(__file__).resolve().parents[1]
NAMESPACE = "assets/stormwinter"
MODEL = f"{NAMESPACE}/models/item/season"
TEXTURE = f"{NAMESPACE}/textures/item/season"
ATLAS_NAME = "stormwinter:item/season/aurora_facets"
ITEMS = ("sword", "axe", "pickaxe", "staff", "crown", "sphere")
FACES = ("north", "south", "east", "west", "up", "down")

# Shadow, body, light, highlight. The three UV variants use the same material ramp.
PALETTES = {
    "ice": ("#456A96", "#6DA9D2", "#A9DFEC", "#DEF0DE"),
    "edge": ("#547196", "#8BBACE", "#C7E9E8", "#F2F4DB"),
    "indigo": ("#2C4262", "#4D6996", "#6F91B7", "#A4BFCD"),
    "metal": ("#38394F", "#626B86", "#A2B0BE", "#E1DDD0"),
    "gold": ("#694044", "#AA6E45", "#DBA15C", "#F7D594"),
    "leather": ("#372E47", "#593E51", "#886061", "#AD8171"),
    "aqua": ("#2B626D", "#399D9F", "#69CCBA", "#A7DDC2"),
    "violet": ("#443865", "#7859A2", "#A985C6", "#D7B3D3"),
    "ruby": ("#522C49", "#8D455C", "#C66A73", "#EAA79C"),
}
LOOKUP = {
    (0, 0): "edge", (1, 0): "ice", (2, 0): "indigo", (3, 0): "edge",
    (4, 0): "aqua", (5, 0): "violet", (6, 0): "aqua", (7, 0): "gold",
    (1, 1): "indigo", (2, 1): "leather", (3, 1): "metal", (4, 1): "metal",
    (5, 1): "ruby", (6, 1): "indigo", (0, 2): "edge",
}


def build_atlas():
    image = Image.new("RGB", (128, 128))
    for row, (name, (dark, body, light, bright)) in enumerate(PALETTES.items()):
        # Tiles are stored as 16×16 surfaces with a 1px margin in the UV map.
        for variant in range(3):
            tile = Image.new("RGB", (16, 16), body if variant != 1 else dark)
            draw = ImageDraw.Draw(tile)
            if variant == 0:
                draw.polygon(((0, 0), (12, 0), (10, 4), (7, 4), (7, 8),
                              (4, 8), (3, 13), (0, 13)), fill=light)
                draw.polygon(((0, 0), (7, 0), (7, 2), (4, 2), (4, 5), (0, 5)), fill=bright)
                draw.polygon(((15, 5), (15, 15), (5, 15), (7, 12), (11, 12),
                              (11, 9), (13, 9), (13, 5)), fill=dark)
            elif variant == 1:
                draw.polygon(((0, 0), (15, 0), (15, 3), (10, 4), (7, 8),
                              (4, 8), (4, 12), (0, 12)), fill=body)
                draw.line((0, 0, 10, 0), light, width=2)
            else:
                draw.rectangle((0, 0, 15, 15), fill=light)
                draw.polygon(((0, 0), (12, 0), (12, 3), (8, 3), (7, 7), (0, 7)), fill=bright)
                draw.polygon(((15, 6), (15, 15), (0, 15), (0, 12),
                              (9, 12), (9, 9), (13, 9), (13, 6)), fill=body)
            if name in ("gold", "leather"):
                draw.line((2, 6, 9, 6), body if variant != 1 else dark)
                draw.line((8, 10, 13, 10), dark if variant != 2 else body)
            cell = row * 3 + variant
            image.paste(tile, (cell % 8 * 16, cell // 8 * 16))
    return image


def uv(material, face):
    family = tuple(PALETTES).index(material)
    variant = {"north": 1, "south": 0, "east": 1, "west": 0, "up": 2, "down": 1}[face]
    cell = family * 3 + variant
    x, y = (cell % 8) * 2, (cell // 8) * 2
    return [x + 0.125, y + 0.125, x + 1.875, y + 1.875]


def faces(material):
    return {face: {"uv": uv(material, face), "texture": "#t"} for face in FACES}


def box(model, start, end, material, rotation=None):
    element = {"from": list(start), "to": list(end), "faces": faces(material)}
    if rotation is not None:
        element["rotation"] = deepcopy(rotation)
    model["elements"].append(element)


def add_parts(model, parts, rotation):
    for start, end, material in parts:
        box(model, start, end, material, rotation)


def hardpoint(model, x, y, width, material, rotation, depth):
    radius = width / 2
    lo_x, hi_x = round(x - radius, 3), round(x + radius, 3)
    lo_y, hi_y = round(y - radius, 3), round(y + radius, 3)
    box(model, (lo_x, lo_y, round(8 - depth, 3)), (hi_x, hi_y, round(8 - depth + .25, 3)), material, rotation)
    box(model, (lo_x, lo_y, round(8 + depth - .25, 3)), (hi_x, hi_y, round(8 + depth, 3)), material, rotation)


def aurora_sword(model, rotation):
    parts = [
        ((6.63, 5.85, 7.36), (9.37, 10.9, 8.64), "indigo"),
        ((6.98, 10.9, 7.43), (9.02, 13.9, 8.57), "ice"),
        ((7.41, 13.9, 7.56), (8.59, 15.95, 8.44), "edge"),
        ((7.74, 6.65, 7.28), (8.26, 11.6, 7.48), "aqua"),
        ((7.74, 6.65, 8.52), (8.26, 11.6, 8.72), "aqua"),
        ((4.1, 4.55, 7.14), (6.4, 5.54, 8.86), "metal"),
        ((9.6, 4.55, 7.14), (11.9, 5.54, 8.86), "metal"),
        ((6.85, -.08, 7.06), (9.15, .55, 8.94), "gold"),
    ]
    for y in (1.05, 2.18, 3.31):
        parts.append(((7.1, y, 7.1), (8.9, y + .24, 8.9), "leather"))
    add_parts(model, parts, rotation)
    for y in (7.2, 8.4, 9.6, 10.8, 12):
        hardpoint(model, 8, y, .36, "aqua", rotation, .69 if y < 10.9 else .62)
    hardpoint(model, 8, 5.2, .88, "aqua", rotation, 1.57)


def aurora_axe(model, rotation):
    add_parts(model, [
        ((1.2, 9.6, 7.37), (5.0, 14.95, 8.63), "ice"),
        ((.61, 10.25, 7.47), (1.18, 14.75, 8.53), "edge"),
        ((2.1, 14.8, 7.38), (4.38, 15.38, 8.62), "edge"),
        ((5.1, 10.5, 7.34), (6.7, 14.6, 8.66), "indigo"),
        ((7.0, 9.15, 7.0), (9.0, 10.3, 9.0), "metal"),
        ((7.12, -1.35, 7.12), (8.88, 4.95, 8.88), "leather"),
    ], rotation)
    for x, y, size, depth in ((3.3, 12.35, .72, .76), (4.62, 12.35, .43, .76),
                              (6.1, 12.35, .5, .76), (8, 12.35, .95, 1.36)):
        hardpoint(model, x, y, size, "gold", rotation, depth)


def aurora_pickaxe(model, rotation):
    add_parts(model, [
        ((1.35, 11.55, 7.38), (3.4, 13.5, 8.62), "ice"),
        ((12.6, 11.55, 7.38), (14.65, 13.5, 8.62), "ice"),
        ((.28, 10.25, 7.46), (1.78, 12.25, 8.54), "edge"),
        ((14.22, 10.25, 7.46), (15.72, 12.25, 8.54), "edge"),
        ((3.5, 13.05, 7.18), (6.7, 14.04, 8.82), "metal"),
        ((9.3, 13.05, 7.18), (12.5, 14.04, 8.82), "metal"),
        ((7.04, 7.5, 7.04), (8.96, 7.98, 8.96), "gold"),
        ((7.06, 3.28, 7.06), (8.94, 3.79, 8.94), "metal"),
    ], rotation)
    for x in (4.1, 5.65, 10.35, 11.9):
        hardpoint(model, x, 13.55, .4, "aqua", rotation, .88)
    hardpoint(model, 8, 13.5, .72, "edge", rotation, 1.68)


def aurora_staff(model, rotation):
    add_parts(model, [
        ((7.24, -10.0, 7.24), (8.76, -6.0, 8.76), "leather"),
        ((7.18, -5.0, 7.18), (8.82, -1.0, 8.82), "leather"),
        ((7.17, 7.8, 7.17), (8.83, 8.65, 8.83), "metal"),
        ((6.1, 9.37, 6.1), (9.9, 9.82, 9.9), "gold"),
        ((6.4, 11.4, 6.4), (9.6, 13.75, 9.6), "aqua"),
        ((6.79, 13.75, 6.79), (9.21, 14.32, 9.21), "edge"),
    ], rotation)
    for start, end in (
        ((5.95, 11.3, 7.43), (6.44, 13.5, 8.57)),
        ((9.56, 11.3, 7.43), (10.05, 13.5, 8.57)),
        ((7.43, 11.3, 5.95), (8.57, 13.5, 6.44)),
        ((7.43, 11.3, 9.56), (8.57, 13.5, 10.05)),
    ):
        box(model, start, end, "metal", rotation)


def aurora_crown(model, rotation):
    for y, material in ((15.65, "metal"), (17.05, "edge")):
        box(model, (2.43, y, 2.36), (13.57, y + .28, 2.65), material)
        box(model, (2.43, y, 13.35), (13.57, y + .28, 13.64), material)
        box(model, (2.36, y, 3.5), (2.65, y + .28, 12.5), material)
        box(model, (13.35, y, 3.5), (13.64, y + .28, 12.5), material)
    add_parts(model, [
        ((7.53, 17.76, 2.09), (8.47, 21.76, 2.62), "indigo"),
        ((7.76, 20.25, 2.03), (8.24, 21.56, 2.35), "aqua"),
        ((7.53, 17.76, 13.38), (8.47, 21.76, 13.91), "indigo"),
        ((7.76, 20.25, 13.65), (8.24, 21.56, 13.97), "violet"),
    ], rotation)


def aurora_sphere(model, rotation):
    for start, end in (
        ((5.0, 5.35, 4.02), (11.0, 6.02, 4.38)),
        ((5.0, 5.35, 11.62), (11.0, 6.02, 11.98)),
        ((6.6, 10.55, 4.05), (9.4, 11.08, 4.48)),
        ((6.6, 10.55, 11.52), (9.4, 11.08, 11.95)),
    ):
        box(model, start, end, "gold")
    add_parts(model, [
        ((6.6, 6.5, 3.98), (9.4, 9.5, 4.42), "indigo"),
        ((6.95, 7.04, 3.77), (9.05, 8.96, 4.20), "aqua"),
        ((6.6, 6.5, 11.58), (9.4, 9.5, 12.02), "indigo"),
        ((6.95, 7.04, 11.8), (9.05, 8.96, 12.23), "violet"),
    ], rotation)


DETAILS = {
    "sword": aurora_sword, "axe": aurora_axe, "pickaxe": aurora_pickaxe,
    "staff": aurora_staff, "crown": aurora_crown, "sphere": aurora_sphere,
}


def rebuild(name, source):
    original = json.loads(source.read(f"{MODEL}/{name}.json"))
    original_texture = "stormwinter:item/season/aurora_orb" if name == "sphere" else "stormwinter:item/season/atlas"
    assert original["textures"]["t"] == original_texture
    model = deepcopy(original)
    model["textures"]["t"] = ATLAS_NAME
    for index, part in enumerate(model["elements"]):
        coords = part["faces"]["north"]["uv"]
        if name == "sphere":
            material = ("violet" if index % 2 == 0 else "ice") if index < 5 else (
                "gold" if index < 9 else "metal" if index < 13 else "aqua")
        else:
            material = LOOKUP[(int(coords[0]) // 2, int(coords[1]) // 2)]
        part["faces"] = faces(material)
    if name == "staff":
        model["elements"] = model["elements"][:16]
    DETAILS[name](model, original["elements"][0].get("rotation"))
    assert model["display"] == original["display"]
    for part in model["elements"]:
        assert all(-16 <= start < end <= 32 for start, end in zip(part["from"], part["to"]))
    (ROOT / MODEL / f"{name}.json").write_text(json.dumps(model, indent=1) + "\n", encoding="utf-8", newline="\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original_pack", type=Path)
    args = parser.parse_args()
    build_atlas().save(ROOT / TEXTURE / "aurora_facets.png", optimize=True)
    with zipfile.ZipFile(args.original_pack) as source:
        for name in ITEMS:
            rebuild(name, source)


if __name__ == "__main__":
    main()
