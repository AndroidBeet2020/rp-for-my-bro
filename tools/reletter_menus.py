#!/usr/bin/env python3
"""Apply the shared StormRise typeface to the menu bitmaps."""

import argparse
from functools import partial
from pathlib import Path
import re
import sys

from PIL import Image, ImageDraw

import redraw_stormrise_menus as art


HEADERS = {
    "crafts": {
        "elytra": "Элитры", "frostball": "Снежок", "hurricane_feather": "Перо урагана",
        "ice_mirror": "Ледяное зеркало", "main": "Крафты", "snow_anchor": "Снежный якорь",
        "snow_grenade": "Снежная граната", "snow_trap": "Снежная ловушка",
        "storm_shard": "Осколок грозы", "winter_trap": "Зимняя трапка",
    },
    "donate": {"groups": "Привилегии", "main": "Донат"},
    "else": {"confirm": "Подтверждение"},
    "enchants": {
        "armor": "Чары брони", "main": "Зачарования", "tools": "Чары инструментов",
        "weapon": "Чары оружия",
    },
    "free": {"main": "Бесплатный донат", "second": "Бесплатный донат"},
    "kits": {
        "arhont": "Набор Архонт", "astral": "Набор Астрал", "diablo": "Набор Диабло",
        "gertsog": "Набор Герцог", "hranitel": "Набор Хранитель", "imperator": "Набор Император",
        "iskatel": "Набор Искатель", "knyaz": "Набор Князь", "main": "Наборы",
        "plus": "Набор Плюс", "pluspro": "Набор Плюс про", "providets": "Набор Провидец",
        "pvp": "Набор PvP", "rabbit": "Набор Rabbit", "sponsor": "Набор Спонсор",
        "start": "Стартовый набор", "strannik": "Набор Странник", "titan": "Набор Титан",
        "winter": "Набор Винтер",
    },
    "main": {
        "all_sections": "Ещё разделы", "front": "Главное меню", "help": "Помощь",
        "menu": "Главное меню", "salary": "Зарплата", "sections": "Ещё разделы",
        "titles": "Титулы", "titles2": "Титулы", "warps": "Варпы",
    },
    "shop": {
        "armor": "Броня", "arrows": "Стрелы", "balls": "Шары", "bubenchik": "Шары",
        "consumables": "Расходники", "crown": "Донат-магазин", "exchange": "Обмен на кроны",
        "furnace": "Печки", "instruments": "Инструменты", "mystics": "Мистики",
        "potions": "Зелья", "premium_kits": "Премиум-наборы",
        "premium_kits_razor": "Набор Разорителя", "season": "Северное сияние",
        "server": "За монеты", "shars": "Шары", "spawners": "Спавнеры",
        "storm_items": "Предметы", "traps": "Ловушки", "weapons": "Оружие",
        "winter": "Зимние предметы",
    },
}

EXTRA = {
    "Э": "0:###.|...#|...#|.###|...#|...#|###.",
    "D": "0:###.|#..#|#..#|#..#|#..#|#..#|###.",
    "S": "0:.###|#...|#...|.##.|...#|...#|###.",
    "V": "0:#...#|#...#|#...#|#...#|.#.#.|.#.#.|..#..",
    "W": "0:#...#|#...#|#...#|#.#.#|#.#.#|##.##|#...#",
    "e": art.TYPE["е"], "h": "0:#..|#..|##.|#.#|#.#|#.#|#.#",
    "l": "0:#|#|#|#|#|#|#", "o": art.TYPE["о"],
    "n": art.TYPE["п"], "p": art.TYPE["р"], "r": "2:#.#|##.|#..|#..|#..",
    "s": "2:.##|#..|.#.|..#|##.", "u": "2:#.#|#.#|#.#|#.#|.##",
}
REGULAR = {**art.TYPE, **EXTRA}
NARROW = {**art.NARROW_TYPE, **EXTRA, "к": "2:#.#|#.#|##.|#.#|#.#"}


