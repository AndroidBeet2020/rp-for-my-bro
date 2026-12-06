#!/usr/bin/env python3
"""Build the clan dashboard and submenus with the same pixel-art tiles."""

import json
from pathlib import Path

from PIL import Image, ImageDraw

import pixfont
import redraw_stormrise_menus as art
import round_tiles as rounding

ROOT = Path(__file__).resolve().parents[1]
GUI = ROOT / "assets/stormrise/textures/gui"

TILES = (
    (0, 0, 3, "Состав", "shield", "blue"),
    (0, 3, 3, "О клане", "banner", "pine"),
    (0, 6, 3, "Склад", "crate", "teal"),
    (1, 0, 3, "Броня", "armor", "copper"),
    (1, 3, 3, "Казна", "ingot", "amber"),
    (1, 6, 3, "Опции", "bench", "violet"),
    (2, 0, 3, "Дома", "compass", "blue"),
    (2, 3, 3, "Стиль", "tag", "berry"),
    (2, 6, 3, "Развитие", "star", "red"),
    (3, 0, 6, "Клановый магазин", "emerald", "pine"),
)

HEADER_ENDS = (
    ("##..##", "##.##.", "####..", "###...", "####..", "##.##.", "##..##"),
    ("..####", "..####", ".##.##", ".##.##", ".##.##", "##..##", "##..##"),
)

LIST_SLOTS = (*range(10, 17), *range(19, 26), *range(28, 35))
SWATCH_SLOTS = (*range(10, 16), *range(19, 25), *range(28, 34), *range(37, 43))
PAGINATION = {"violet": (45, 49, 53)}

# These are the item slots used by StormClans' menu files and the shop windows.
# Shared legacy glyphs retain their original title position and item slots.
SUBMENUS = {
    "members_tiles": (6, "Участники клана", {
        "blue": LIST_SLOTS, "pine": (50,), "amber": (4, 49), "violet": (45, 48, 53),
    }),
    "member_tiles": (5, "Участник клана", {
        "blue": LIST_SLOTS[:14], "amber": (4, 32), "red": (30,), "violet": (40,),
    }),
    "storage_tiles": (6, "Хранилище клана", {
        "teal": (*LIST_SLOTS, *range(37, 44)), "amber": (4,), "violet": (49,), "pine": (53,),
    }),
    "armor_tiles": (6, "Цвет брони", {
        "copper": SWATCH_SLOTS, "blue": (48,), "amber": (49,), "violet": (50,),
    }),
    "treasury_tiles": (3, "Казна клана", {
        "pine": (11,), "amber": (13,), "copper": (15,), "violet": (22,),
    }),
    "settings_tiles": (4, "Настройки клана", {
        "blue": (10,), "pine": (12,), "teal": (13,), "berry": (14,), "amber": (16,),
        "red": (22,), "violet": (31,),
    }),
    "homes_tiles": (4, "Дома клана", {
        "blue": (11, 13, 15), "red": (20, 22, 24), "amber": (4,), "violet": (31,),
    }),
    "style_tiles": (6, "Оформление названия", {
        "berry": SWATCH_SLOTS, "red": (47,), "amber": (49,), "pine": (51,), "violet": (53,),
    }),
    "experience_tiles": (5, "Развитие клана", {
        "amber": (13,), "red": (20, 29), "blue": (22, 31), "pine": (24, 33),
        "violet": (36, 40, 44),
    }),
    "shop_tiles": (6, "Клановый магазин", {"pine": LIST_SLOTS, "amber": (4,), **PAGINATION}),
    "recipients_tiles": (6, "Получатель покупки", {"blue": LIST_SLOTS, **PAGINATION}),
}

LEGACY_PALETTES = {
    "confirm": ("pine", {15: "red"}),
    "experience": ("red", {13: "amber", 40: "violet"}),
    "gradients": ("berry", {36: "violet", 40: "violet", 44: "violet"}),
    "member": ("blue", {15: "red", 22: "violet"}),
    "members": ("blue", dict.fromkeys((45, 49, 53), "violet")),
    "no-clan": ("pine", {15: "blue", 22: "violet"}),
    "recipient": ("blue", {11: "pine", 22: "violet"}),
    "recipients": ("blue", dict.fromkeys((45, 49, 53), "violet")),
    "settings": ("violet", {11: "copper", 13: "pine", 15: "teal"}),
    "shop": ("pine", {4: "amber", **dict.fromkeys((45, 49, 53), "violet")}),
}


def menu_frame(rows):
    with Image.open(GUI / f"common/frame_r{rows}.png") as original:
        frame = original.convert("RGBA")
    draw = ImageDraw.Draw(frame)
    background = frame.getpixel((40, 50))
    for x in (11, 12, 175, 176):
        draw.line((x, 40, x, frame.height - 6), fill=background)
    bottom = frame.height - 2
    draw.line((9, bottom, 178, bottom), fill=frame.getpixel((9, bottom - 1)))
    frame.putpixel((187, frame.height - 1), (0, 0, 0, 1))
    return frame


