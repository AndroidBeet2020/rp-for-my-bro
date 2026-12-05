#!/usr/bin/env python3
"""Build the 26.2 crown-shop models and optional BMenu inventory patch."""

import argparse
from collections import defaultdict
from dataclasses import dataclass
import json
from pathlib import Path
import re
import zipfile
from zlib import crc32

from PIL import Image, ImageDraw

import crown_geometry as shape


ROOT = Path(__file__).resolve().parents[1]
OVERLAY = "stormrise_crown_26_2"
ROOT_TEXTURE = "stormrise:item/crown/materials"
FIRST_ID = 22600
LAST_ID = 22799
FACES = ("north", "south", "east", "west", "up", "down")
SHOP_FILES = (
    "armor", "arrows", "balls", "bubenchik", "consumables", "furnace", "instruments",
    "mystics", "potions", "premium_kits", "shars", "storm_items", "traps", "weapons", "winter",
)

# Shadow, body, light and highlight. Motifs are reserved for larger front faces.
MATERIALS = {
    "purple": ("#443259", "#7752A1", "#A878C8", "#D7A7DD"),
    "light_purple": ("#625184", "#A67BC2", "#CFA1DC", "#F2CDE1"),
    "pearl": ("#647992", "#9EBDC6", "#D3E5D6", "#FFF0CB"),
    "aqua": ("#29626D", "#3B9C9C", "#76CABC", "#B6E9CE"),
    "green": ("#2C5D56", "#3B9470", "#6BB981", "#B0DF9D"),
    "gold": ("#744548", "#BA7540", "#EFB153", "#FFE397"),
    "steel": ("#37354F", "#5A617B", "#8F9DAF", "#D7D6CB"),
    "dark": ("#282941", "#41445D", "#697381", "#9DABB1"),
    "wood": ("#50354A", "#865145", "#B67B55", "#E4B77C"),
    "red": ("#602B4B", "#A34256", "#DB7168", "#FFA383"),
    "blue": ("#323963", "#475EA0", "#7396C6", "#B4D3D7"),
    "ice": ("#395E82", "#639ABE", "#9DD5E5", "#DEEFE0"),
    "amber": ("#765245", "#B3803D", "#DBBC53", "#F0D998"),
}
EFFECT_COLORS = ("red", "steel", "purple", "green", "gold", "aqua")
RELIC_COLORS = ("aqua", "blue", "purple", "gold", "ice", "red")
TOOL_COLORS = {"axe": "gold", "hoe": "purple", "rod": "aqua"}


@dataclass(frozen=True)
class Product:
    key: str
    material: str
    name: str
    command: str
    number: int

    @property
    def item_id(self):
        return "stormrise:crown/" + self.key


