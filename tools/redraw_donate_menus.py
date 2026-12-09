#!/usr/bin/env python3
"""Перерисовка меню /donate (donate/main и donate/groups) в стиле /kits: карточки display_face,
скругление round_tiles, спрайты SPRITES на подставке, подписи шрифтом меню.

Конфиг BMenu не нужен: раскладка известна (donate/main — плашка 7x2 в ряду 1, «Назад» в ряду 4;
donate/groups — 13 привилегий по три в ряд + «Как купить», «Назад» в ряду 5). Плашка «Назад»
берётся из текущей текстуры без изменений.

python3 -I redraw_donate_menus.py [--preview DIR]
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pathlib import Path
from PIL import Image, ImageDraw
import redraw_stormrise_menus as R
import reletter_menus as RL
import round_tiles as RT
import tinyfont

GUI = R.GUI
YELLOW = "#FFD500"

# цифры и ₽ шрифтом 3x5 для строки цены
DIG = {
    "0": ".##.|#..#|#..#|#..#|.##.", "1": ".#..|##..|.#..|.#..|###.", "2": ".##.|#..#|..#.|.#..|####",
    "3": "###.|...#|.##.|...#|###.", "4": "#..#|#..#|####|...#|...#", "5": "####|#...|###.|...#|###.",
    "6": ".##.|#...|###.|#..#|.##.", "7": "####|...#|..#.|.#..|.#..", "8": ".##.|#..#|.##.|#..#|.##.",
    "9": ".##.|#..#|.###|...#|.##.", "₽": "###.|#..#|###.|####|#...",
}
EXTRA_PUNCT = {".": "5:#"}
REG = {**RL.REGULAR, **EXTRA_PUNCT}
NAR = {**RL.NARROW, **EXTRA_PUNCT}

# гальваника спрайта «розовый самоцвет» для второго камня
R.SPRITES["gem_pink"] = ("ruby", "ruby", R.SPRITES["gem"][2])

# (подпись, спрайт, палитра, цена) — спрайты и палитры те же, что у одноимённых наборов в /kits
RANKS = [
    ("Странник", "boot", "copper", 49), ("Хранитель", "shield", "pine", 99), ("Искатель", "pick", "teal", 129),
    ("Провидец", "spyglass", "blue", 199), ("Архонт", "scepter", "copper", 269), ("Астрал", "star", "violet", 300),
    ("Титан", "hammer", "amber", 389), ("Герцог", "banner", "blue", 469), ("Князь", "key", "berry", 519),
    ("Спонсор", "ingot", "violet", 899), ("Император", "crown", "red", 599), ("Winter", "snowflake", "teal", 499),
    ("D.helper", "clover", "pine", 1199),
]
HOW_TO = ("Как купить", "scroll", "amber")


def hexrgb(c):
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))


def letters(label, alphabet):
    width, pts = 0, []
    for ch in label:
        if ch == " ":
            width += 3
            continue
        top, glyph = alphabet[ch].split(":")
        rows, off = glyph.split("|"), int(top)
        for y, row in enumerate(rows):
            pts += [(width + x, y + off) for x, p in enumerate(row) if p == "#"]
        width += max(map(len, rows)) + 1
    return width - 1, pts


def name_line(draw, x, y, avail, label, shadow, shade=True):
    for alphabet in (REG, NAR):
        w, pts = letters(label, alphabet)
        if w <= avail:
            break
    assert w <= avail, (label, w, avail)
    ink = {(x + a, y + b) for a, b in pts}
    if shade:
        draw.point(list({(a, b + 1) for a, b in ink} - ink), shadow)
    draw.point(list(ink), R.CREAM)


def price_line(draw, x, y, price, shadow):
    pts, cx = [], x
    for ch in f"{price} ₽":
        if ch == " ":
            cx += 3
            continue
        rows = DIG[ch].split("|")
        pts += [(cx + i, y + j) for j, row in enumerate(rows) for i, p in enumerate(row) if p == "#"]
        cx += len(rows[0]) + 1
    ink = set(pts)
    draw.point(list({(a + 0, b + 1) for a, b in ink} - ink), shadow)
    draw.point(list(ink), YELLOW)
    return cx - x - 1


def rank_card(draw, x, y, width, label, icon, board, price=None):
    """Карточка 52x16: спрайт слева на подставке, имя и цена (две строки) справа."""
    R.display_face(draw, x, y, width, 16, board)
    _, shadow, local, mid, light, _ = R.BOARDS[board]
    draw.line((x + 3, y + 13, x + 12, y + 13), mid)
    draw.line((x + 3, y + 13, x + 5, y + 13), light)
    draw.line((x + 4, y + 14, x + 12, y + 14), local)
    R.put_sprite(draw, icon, x + 7, y + 13, shadow)
    left, avail = x + 14, width - 14 - 1
    outline = hexrgb(R.BOARDS[board][0])
    if price is None:
        # одна строка по центру по вертикали, как в /kits (две строки в «Как купить»)
        first, _, second = label.partition(" ")
        name_line(draw, left, y + 1, avail, first, outline)
        _, pts = tinyfont.text(second)
        ink = {(left + a, y + 9 + b) for a, b in pts}
        draw.point(list({(a, b + 1) for a, b in ink} - ink), outline)
        draw.point(list(ink), YELLOW)
    else:
        name_line(draw, left, y + 1, avail, label, outline, shade=False)
        price_line(draw, left, y + 9, price, outline)


def banner_card(draw, x, y, width, height, board):
    """Большая плашка «Донатные ранги»: подпись слева, справа витрина: короны, звезда, ключ, самоцветы."""
    R.display_face(draw, x, y, width, height, board)
    _, shadow, local, mid, light, rim = R.BOARDS[board]
    outline = hexrgb(R.BOARDS[board][0])
    name_line(draw, x + 8, y + 7, 52, "Донатные", outline)
    name_line(draw, x + 8, y + 17, 52, "ранги", outline)
    floor = y + height - 6
    shelf = R.COUNTER[3], R.COUNTER[2], R.COUNTER[1]
    left, right = x + 56, x + width - 4
    draw.line((left, floor, right, floor), shelf[1])
    draw.line((left + 1, floor + 1, right - 1, floor + 1), shelf[2])
    draw.line((left, floor, left + 14, floor), shelf[0])
    # постамент под короной
    cx = x + 90
    draw.rectangle((cx - 8, floor - 3, cx + 8, floor - 1), fill=shelf[1])
    draw.line((cx - 8, floor - 3, cx + 8, floor - 3), shelf[0])
    draw.line((cx - 7, floor - 1, cx + 7, floor - 1), shelf[2])
    R.put_sprite(draw, "gem", x + 63, floor, shadow)
    R.put_sprite(draw, "star", x + 76, floor, shadow)
    R.put_sprite(draw, "crown", cx, floor - 3, shadow)
    R.put_sprite(draw, "key", x + 104, floor, shadow)
    R.put_sprite(draw, "gem_pink", x + 116, floor, shadow)
    for dx, dy in ((58, 7), (70, 10), (84, 6), (97, 9), (110, 6), (119, 12), (14, 27)):
        draw.point((x + dx, y + dy), rim)
        draw.point((x + dx - 1, y + dy), light)
        draw.point((x + dx + 1, y + dy), light)
        draw.point((x + dx, y + dy - 1), light)
        draw.point((x + dx, y + dy + 1), light)


def keep_footer(source, top):
    layer = Image.new("RGBA", source.size)
    layer.paste(source.crop((0, top, source.width, source.height)), (0, top))
    return layer


def redraw_groups(save=True):
    path = GUI / "slots/donate/groups.png"
    with Image.open(path) as src:
        old = src.convert("RGBA")
    layer = keep_footer(old, 107)
    draw = ImageDraw.Draw(layer)
    for i, (label, icon, board, price) in enumerate(RANKS):
        row, col = divmod(i, 3)
        rank_card(draw, 8 + 54 * col, 18 + 18 * row, 52, label, icon, board, price)
    rank_card(draw, 62, 90, 52, HOW_TO[0], HOW_TO[1], HOW_TO[2])
    for t in RT.find_tiles(layer):
        RT.round_tile(layer, *t)
    assert layer.getbbox()[2] == old.getbbox()[2], "ширина глифа изменилась"
    if save:
        layer.save(path, optimize=True)
    return old, layer


def redraw_main(save=True):
    path = GUI / "slots/donate/main.png"
    with Image.open(path) as src:
        old = src.convert("RGBA")
    layer = keep_footer(old, 89)
    draw = ImageDraw.Draw(layer)
    banner_card(draw, 26, 36, 124, 34, "berry")
    for t in RT.find_tiles(layer):
        RT.round_tile(layer, *t)
    assert layer.getbbox()[2] == old.getbbox()[2], "ширина глифа изменилась"
    if save:
        layer.save(path, optimize=True)
    return old, layer


def preview(rows, slots, header, frame_rows, out, scale=4):
    frame = Image.open(GUI / f"common/frame_r{frame_rows}.png").convert("RGBA")
    head = Image.open(GUI / header).convert("RGBA")
    cv = Image.new("RGBA", (frame.width + 8, frame.height + 8), (110, 110, 110, 255))
    cv.alpha_composite(frame, (4, 4))
    cv.alpha_composite(slots, (4 + 6, 4 + 23))
    cv.alpha_composite(head, (4 + 15, 4 + 19))
    cv.resize((cv.width * scale, cv.height * scale), Image.NEAREST).save(out)


if __name__ == "__main__":
    prev = None
    if "--preview" in sys.argv:
        prev = Path(sys.argv[sys.argv.index("--preview") + 1])
        prev.mkdir(parents=True, exist_ok=True)
    pairs = [("groups", redraw_groups, 6, "menu_header/donate/groups.png"),
             ("main", redraw_main, 5, "menu_header/donate/main.png")]
    for name, fn, frows, header in pairs:
        old, new = fn(save=prev is None)
        if prev:
            preview(frows, old, header, frows, prev / f"{name}_old.png")
            preview(frows, new, header, frows, prev / f"{name}_new.png")
    print("ok")
