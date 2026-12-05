#!/usr/bin/env python3
"""Перевод готовых плиток tilekit (обводка OUT, градиент цвета плитки) в новый плиточный стиль ft_tiles
прямо в текстурах слоёв, без конфигов BMenu.

Для каждой плитки на сетке слотов: фон (пиксели, пропорциональные цвету плитки и связанные с краем)
перерисовывается дизер-градиентом в тех же тонах, контур — почти чёрный, снизу тёмная полоса и тень.
Иконки (замкнуты обводкой) и текст не трогаются, только иконкам контур становится чёрным.

python3 -I ft_restyle.py [--check] [rel ...]   # rel вида donate/groups; без аргументов — все слои
"""
import sys, os, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image
import tilekit as TK
import ft_tiles as F

GUI = F.GUI
OUT = TK.OUT
SKIP = {rel for rel, _, _ in F.JOBS}


def is_bg(c, col):
    """Пиксель c — оттенок цвета плитки col (shade(col, k), k∈[0.5, 1.45])."""
    if c[3] == 0:
        return False
    k = sum(c[:3]) / max(1, sum(col))
    if not 0.45 <= k <= 1.5:
        return False
    return all(abs(c[i] - min(255, col[i] * k)) <= 6 + 4 * k for i in range(3))


def estimate_col(px, x, y, w, h):
    """Цвет плитки: из tile() пиксель (2, y) ≈ shade(col, 1.14 - 0.42 t + 0.1·(1-2/w))."""
    best = {}
    for yy in range(2, h - 3):
        c = px[x + 2, y + yy]
        best[c[:3]] = best.get(c[:3], 0) + 1
    c, _ = max(best.items(), key=lambda kv: kv[1])
    yy = [yy for yy in range(2, h - 3) if px[x + 2, y + yy][:3] == c][0]
    t = (yy - 1) / max(1, h - 3)
    k = 1.14 - 0.42 * t + 0.10 * (1 - 2 / max(1, w - 1))
    return tuple(min(255, round(v / k)) for v in c)


def find_tiles(img):
    px = img.load()
    res = []
    taken = set()
    for hc in range(6, 0, -1):
        for wc in range(9, 0, -1):
            for r0 in range(0, 7 - hc):
                for c0 in range(0, 10 - wc):
                    x, y = 8 + 18 * c0, 18 + 18 * r0
                    w, h = 18 * wc - 2, 18 * hc - 2
                    if x + w > img.width or y + h > img.height:
                        continue
                    cells = {(c0 + i, r0 + j) for i in range(wc) for j in range(hc)}
                    if cells & taken:
                        continue
                    per = [(i, y) for i in range(x + 1, x + w - 1)] + [(i, y + h - 1) for i in range(x + 1, x + w - 1)] + \
                          [(x, j) for j in range(y + 1, y + h - 1)] + [(x + w - 1, j) for j in range(y + 1, y + h - 1)]
                    def clear(q):
                        return not (0 <= q[0] < img.width and 0 <= q[1] < img.height) or px[q][3] == 0
                    gaps = clear((x + w, y + h // 2)) and clear((x - 1, y + h // 2)) and \
                        clear((x + w // 2, y + h)) and clear((x + w // 2, y - 1))
                    solid = all(px[x + w // 2, j][3] for j in range(y, y + h)) and \
                        all(px[i, y + h // 2][3] for i in range(x, x + w)) and \
                        all(px[x + 2, j][3] for j in range(y + 1, y + h - 1))
                    if gaps and solid and sum(px[p][:3] == OUT and px[p][3] == 255 for p in per) >= 0.5 * len(per) \
                            and px[x + 1, y + 1][3] == 255:
                        res.append((x, y, w, h))
                        taken |= cells
    return res


def restyle_tile(img, x, y, w, h):
    px = img.load()
    col = estimate_col(px, x, y, w, h)
    # фон: связная область «оттенков col», достижимая от внутреннего края плитки
    inside = {(i, j) for i in range(x + 1, x + w - 1) for j in range(y + 1, y + h - 1)}
    seeds = [p for p in inside if (p[0] in (x + 1, x + w - 2) or p[1] in (y + 1, y + h - 2)) and is_bg(px[p], col)]
    bg, stack = set(seeds), list(seeds)
    while stack:
        a, b = stack.pop()
        for q in ((a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)):
            if q in inside and q not in bg and is_bg(px[q], col):
                bg.add(q); stack.append(q)
    # новая плитка в тех же тонах
    board = 'tmp'
    F.R.BOARDS[board] = (F.mix(col, F.K, 0.55), TK.shade(col, 0.62), TK.shade(col, 0.82), TK.shade(col, 1.0),
                         TK.shade(col, 1.18), TK.shade(col, 1.38))
    fresh = Image.new('RGBA', img.size)
    F.face(fresh, x, y, w, h, board, seed=f'{x},{y}')
    del F.R.BOARDS[board]
    fp = fresh.load()
    for p in bg:
        px[p] = fp[p]
    # контур плитки + углы
    per = [(i, y) for i in range(x, x + w)] + [(i, y + h - 1) for i in range(x, x + w)] + \
          [(x, j) for j in range(y, y + h)] + [(x + w - 1, j) for j in range(y, y + h)]
    for p in per:
        if px[p][3] == 0 or px[p][:3] == OUT:
            px[p] = F.K + (255,)
    # кант снизу (поверх фона) и тень в зазоре
    for i in range(x + 1, x + w - 1):
        if (i, y + h - 2) in bg:
            px[i, y + h - 2] = fp[i, y + h - 2]
    if y + h < img.height:
        for i in range(x + 1, x + w):
            if px[i, y + h][3] == 0:
                px[i, y + h] = F.K + (150,)
    # обводка иконок внутри плитки — чёрная
    for p in inside - bg:
        if px[p][:3] == OUT:
            px[p] = F.K + (255,)


def run(rel, save=True):
    path = GUI / 'slots' / f'{rel}.png'
    img = Image.open(path).convert('RGBA')
    tiles = find_tiles(img)
    ob = img.getbbox()
    for t in tiles:
        keep = img.copy()
        restyle_tile(img, *t)
        if img.getbbox()[2] != ob[2]:          # плитка у правого края изменила ширину глифа — оставляем старую
            img = keep
    if save and tiles:
        img.save(path, optimize=True)
    return tiles


if __name__ == '__main__':
    check = '--check' in sys.argv
    only = [a for a in sys.argv[1:] if not a.startswith('--')]
    rels = only or sorted(os.path.relpath(p, GUI / 'slots')[:-4].replace(os.sep, '/')
                          for p in glob.glob(str(GUI / 'slots' / '**' / '*.png'), recursive=True))
    for rel in rels:
        if rel in SKIP:
            continue
        print(f'{rel}: плиток {len(run(rel, save=not check))}')