def load_catalog(menu):
    source = (menu / "_shared/items/shop.yml").read_text(encoding="utf-8")
    anchors = dict(re.findall(r"^  ([\w-]+): &[\w-]+\n((?:    [^\n]+\n)+)", source, re.M))
    screen_paths = [f"shop/{name}" for name in (*SHOP_FILES, "premium_kits_razor")]
    screen_paths += ["enchants/main", "enchants/tools", "enchants/armor", "enchants/weapon"]
    screens = {name: (menu / f"{name}.yml").read_text(encoding="utf-8") for name in screen_paths}
    seen = {key for text in screens.values() for key in re.findall(r"^    <<: \*([\w-]+)", text, re.M)}
    products = {}
    for key in sorted(seen):
        block = anchors.get(key, "")
        command = re.search(r"^      GIVE: '([^']+)'$", block, re.M)
        if not command or "UNIT: 'крон'" not in block or re.match(r"(?:minecraft:)?give\b", command[1]):
            continue
        assert not re.search(r"^    model_data:", block, re.M), key
        material = re.search(r"^    material: (.+)$", block, re.M)[1].strip("'\"")
        if material.startswith("basehead-"):
            material = "player_head"
        name = re.search(r"^    name: ['\"](.*?)['\"]$", block, re.M)[1]
        name = re.sub(r"&#\w{6}|&[0-9a-fk-or]", "", name, flags=re.I)
        name = re.sub(r"^\[[^]]+\]\s*|^✦\s*", "", name)
        products[key] = Product(key.removeprefix("shop-"), material, name, command[1], FIRST_ID + len(products))
    razor = {
        1: "armor-sword", 2: "armor-bow", 9: "armor-chestplate", 10: "armor-leggings",
        11: "armor-boots", 12: "armor-helmet", 15: "storm_items-hurricane_feather",
        16: "storm_items-storm_shard",
    }
    for slot, to in razor.items():
        products[f"shop-premium_kits_razor-item-{slot}"] = products[f"shop-{to}"]
    next_id = FIRST_ID + len({p.key for p in products.values()})
    for slot, slug, name, material in (
        (13, "freeze_charge", "Снежок заморозки", "snowball"),
        (14, "snow_trap", "Снежная ловушка", "snow_block"),
        (17, "razor_talisman", "Шар Крушителя", "player_head"),
    ):
        products[f"shop-premium_kits_razor-item-{slot}"] = Product(
            "kit_preview-" + slug, material, name, "", next_id)
        next_id += 1
    enchants = (menu / "_shared/items/enchants.yml").read_text(encoding="utf-8")
    shared_enchants = dict(re.findall(r"^  ([\w-]+): &[\w-]+\n((?:    [^\n]+\n)+)", enchants, re.M))
    books = {}
    for anchor in sorted(seen.intersection(shared_enchants)):
        block = shared_enchants[anchor]
        command = re.search(r"^      - player: 'stormenchantbuy (\w+)'$", block, re.M)
        if command is None or command[1].startswith("vanilla_"):
            continue
        spell = command[1]
        if spell not in books:
            name = re.search(r"^    name: ['\"](.*?)['\"]$", block, re.M)[1]
            name = re.sub(r"&#\w{6}|&[0-9a-fk-or]", "", name, flags=re.I)
            books[spell] = Product("enchant-" + spell, "enchanted_book", name,
                                   "stormenchantbuy " + spell, next_id)
            next_id += 1
        products[anchor] = books[spell]
    if not products or next_id > LAST_ID:
        raise ValueError("Unexpected crown-shop catalog size")
    return products, screens