def build_main():
    frame = menu_frame(4)
    with Image.open(GUI / "menu_header/kits/main.png") as original:
        header = original.convert("RGBA")
    reference = header.copy()
    draw = ImageDraw.Draw(header)
    for y in range(6, 17):
        draw.line((8, y, header.width - 9, y), header.getpixel((8, y)))
    # А, Н and Ы are pixels from the Kits caption. К and Л use the same seven-pixel weight.
    glyphs = list(HEADER_ENDS)
    for left, right in ((64, 70), (57, 63), (92, 102)):
        glyphs.append(tuple(
            "".join("#" if min(reference.getpixel((x, y))[:3]) > 200 else "." for x in range(left, right))
            for y in range(8, 15)
        ))
    width = sum(len(glyph[0]) for glyph in glyphs) + (len(glyphs) - 1)
    left = (header.width - width) // 2
    for glyph in glyphs:
        draw.point([(left + x, y + 8) for y, row in enumerate(glyph)
                    for x, value in enumerate(row) if value == "#"], art.CREAM)
        left += len(glyph[0]) + 1
    frame.alpha_composite(header, (15, 19))

    layer = Image.new("RGBA", (176, 90))
    draw = ImageDraw.Draw(layer)
    for row, col, columns, label, icon, palette in TILES:
        x, y, width = 8 + 18 * col, 18 + 18 * row, 18 * columns - 2
        art.kit_card(draw, x, y, width, label, icon, palette)
        rounding.round_tile(layer, x, y, width, 16, rounding.hx(art.BOARDS[palette][0]))
    # Extend only the plain end of the shop tile by one slot, keeping its lettering and bevel.
    x, y, width, height = 8, 72, 106, 16
    shop = layer.crop((x, y, x + width, y + height))
    edge = width - 5
    layer.paste(shop.crop((edge - 1, 0, edge, height)).resize((18, height), Image.Resampling.NEAREST), (x + edge, y))
    layer.paste(shop.crop((edge, 0, width, height)), (x + edge + 18, y))
    frame.alpha_composite(layer, (6, 23))
    frame.save(GUI / "clans/main_tiles.png", optimize=True)
    write_font("main_tiles", 4)


def write_font(name, rows):
    fonts = ROOT / "assets/stormrise/font/menu/clans"
    template = json.loads((fonts / f"plain_{rows}.json").read_text(encoding="utf-8"))
    bitmap = next(p for p in template["providers"] if p["type"] == "bitmap")
    bitmap["file"] = f"stormrise:gui/clans/{name}.png"
    (fonts / f"{name}.json").write_text(json.dumps(template, indent=2) + "\n", encoding="utf-8")


def draw_cells(frame, groups):
    tile = Image.new("RGBA", (16, 16))
    for palette, slots in groups.items():
        tile.paste((0, 0, 0, 0), (0, 0, 16, 16))
        art.display_face(ImageDraw.Draw(tile), 0, 0, 16, 16, palette)
        rounding.round_tile(tile, 0, 0, 16, 16, rounding.hx(art.BOARDS[palette][0]))
        for slot in slots:
            row, col = divmod(slot, 9)
            frame.alpha_composite(tile, (14 + 18 * col, 41 + 18 * row))


def draw_shop_catalog(frame):
    tray = Image.new("RGBA", (160, 18))
    draw = ImageDraw.Draw(tray)
    art.display_face(draw, 0, 0, tray.width, tray.height, "pine")
    rounding.round_tile(tray, 0, 0, tray.width, tray.height, rounding.hx(art.BOARDS["pine"][0]))
    for y in (58, 76, 94):
        frame.alpha_composite(tray, (14, y))

    draw_cells(frame, {"teal": LIST_SLOTS, **PAGINATION})
    balance = Image.new("RGBA", (90, 16))
    draw = ImageDraw.Draw(balance)
    art.display_face(draw, 0, 0, balance.width, balance.height, "amber")
    rounding.round_tile(balance, 0, 0, balance.width, balance.height, rounding.hx(art.BOARDS["amber"][0]))
    art.caption(draw, 6, 4, 29, "Казна", center=True, shadow=art.BOARDS["amber"][0])
    art.caption(draw, 55, 4, 29, "клана", center=True, shadow=art.BOARDS["amber"][0])
    frame.alpha_composite(balance, (49, 41))


def build_submenus():
    with Image.open(GUI / "menu_header/kits/main.png") as original:
        plate = original.convert("RGBA")
    draw = ImageDraw.Draw(plate)
    for y in range(6, 17):
        draw.line((8, y, plate.width - 9, y), plate.getpixel((8, y)))

    for name, (rows, label, groups) in SUBMENUS.items():
        frame = menu_frame(rows)
        header = plate.copy()
        width, points = pixfont.text_bitmap(label)
        assert width < header.width - 16, label
        x = (header.width - width) // 2
        draw = ImageDraw.Draw(header)
        draw.point([(x + dx + 1, 9 + dy) for dx, dy in points], art.INK)
        draw.point([(x + dx, 8 + dy) for dx, dy in points], art.CREAM)
        frame.alpha_composite(header, (15, 19))
        if name == "shop_tiles":
            draw_shop_catalog(frame)
        else:
            draw_cells(frame, groups)
        frame.save(GUI / f"clans/{name}.png", optimize=True)
        write_font(name, rows)

    # Older layouts still use their original header glyphs and caption offset.
    for name, (base, accents) in LEGACY_PALETTES.items():
        path = GUI / f"clans/{name}.png"
        with Image.open(path) as original:
            source = original.convert("RGBA")
        rows = (source.height - 41) // 18
        frame = menu_frame(rows)
        frame.paste(source.crop((0, 0, source.width, 41)), (0, 0))
        groups = {}
        for slot in range(rows * 9):
            row, col = divmod(slot, 9)
            x, y = 14 + 18 * col, 41 + 18 * row
            center = source.getpixel((x + 8, y + 8))
            if center != frame.getpixel((x + 8, y + 8)):
                groups.setdefault(accents.get(slot, base), []).append(slot)
        draw_cells(frame, groups)
        frame.save(path, optimize=True)


if __name__ == "__main__":
    build_main()
    build_submenus()