def load(path):
    with Image.open(path) as source:
        return source.convert("RGBA")


def save(image, path):
    image.save(path, optimize=True)


def draw_titles(gui):
    paths = {f"{group}/{name}.png" for group, titles in HEADERS.items() for name in titles}
    assert paths == {p.relative_to(gui / "menu_header").as_posix()
                     for p in (gui / "menu_header").glob("*/*.png")}
    for group, entries in HEADERS.items():
        for name, label in entries.items():
            path = gui / "menu_header" / group / f"{name}.png"
            original = load(path)
            art.heading(original, label, REGULAR)
            save(original, path)
    path = gui / "shop/main/header.png"
    original = load(path)
    art.heading(original, "Магазин", REGULAR)
    save(original, path)


def old_main_layout(bmenu):
    text = (bmenu / "menu/main/menu.yml").read_text(encoding="utf-8")
    slots = dict(re.findall(r"^  ([\w-]+):\n(?:    [^\n]*\n)*?    slot: '([\d,]+)'$", text, re.M))
    return list(slots)


def paint_layout(gui, name, placements, cards, draw_card):
    path = gui / f"slots/main/{name}.png"
    image = load(path)
    draw = ImageDraw.Draw(image)
    for key, col, row, cols, rows in placements:
        draw_card(draw, 8 + col * 18, 18 + row * 18, cols * 18 - 2, rows * 18 - 2, *cards[key])
    save(image, path)


def legacy_home_card(draw, x, y, width, height, label, icon, board):
    art.display_face(draw, x, y, width, height, board)
    shadow = art.BOARDS[board][0]
    center = x + width // 2
    if height == 52:
        if icon == "emerald":
            art.storefront(draw, center - 20, y + 5)
        else:
            art.kit_chest(draw, center - 21, y + 6)
        art.caption(draw, x + 7, y + 39, width - 14, label, center=True, shadow=shadow)
    elif height == 34:
        floor = y + 17
        draw.line((center - 8, floor, center + 8, floor), art.COUNTER[2])
        draw.line((center - 6, floor + 1, center + 6, floor + 1), art.COUNTER[1])
        art.put_sprite(draw, icon, center, floor, art.COUNTER[0])
        art.caption(draw, x + 3, y + 22, width - 6, label, center=True, shadow=shadow)
    else:
        art.home_card(draw, x, y, width, height, label, icon, board)


