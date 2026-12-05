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
SPHERE_TILES = {"north": 28, "south": 27, "east": 28, "west": 27, "up": 29, "down": 30}


def paint_sphere_atlas(image):
    for cell, dark, body, light, mint, bright in (
        (27, "#433A72", "#5E589F", "#776BBC", "#55C6BE", "#B6E9CE"),
        (28, "#34335E", "#48417D", "#5A508E", "#3B9A9F", "#7DD2BE"),
    ):
        tile = Image.new("RGB", (16, 16), body)
        draw = ImageDraw.Draw(tile)
        draw.polygon(((0, 0), (12, 0), (12, 3), (8, 3), (8, 5),
                      (5, 5), (5, 8), (0, 8)), fill=light)
        draw.polygon(((0, 9), (4, 9), (4, 10), (8, 10), (8, 9),
                      (11, 9), (11, 7), (14, 7), (14, 5), (15, 5),
                      (15, 9), (13, 9), (13, 11), (10, 11), (10, 12),
                      (5, 12), (5, 11), (0, 11)), fill=mint)
        draw.polygon(((0, 13), (7, 13), (7, 14), (11, 14), (11, 12),
                      (14, 12), (14, 10), (15, 10), (15, 15), (0, 15)), fill=dark)
        draw.polygon(((4, 4), (7, 4), (7, 5), (6, 5), (6, 6), (4, 6)), fill=bright)
        image.paste(tile, (cell % 8 * 16, cell // 8 * 16))
    top = Image.new("RGB", (16, 16), "#776BBC")
    draw = ImageDraw.Draw(top)
    draw.polygon(((0, 0), (12, 0), (12, 5), (10, 5), (10, 8),
                  (7, 8), (7, 10), (0, 10)), fill="#9584CB")
    draw.polygon(((5, 4), (9, 4), (9, 5), (8, 5), (8, 6), (5, 6)), fill="#C5B9E0")
    image.paste(top, (80, 48))
    image.paste("#433A72", (96, 48, 112, 64))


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
    paint_sphere_atlas(image)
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
    # Keep the guard and grip fixed while giving the upper blade a longer taper.
    for element in model["elements"]:
        for bound in ("from", "to"):
            y = element[bound][1]
            element[bound][1] = round(y + max(y - 6.25, 0) * .30, 4)
    model["display"]["gui"]["scale"] = [.90, .90, .90]
    model["display"]["gui"]["translation"] = [-.50, -.50, 0]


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
    model["elements"] = model["elements"][:6]
    add_parts(model, [
        ((7.24, -9.75, 7.24), (8.76, -5.55, 8.76), "leather"),
        ((7.18, -4.75, 7.18), (8.82, -.55, 8.82), "leather"),
        ((7.0, 7.65, 7.0), (9.0, 9.42, 9.0), "metal"),
        ((6.7, 8.9, 6.85), (9.3, 9.55, 9.15), "gold"),
        ((5.5, 9.55, 7.13), (10.5, 10.65, 8.87), "indigo"),
        ((6.15, 10.65, 7.35), (9.85, 11.15, 8.65), "metal"),
        ((4.85, 10.0, 7.2), (6.2, 11.85, 8.8), "ice"),
        ((9.8, 10.0, 7.2), (11.15, 11.85, 8.8), "ice"),
        ((4.22, 11.75, 7.22), (5.66, 14.75, 8.78), "ice"),
        ((10.34, 11.75, 7.22), (11.78, 14.75, 8.78), "ice"),
        ((4.32, 14.75, 7.35), (5.84, 16.25, 8.65), "edge"),
        ((10.16, 14.75, 7.35), (11.68, 16.25, 8.65), "edge"),
        ((5.02, 16.25, 7.5), (6.17, 17.45, 8.5), "edge"),
        ((9.83, 16.25, 7.5), (10.98, 17.45, 8.5), "edge"),
        ((4.64, 12.35, 7.02), (5.2, 14.48, 7.28), "violet"),
        ((10.8, 12.35, 8.72), (11.36, 14.48, 8.98), "violet"),
    ], rotation)
    add_parts(model, [
        ((7.7, 11.95, 7.6), (8.3, 12.62, 8.4), "violet"),
        ((7.28, 12.62, 7.2), (8.72, 13.27, 8.8), "ice"),
        ((6.92, 13.27, 7.02), (9.08, 14.72, 8.98), "aqua"),
        ((7.27, 14.72, 7.25), (8.73, 15.58, 8.75), "ice"),
        ((7.71, 15.58, 7.56), (8.29, 16.25, 8.44), "edge"),
        ((7.5, 13.33, 8.98), (8.32, 14.72, 9.14), "ice"),
    ], rotation)
    model["display"]["gui"]["scale"] = [.64, .64, .64]
    model["display"]["gui"]["translation"] = [2.01, 2.01, 0]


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


def orb_slice(y0, y1, z0, z1, radius):
    x0, x1 = 8 - radius, 8 + radius
    # Project each tile across a whole side so the pattern follows the shape.
    # The geometry stays inside each tile's outer pixels to avoid adjacent tiles.
    side_uvs = {
        "north": (16 - x1, 16 - y1, 16 - x0, 16 - y0),
        "south": (x0, 16 - y1, x1, 16 - y0),
        "east": (z1, 16 - y1, z0, 16 - y0),
        "west": (16 - z0, 16 - y1, 16 - z1, 16 - y0),
        "up": (x0, z0, x1, z1),
        "down": (x0, 16 - z1, x1, 16 - z0),
    }
    orb_faces = {}
    for face, (u0, v0, u1, v1) in side_uvs.items():
        cell = SPHERE_TILES[face]
        u, v = cell % 8 * 2, cell // 8 * 2
        orb_faces[face] = {"uv": [u + u0 / 8, v + v0 / 8, u + u1 / 8, v + v1 / 8], "texture": "#t"}
    return {"from": [x0, y0, z0], "to": [x1, y1, z1], "faces": orb_faces}


def aurora_sphere(model, _rotation):
    # Each horizontal tier is one stepped octagon. Strips touch edge to edge.
    cap = ((5.5, 10.5, 2.5),)
    shoulder = ((4, 5, 2.5), (5, 11, 4), (11, 12, 2.5))
    middle = ((3, 4, 3), (4, 5.25, 4), (5.25, 10.75, 5), (10.75, 12, 4), (12, 13, 3))
    equator = ((2.5, 4, 3), (4, 5.25, 4.5), (5.25, 10.75, 5.5), (10.75, 12, 4.5), (12, 13.5, 3))
    model["elements"] = [
        orb_slice(y0, y1, z0, z1, radius)
        for y0, y1, strips in (
            (2.5, 3.65, cap), (3.65, 4.85, shoulder), (4.85, 6.25, middle),
            (6.25, 9.75, equator), (9.75, 11.15, middle),
            (11.15, 12.35, shoulder), (12.35, 13.5, cap),
        )
        for z0, z1, radius in strips
    ]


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
    DETAILS[name](model, original["elements"][0].get("rotation"))
    assert {key: value for key, value in model["display"].items() if key != "gui"} == {
        key: value for key, value in original["display"].items() if key != "gui"
    }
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
