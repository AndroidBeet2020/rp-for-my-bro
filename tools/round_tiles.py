#!/usr/bin/env python3
"""Скругление углов и подправленная рамка у плиток меню (как на плитках FunTime),
прямо в готовых слоях slots/*. Рисунок, иконки и текст не меняются.

- внешний угловой пиксель обводки убирается, внутренний угол затемняется — плитка выглядит скруглённой;
- у плиток redraw_stormrise_menus (палитры BOARDS) светлый кант идёт по всему верху и левому краю,
  справа — полутон, снизу — тень (раньше кант был только в левом верхнем углу).

python3 -I round_tiles.py [--check] [rel ...]
"""
import sys, os, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image
import redraw_stormrise_menus as R

GUI = R.GUI


def hx(c):
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))


BOARDS = {hx(v[0]): tuple(hx(c) for c in v) for v in R.BOARDS.values()}


def mix(a, b, t):
    return tuple(round(a[i] * (1 - t) + b[i] * t) for i in range(3))


def find_tiles(img):
    px = img.load()
    W, H = img.size

    def clear(q):
        return not (0 <= q[0] < W and 0 <= q[1] < H) or px[q][3] == 0

    res, taken = [], set()
    for hc in range(6, 0, -1):
        for wc in range(9, 0, -1):
            for r0 in range(0, 7 - hc):
                for c0 in range(0, 10 - wc):
                    x, y = 8 + 18 * c0, 18 + 18 * r0
                    w, h = 18 * wc - 2, 18 * hc - 2
                    if x + w > W or y + h > H:
                        continue
                    cells = {(c0 + i, r0 + j) for i in range(wc) for j in range(hc)}
                    if cells & taken:
                        continue
                    if not (clear((x + w, y + h // 2)) and clear((x - 1, y + h // 2)) and
                            clear((x + w // 2, y + h)) and clear((x + w // 2, y - 1))):
                        continue
                    if not (all(px[x + w // 2, j][3] for j in range(y, y + h)) and
                            all(px[i, y + h // 2][3] for i in range(x, x + w))):
                        continue
                    per = [(i, y) for i in range(x + 1, x + w - 1)] + [(i, y + h - 1) for i in range(x + 1, x + w - 1)] + \
                          [(x, j) for j in range(y + 1, y + h - 1)] + [(x + w - 1, j) for j in range(y + 1, y + h - 1)]
                    cols = {}
                    for p in per:
                        if px[p][3] == 255:
                            cols[px[p][:3]] = cols.get(px[p][:3], 0) + 1
                    if not cols:
                        continue
                    oc, n = max(cols.items(), key=lambda kv: kv[1])
                    if n < 0.5 * len(per) or sum(oc) > 260:
                        continue
                    res.append((x, y, w, h, oc))
                    taken |= cells
    return res


def round_tile(img, x, y, w, h, oc):
    px = img.load()
    r, b = x + w - 1, y + h - 1
    pal = BOARDS.get(oc)
    if pal:
        outline, shadow, local, mid, light, rim = pal
        face = set(pal)
        # верхний кант на всю ширину (первая четверть — блик rim, как было), левый — на всю высоту
        for i in range(x + 1, r):
            if px[i, y + 1][:3] in face and px[i, y + 1][3] == 255:
                px[i, y + 1] = (rim if i - x <= w // 4 else light) + (255,)
        for j in range(y + 2, b):
            if px[x + 1, j][:3] in face and px[x + 1, j][3] == 255:
                px[x + 1, j] = (rim if j - y < 7 else light) + (255,)
        for j in range(y + 2, b):
            if px[r - 1, j][:3] in face and px[r - 1, j][3] == 255:
                px[r - 1, j] = mid + (255,)
        for i in range(x + 2, r - 1):
            if px[i, b - 1][:3] in face and px[i, b - 1][3] == 255:
                px[i, b - 1] = shadow + (255,)
    # скругление: внешний угол прозрачный, внутренний — тёмный
    for (cx, cy), (ix, iy) in (((x, y), (x + 1, y + 1)), ((r, y), (r - 1, y + 1)),
                               ((x, b), (x + 1, b - 1)), ((r, b), (r - 1, b - 1))):
        if px[cx, cy][:3] == oc:
            px[cx, cy] = (0, 0, 0, 0)
        c = px[ix, iy]
        if c[3] == 255 and c[:3] != oc:
            px[ix, iy] = mix(oc, c[:3], 0.45) + (255,)


def run(rel, save=True):
    path = GUI / 'slots' / f'{rel}.png'
    img = Image.open(path).convert('RGBA')
    ob = img.getbbox()
    tiles = find_tiles(img)
    for t in tiles:
        round_tile(img, *t)
    assert img.getbbox()[2] == ob[2], (rel, 'ширина глифа изменилась')
    if save and tiles:
        img.save(path, optimize=True)
    return tiles


if __name__ == '__main__':
    check = '--check' in sys.argv
    only = [a for a in sys.argv[1:] if not a.startswith('--')]
    rels = only or sorted(os.path.relpath(p, GUI / 'slots')[:-4].replace(os.sep, '/')
                          for p in glob.glob(str(GUI / 'slots' / '**' / '*.png'), recursive=True))
    for rel in rels:
        t = run(rel, save=not check)
        if t:
            print(f'{rel}: плиток {len(t)}')
