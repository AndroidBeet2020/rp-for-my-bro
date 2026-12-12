#!/usr/bin/env python3
"""Плитки «Да» / «Нет» в «Подтверждении покупки» (else/confirm). Текст и значки прежние, перерисованы только плитки.

Глифы стоят на x 7 и x 99 (заголовок в конфиге BMenu), клетка покупки занимает 79..96.
Плитки 69 px: «Да» 8..76, «Нет» 99..167 — по 2 px до клетки и зеркально относительно центра.
Почти прозрачный пиксель в колонке 71 сохраняет прежнюю ширину глифа.

python3 -I confirm_menu.py
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw
import redraw_stormrise_menus as art
from reletter_menus import REGULAR

OUT = art.GUI / 'else/confirm'
W, H = 69, 46

# обводка, блик, цвета градиента (берутся первый и последний), нижняя грань
GREEN = ((14, 62, 30), (160, 250, 130), (82, 214, 82), (62, 194, 72), (46, 172, 64), (34, 150, 58), (20, 102, 44))
RED = ((84, 8, 32), (255, 158, 146), (250, 78, 90), (234, 54, 80), (212, 38, 74), (188, 26, 66), (130, 12, 48))

CHECK = """
..........#..
.........##s.
........###s.
#......###ss.
##....###ss..
###..###ss...
.######ss....
..####ss.....
...##ss......
....ss.......
"""
CROSS = """
.##.....##.
.###...###s
..###.###ss
...#####ss.
....###ss..
...#####...
..###s###..
.###ss.###.
.##ss...##s
..ss.....ss
"""


def plate(label, icon, palette, left):
    outline, rim, *bands, lip = palette
    img = Image.new('RGBA', (72, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    r, b = left + W - 1, H - 1
    d.rounded_rectangle((left, 0, r, b), radius=3, fill=outline)
    face = Image.new('L', img.size, 0)
    ImageDraw.Draw(face).rounded_rectangle((left + 1, 1, r - 1, b - 1), radius=2, fill=255)
    fill = Image.new('RGBA', img.size, (0, 0, 0, 0))
    f = ImageDraw.Draw(fill)
    top, bottom = bands[0], bands[-1]
    for y in range(1, b - 4):    # плавный переход сверху вниз, без ступенек
        t = (y - 1) / (b - 6)
        f.line((left, y, r, y), tuple(round(u + (v - u) * t) for u, v in zip(top, bottom)))
    f.rectangle((left, b - 4, r, b), fill=lip)
    img.paste(fill, (0, 0), face)
    d.line((left + 3, 1, r - 3, 1), rim)
    d.line((left + 1, 3, left + 1, b - 6), rim)

    center = left + W // 2
    rows = icon.split()
    ix = center - len(rows[0]) // 2
    for y, row in enumerate(rows):
        for x, p in enumerate(row):
            if p != '.':
                d.point((ix + x, 6 + y), art.CREAM if p == '#' else outline)
    width, points = art.letters(label, REGULAR, tracking=2)
    tx = center - width
    for color, shift in ((outline, 1), (art.CREAM, 0)):
        for x, y in points:
            px, py = tx + x * 2 + shift, 21 + y * 2 + shift
            d.rectangle((px, py, px + 1, py + 1), fill=color)
    img.putpixel((71, 0), (0, 0, 0, 1))
    return img


def draw():
    plate('Да', CHECK, GREEN, 1).save(OUT / 'plate_yes.png', optimize=True)
    plate('Нет', CROSS, RED, 0).save(OUT / 'plate_no.png', optimize=True)


if __name__ == '__main__':
    draw()