def material_atlas():
    atlas = Image.new("RGB", (128, 128), "#282941")
    for i, (name, (dark, body, light, highlight)) in enumerate(MATERIALS.items()):
        for side in range(4):
            tile = Image.new("RGB", (16, 16), (body, dark, light, body)[side])
            draw = ImageDraw.Draw(tile)
            if side == 0:
                draw.polygon(((0, 0), (15, 0), (15, 2), (10, 2), (10, 5),
                              (6, 5), (6, 9), (0, 9)), fill=light)
                draw.line((2, 1, 5, 1), highlight)
                draw.polygon(((15, 10), (15, 15), (3, 15), (3, 13), (11, 13), (11, 10)), fill=dark)
            elif side == 1:
                draw.polygon(((0, 0), (15, 0), (15, 2), (10, 2), (10, 5),
                              (6, 5), (6, 8), (0, 8)), fill=body)
            elif side == 2:
                draw.polygon(((0, 0), (13, 0), (13, 2), (9, 2), (9, 5), (0, 5)), fill=highlight)
                draw.line((2, 13, 15, 13), body)
            else:
                draw.line((0, 1, 15, 1), light, width=2)
                draw.line((0, 14, 15, 14), dark, width=2)
                draw.polygon(((8, 4), (11, 7), (8, 10), (5, 7)), fill=dark)
                draw.polygon(((8, 5), (10, 7), (8, 9), (6, 7)), fill=highlight)
            cell = i * 4 + side
            atlas.paste(tile, (cell % 8 * 16, cell // 8 * 16))
    return atlas


def uv(material, face, broad, emblem):
    orientation = {"north": 1, "south": 0, "east": 1, "west": 0, "up": 2, "down": 1}[face]
    cell = tuple(MATERIALS).index(material) * 4 + (3 if emblem and face == "south" else orientation)
    x, y = cell % 8 * 2, cell // 8 * 2
    if broad:
        return [x + .125, y + .125, x + 1.875, y + 1.875]
    return [x + .125, y + .5, x + .5, y + .75]


def dimensions(start, end, side):
    x, y, z = (b - a for a, b in zip(start, end))
    if side in ("north", "south"):
        return x, y
    if side in ("east", "west"):
        return z, y
    return x, z


def model(pieces, angle, accents):
    elements = []
    for start, end, material in pieces:
        assert all(-16 <= a < b <= 32 for a, b in zip(start, end)), (start, end)
        part = {"from": list(start), "to": list(end), "faces": {}}
        if angle:
            part["rotation"] = {"axis": "z", "angle": angle, "origin": [8, 8, 8]}
        for side in FACES:
            width, height = dimensions(start, end, side)
            broad = min(width, height) >= 1.5
            emblem = (material in accents and min(width, height) >= 2.4
                      and .75 <= width / height <= 1.7)
            part["faces"][side] = {"uv": uv(material, side, broad, emblem), "texture": "#t"}
        elements.append(part)
    return {
        "credit": "StormRise",
        "textures": {"t": ROOT_TEXTURE, "particle": "minecraft:item/amethyst_shard"},
        "elements": elements,
        "display": {
            "gui": {"rotation": [15, 21, 0], "scale": [.94, .94, .94]},
            "ground": {"translation": [0, 2, 0], "scale": [.48, .48, .48]},
            "fixed": {"rotation": [0, 180, 0], "scale": [.9, .9, .9]},
            "firstperson_righthand": {"rotation": [0, -70, 18], "translation": [0.8, 2.3, .7],
                                      "scale": [.63, .63, .63]},
            "firstperson_lefthand": {"rotation": [0, 70, -18], "translation": [0.8, 2.3, .7],
                                     "scale": [.63, .63, .63]},
            "thirdperson_righthand": {"rotation": [0, -55, 10], "translation": [0, 2.5, 0],
                                      "scale": [.69, .69, .69]},
            "thirdperson_lefthand": {"rotation": [0, 55, -10], "translation": [0, 2.5, 0],
                                     "scale": [.69, .69, .69]},
        },
    }


def describe(product):
    key, material = product.key, product.material
    kind = material.removeprefix("netherite_")
    if key.startswith("enchants-") or key.startswith("enchant-"):
        spell = key.split("-", 1)[1]
        if spell in ("smelt", "berserk", "rage", "executioner", "reaper"):
            accent = "red"
        elif spell in ("logexpert", "logmagnet", "logvein", "lumberjack", "vein", "expert"):
            accent = "green"
        elif spell in ("icetrail", "draft", "sniper", "pierce"):
            accent = "ice"
        else:
            accent = ("purple", "aqua", "gold", "blue")[crc32(spell.encode()) % 4]
        pieces = shape.book(accent)
        mark = crc32(spell.encode()) // 4 % 4
        seal = (
            (5.43, 7.07, 6.46, 9.02), (5.92, 8.31, 7.4, 9.9),
            (5.43, 5.78, 7.9, 6.83), (6.28, 6.42, 7.48, 10.02),
        )[mark]
        x, y, X, Y = seal
        pieces.append(shape.box(x, y, 9.74, X, Y, 10.34, "pearl"))
        return pieces, 0, {accent}
    if key.startswith("kit_preview-"):
        if key.endswith("snow_trap"):
            return shape.trap("ice"), 0, {"ice"}
        if key.endswith("freeze_charge"):
            return shape.relic("mystic_legendary", "ice"), 0, {"ice"}
        return shape.talisman("red"), 0, {"red"}
    if key.startswith("storm_items-"):
        return {
            "storm_items-storm_shard": (shape.storm_shard(), -22.5, {"light_purple"}),
            "storm_items-hurricane_feather": (shape.hurricane_feather(), -45, set()),
            "storm_items-voronka": (shape.funnel(), 0, {"aqua"}),
        }[key]
    if key == "instruments-pickaxe":
        return shape.storm_pickaxe(), -45, {"green"}
    if key.startswith("arrows-"):
        match = re.search(r"arrow(\d+)\b", product.command)
        accent = EFFECT_COLORS[int(match[1]) - 1]
        return shape.arrow(accent), -45, set()
    if key.startswith("potions-"):
        accent = EFFECT_COLORS[int(key[-1])]
        return shape.bottle(accent), 0, {accent}
    if key.startswith("balls-") or key == "winter-polar_heart":
        index = int(key[-1]) - 1 if key[-1].isdigit() else 0
        accent = RELIC_COLORS[index] if key.startswith("balls-") else "ice"
        return shape.talisman(accent), 0, {accent}
    if key.startswith("furnace-"):
        if key.endswith("gardener"):
            return shape.talisman("green"), 0, {"green"}
        accent = EFFECT_COLORS[int(key[-1]) - 1]
        return shape.chest(accent, "steel", furnace=True), 0, {accent}
    if key.startswith("mystics-"):
        accent = {"common": "aqua", "rare": "purple", "legendary": "gold", "airdrop": "red"}[key.split("-")[1]]
        return shape.relic(key.replace("-", "_"), accent), 0, {accent}
    if key.startswith("traps-"):
        accent = "aqua" if key.endswith("livalka") else "purple"
        return shape.trap(accent), 0, {accent}
    if key.startswith("consumables-"):
        if kind == "elytra":
            return shape.wings("purple"), 0, {"purple"}
        accent = {"mending": "aqua", "prot": "blue", "sharp": "red"}[key.rsplit("_", 1)[1]]
        return shape.book(accent), 0, {accent}
    if key.startswith("premium_kits-"):
        return shape.chest("red", "dark"), 0, {"red"}
    if key.startswith("instruments-"):
        kind = "rod" if kind == "fishing_rod" else kind
        accent = TOOL_COLORS[kind]
        return shape.hand_tool(kind, accent, "steel"), -45, {accent}
    if key.startswith(("weapons-", "armor-", "winter-")):
        winter = key.startswith("winter-")
        base, accent = ("ice", "blue") if winter else ("dark", "red")
        if key.endswith("pickaxe_silk"):
            base, accent = "pearl", "aqua"
        if key.endswith("winter_sword"):
            base, accent = "blue", "ice"
        if kind in ("helmet", "leggings", "boots", "chestplate"):
            return shape.armor(kind, accent, base), 0, {accent}
        if kind == "player_head":
            variant = next(mode for mode in ("snowman", "sniper", "northern_crown") if mode in key)
            return shape.accessory(variant, "gold" if variant == "northern_crown" else "ice"), 0, {"ice"}
        if kind in ("bow", "crossbow"):
            return shape.bow(kind, accent, base), -22.5, {accent}
        if kind == "shield":
            return shape.shield(accent, base), 0, {accent}
        return shape.hand_tool(kind, accent, base), -45, {accent}
    raise ValueError(f"No model for {key}")


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def model_ref(product):
    return {"type": "minecraft:model", "model": "stormrise:item/crown/" + product.key}


def wrap_dispatch(original, products):
    original_model = original["model"]
    # The end of each integer range returns to the complete original resolver.
    # This preserves other CustomModelData values and vanilla predicates/tints.
    transitions = {}
    for product in sorted(products, key=lambda p: p.number):
        transitions[product.number] = model_ref(product)
        transitions[product.number + 1] = original_model
    updated = dict(original)
    updated["model"] = {
        "type": "minecraft:range_dispatch",
        "property": "minecraft:custom_model_data",
        "index": 0,
        "fallback": original_model,
        "entries": [{"threshold": value, "model": model} for value, model in sorted(transitions.items())],
    }
    return updated


def render_registry(products, out, baseline, vanilla):
    namespace = out / "assets/stormrise"
    textures = namespace / "textures/item/crown"
    textures.mkdir(parents=True, exist_ok=True)
    material_atlas().save(textures / "materials.png", optimize=True)
    grouped = defaultdict(list)
    unique = {product.key: product for product in products.values()}
    for product in unique.values():
        write_json(namespace / f"models/item/crown/{product.key}.json", model(*describe(product)))
        write_json(namespace / f"items/crown/{product.key}.json", {"model": model_ref(product)})
        grouped[product.material].append(product)
    prefix = f"{OVERLAY}/assets/minecraft/items"
    for material, variants in sorted(grouped.items()):
        path = f"assets/minecraft/items/{material}.json"
        existing = f"modelengine_26_2/{path}"
        if existing in baseline.namelist():
            prior = baseline.read(existing)
        elif path in baseline.namelist():
            prior = baseline.read(path)
        else:
            prior = vanilla.read(path)
        original = json.loads(prior)
        assert not any(FIRST_ID <= value <= LAST_ID
                       for value in extract_thresholds(original["model"])), material
        write_json(out / prefix / f"{material}.json", wrap_dispatch(original, variants))
    metadata = json.loads(baseline.read("pack.mcmeta"))
    assert not any(entry["directory"] == OVERLAY for entry in metadata["overlays"]["entries"])
    metadata["overlays"]["entries"].append({
        "min_format": 88, "max_format": 88,
        "formats": {"min_inclusive": 88, "max_inclusive": 88}, "directory": OVERLAY,
    })
    write_json(out / "pack.mcmeta", metadata)


def extract_thresholds(node):
    if not isinstance(node, dict):
        return []
    own = []
    if node.get("property") == "minecraft:custom_model_data":
        own = [entry["threshold"] for entry in node.get("entries", []) if "threshold" in entry]
    for child in node.values():
        if isinstance(child, list):
            for entry in child:
                own.extend(extract_thresholds(entry))
        else:
            own.extend(extract_thresholds(child))
    return own


def patch_screen(text, products):
    def add_model(match):
        key = match["key"]
        return match[0] + (f"\n    model_data: {products[key].number}" if key in products else "")
    return re.sub(r"^    <<: \*(?P<key>[\w-]+)$", add_model, text, flags=re.M)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("menu", type=Path, help="directory containing shop/ and _shared/")
    parser.add_argument("baseline", type=Path, help="original StormRise resource pack ZIP")
    parser.add_argument("vanilla", type=Path, help="Minecraft 26.2 client JAR or vanilla item JSON zip")
    parser.add_argument("out", type=Path, help="pack source directory to update")
    parser.add_argument("deploy", type=Path, help="separate directory for BMenu and item bindings")
    args = parser.parse_args()
    products, screens = load_catalog(args.menu)
    with zipfile.ZipFile(args.baseline) as baseline, zipfile.ZipFile(args.vanilla) as vanilla:
        render_registry(products, args.out, baseline, vanilla)
    for name, old in screens.items():
        updated = patch_screen(old, products)
        assert re.sub(r"^    model_data: 22[67]\d\d\n", "", updated, flags=re.M) == old
        if old != updated:
            out = args.deploy / f"plugins/BMenu/menu/{name}.yml"
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(updated, encoding="utf-8", newline="\n")
    write_json(args.deploy / "item-bindings.json", [
        {"shop_anchor": key, "name": item.name, "material": item.material,
         "minecraft:item_model": item.item_id, "legacy_custom_model_data_26_2": item.number,
         "existing_grant_command": item.command}
        for key, item in products.items()
    ])
    count = len({item.key for item in products.values()})
    print(f"{count} item models; {len(set(item.material for item in products.values()))} material resolvers")


if __name__ == "__main__":
    main()
