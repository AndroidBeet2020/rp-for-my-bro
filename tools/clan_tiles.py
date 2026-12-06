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
    (3, 6, 3, "Закрыть", "arrow", "violet"),
)


def build():
    with Image.open(GUI / "common/frame_r4.png") as original:
        frame = original.convert("RGBA")
    with Image.open(GUI / "menu_header/kits/main.png") as original:
        header = original.convert("RGBA")
    draw = ImageDraw.Draw(header)
    for y in range(6, 17):
        draw.line((8, y, header.width - 9, y), header.getpixel((8, y)))
    alphabet = {**art.TYPE, "Ы": "0:#....#|#....#|##...#|#.#..#|##...#"}
    width, dots = art.letters("КЛАНЫ", alphabet, tracking=3)
    left = (header.width - width - 1) // 2
    ink = {(left + x + step, 6 + y) for x, y in dots for step in (0, 1)}
    draw.point([(x + 1, y + 1) for x, y in ink], art.INK)
    draw.point(list(ink), art.CREAM)
    frame.alpha_composite(header, (15, 19))

    layer = Image.new("RGBA", (176, 90))
    draw = ImageDraw.Draw(layer)
    for row, col, columns, label, icon, palette in TILES:
        x, y, width = 8 + 18 * col, 18 + 18 * row, 18 * columns - 2
        art.kit_card(draw, x, y, width, label, icon, palette)
        rounding.round_tile(layer, x, y, width, 16, rounding.hx(art.BOARDS[palette][0]))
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
