#!/usr/bin/env python3
"""Build the clan dashboard using the same painter and palette as Kits."""

import json
from pathlib import Path

from PIL import Image, ImageDraw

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


def build():
    with Image.open(GUI / "common/frame_r4.png") as original:
        frame = original.convert("RGBA")
    # Keep the Kits roof and outer silhouette, with a narrower bevel around the tiles.
    draw = ImageDraw.Draw(frame)
    background = frame.getpixel((40, 50))
    for x in (11, 12, 175, 176):
        draw.line((x, 40, x, 107), fill=background)
    draw.line((9, 111, 178, 111), fill=frame.getpixel((9, 110)))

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
    with Image.open(GUI / "slots/kits/main.png") as original:
        # Include the one-pixel bevel around all four sides of the source button.
        layer.alpha_composite(original.convert("RGBA").crop((133, 107, 169, 125)), (133, 71))
    frame.alpha_composite(layer, (6, 23))
    frame.putpixel((187, frame.height - 1), (0, 0, 0, 1))
    frame.save(GUI / "clans/main_tiles.png", optimize=True)

    fonts = ROOT / "assets/stormrise/font/menu/clans"
    template = json.loads((fonts / "plain_4.json").read_text(encoding="utf-8"))
    bitmap = next(p for p in template["providers"] if p["type"] == "bitmap")
    bitmap["file"] = "stormrise:gui/clans/main_tiles.png"
    (fonts / "main_tiles.json").write_text(json.dumps(template, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    build()