def draw_old_layouts(gui, bmenu):
    keys = ("shop_tile", "kits_tile", "ah", "warps_tile", "free")
    cards = {key: art.MAIN[key] for key in keys}
    cards["warps_tile"] = ("Варпы", "compass", "teal")
    cards["more"] = art.HOME["more"]
    home = (("shop_tile", 0, 0, 5, 3), ("kits_tile", 5, 0, 4, 3), ("ah", 0, 3, 3, 2),
            ("warps_tile", 3, 3, 3, 2), ("free", 6, 3, 3, 2), ("more", 0, 5, 9, 1))
    paint_layout(gui, "home", home, cards, legacy_home_card)
    remaining = [key for key in old_main_layout(bmenu) if key not in keys]
    secondary = [(key, index % 3 * 3, index // 3, 3, 1) for index, key in enumerate(remaining[:-1])]
    secondary.append((remaining[-1], 3, 4, 3, 1))
    paint_layout(gui, "sections", secondary, art.MAIN,
                 lambda d, x, y, w, h, *info: art.card(d, x, y, w, *info))


def compact_points(label, max_width):
    width, pts = art.letters(label, NARROW)
    if width > max_width:
        width, pts = art.letters(label, NARROW, tracking=0)
    assert width <= max_width, (label, width, max_width)
    # Reduced-height setting for the two-line labels and reward numbers.
    rows = (0, 1, 1, 2, 3, 3, 4, 5, 5)
    return width, {(x, rows[y]) for x, y in pts}


def friendly(text):
    if text in ("VISUALS", "SPONSOR", "WINTER", "D.HELPER"):
        return text.capitalize()
    return text.capitalize() if text.isupper() else text


def draw_legacy_caption(image, text, x, y, color=art.CREAM, shadow=None, max_width=33, compact=True):
    label = friendly(text)
    if compact:
        _, pts = compact_points(label, max_width)
    else:
        _, pts = art.letters(label, REGULAR)
    draw = ImageDraw.Draw(image)
    ink = {(x + a, y + b) for a, b in pts}
    if not compact:
        draw.point(list({(a, b + 1) for a, b in ink} - ink), "#57392F")
    draw.point(list(ink), color)


def draw_legacy_cards(gui, bmenu):
    args = sys.argv
    sys.argv = ["redesign_tiles.py", str(bmenu), str(art.ROOT)]
    try:
        import redesign_tiles as legacy
    finally:
        sys.argv = args
    legacy.save_menu = lambda *a, **k: None
    legacy.draw_tiny = draw_legacy_caption
    legacy.draw_text7 = partial(draw_legacy_caption, compact=False)
    for names, generator in (
        (("free/main",), partial(legacy.do_free, "free/main")),
        (("free/second",), partial(legacy.do_free, "free/second")),
        (("donate/main",), legacy.do_donate_main),
        (("donate/groups",), legacy.do_donate_groups),
    ):
        for name in names:
            image, _ = generator()
            save(image, gui / f"slots/{name}.png")


def back_location(text):
    hit = re.search(r"^  back:\n    <<: \*back-plate\n    slot: '([\d,]+)'", text, re.M)
    if not hit:
        return None
    slots = [int(slot) for slot in hit[1].split(",")]
    row, col = divmod(slots[0], 9)
    return 7 + col * 18, 17 + row * 18, len(slots) * 18


def draw_back(gui, legacy, nav):
    for path in (gui / "slots").glob("*/*.png"):
        rel = path.relative_to(gui / "slots").with_suffix("").as_posix()
        if rel in ("main/sections", "main/all_sections"):
            config = nav / "menu/main/sections.yml"
        else:
            config = legacy / "menu" / f"{rel}.yml"
        if not config.exists():
            continue
        location = back_location(config.read_text(encoding="utf-8"))
        if not location:
            continue
        x, y, width = location
        image = load(path)
        plate = Image.new("RGBA", (width, 18), "#2D2634")
        draw = ImageDraw.Draw(plate)
        draw.rectangle((1, 1, width - 2, 16), fill="#695361")
        draw.rectangle((2, 3, width - 3, 15), fill="#473C4C")
        draw.rectangle((3, 4, width - 4, 13), fill="#524454")
        draw.line((2, 2, width - 3, 2), "#9A765A")
        draw.line((2, 2, 9, 2), "#C49A6B")
        draw.line((2, 3, 2, 12), "#795F69")
        draw.line((2, 15, width - 3, 15), "#352A3A")
        alphabet = NARROW if width == 36 else REGULAR
        tw, _ = art.letters("Назад", alphabet)
        left = (width - tw - 8) // 2
        arrow = ((left, 9), (left + 3, 6), (left + 3, 8), (left + 5, 8),
                 (left + 5, 10), (left + 3, 10), (left + 3, 12))
        draw.polygon([(ax, ay + 1) for ax, ay in arrow], "#352A3A")
        draw.polygon(arrow, "#FFD500")
        draw.point((left + 2, 7), "#FFF3DC")
        art.caption(draw, left + 8, 5, tw, "Назад", alphabet=alphabet, shadow="#352A3A")
        # Keep the existing overlay's silhouette so its glyph advance stays identical.
        plate.putalpha(image.crop((x, y, x + width, y + 18)).getchannel("A"))
        image.paste(plate, (x, y))
        save(image, path)


def remove_ink(image, bounds, solid_shadow=None):
    x0, y0, x1, y1 = bounds
    source = image.copy()
    mask = {(x, y) for y in range(y0, y1) for x in range(x0, x1)
            if (lambda c: c[0] > 230 and c[1] > 208 and c[2] > 165)(source.getpixel((x, y)))}
    shadow = {(a + dx, b + 1) for a, b in mask for dx in (0, 1)
              if a + dx < x1 and b + 1 < y1 and max(source.getpixel((a + dx, b + 1))[:3]) < 88}
    if solid_shadow is not None:
        shadow = {(x, y) for y in range(y0, y1) for x in range(x0, x1)
                  if source.getpixel((x, y))[:3] == solid_shadow}
    mask |= shadow
    for x, y in mask:
        neighbors = ((x + dx, y + dy) for r in range(1, 6)
                     for dx, dy in ((0, -r), (0, r), (-r, 0), (r, 0)))
        for a, b in neighbors:
            if 0 < a < image.width - 1 and 0 < b < image.height - 1 and (a, b) not in mask:
                image.putpixel((x, y), source.getpixel((a, b)))
                break


def draw_illustrated_plates(gui):
    plates = (
        ("shop/main/plate_auction.png", (18, 3, 63, 13), ("Аукцион",), 5),
        ("shop/main/plate_buyer.png", (23, 3, 68, 19), ("Скупка", "ресурсов"), 3),
        ("shop/main/plate_crown.png", (7, 3, 60, 18), ("Кроновый", "магазин"), 2),
        ("shop/main/plate_server.png", (23, 3, 66, 19), ("Магазин", "сервера"), 3),
        ("else/confirm/plate_yes.png", (10, 17, 63, 37), ("Да",), 20),
        ("else/confirm/plate_no.png", (10, 17, 63, 37), ("Нет",), 20),
    )
    for name, bounds, lines, top in plates:
        path = gui / name
        image = load(path)
        shadow = {
            "else/confirm/plate_yes.png": (22, 70, 40),
            "else/confirm/plate_no.png": (90, 20, 40),
        }.get(name)
        remove_ink(image, bounds, shadow)
        draw = ImageDraw.Draw(image)
        x0, _, x1, _ = bounds
        if name.startswith("else/"):
            width, points = art.letters(lines[0], REGULAR, tracking=2)
            center = (image.width - width * 2) // 2
            for dx, dy in points:
                x, y = center + dx * 2, top + dy * 2
                draw.rectangle((x, y, x + 1, y + 1), fill=art.CREAM)
        else:
            for index, label in enumerate(lines):
                art.caption(draw, x0, top + index * 8, x1 - x0, label, center=True, alphabet=REGULAR)
        save(image, path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bmenu", type=Path)
    parser.add_argument("navigation_bmenu", type=Path)
    parser.add_argument("--plates-only", action="store_true", help="refresh card and back plate geometry")
    opts = parser.parse_args()
    gui = art.GUI
    art.draw_menu(opts.bmenu, "kits/main", art.KITS)
    original_main = {**art.MAIN, "warps_tile": ("Варпы", "orb", "teal")}
    art.draw_menu(opts.bmenu, "main/menu", original_main)
    art.draw_menu(opts.bmenu, "shop/crown", art.CROWN)
    art.draw_menu(opts.navigation_bmenu, "main/menu", art.HOME, texture_relative=f"main/{art.HOME_FONT}")
    art.draw_menu(opts.navigation_bmenu, "main/sections", art.SECTIONS, texture_relative=f"main/{art.SECTIONS_FONT}")
    draw_old_layouts(gui, opts.bmenu)
    if not opts.plates_only:
        draw_legacy_cards(gui, opts.bmenu)
    draw_back(gui, opts.bmenu, opts.navigation_bmenu)
    if not opts.plates_only:
        draw_titles(gui)
        draw_illustrated_plates(gui)


if __name__ == "__main__":
    main()
