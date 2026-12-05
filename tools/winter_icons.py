#!/usr/bin/env python3
"""StormRise: иконки меню зимнего ивента (stormwinter:item/*) в стиле плиток StormRise.

Каждая иконка 16x16 собирается из форм (tilekit.Ico): цветная обводка, свет сверху-слева,
тени в холодный фиолет. adv_ready — анимация 4 кадра (16x64, .mcmeta не меняется).
Не трогает 3D-модели (gift, gift_rare, gift_legendary, nutcracker) и blank.

python3 -I tools/winter_icons.py              # перезаписать текстуры
python3 -I tools/winter_icons.py --out DIR    # записать в другую папку
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image
from tilekit import Ico, rect, ell, poly, line, shade, mix, OUT
from winter_menus import ctile, RED, GREEN, ICE, VIOLET, GOLD, WOOD, WOOD_D, O

Ico.DITHER = False; Ico.STEPS = 5; Ico.OUT_MIX = (0.15, 0.3)   # мягче, как спрайты /kits
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ITEM = os.path.join(ROOT, 'assets/stormwinter/textures/item')

CREAM = (0xFF, 0xF1, 0xD7); WHITE = (0xF7, 0xFB, 0xFF)
RIB = (0xF2, 0xC2, 0x3E); RIB_D = (0xC0, 0x86, 0x2A)
SLATE = (0x7C, 0x86, 0x9E); FROST = (0xB9, 0xD9, 0xF0); FROST_D = (0x7E, 0xAE, 0xD6)
CHECK = (0x6B, 0xE0, 0x7E); SKY = (0x6F, 0xB8, 0xEE); PAPER = (0xEE, 0xDF, 0xBF)
BERRY = (0xD9, 0x4A, 0x55)


# ---------------------------------------------------------------- общие части
def gift(i, col, x=1, y=4, w=14, h=11, rib=RIB, bow=True, lid=True):
    """подарок: корпус, крышка шире на 1 px, вертикальная лента и бант"""
    col = shade(col, 1.12)
    body = rect(x + 1, y + 3, w - 2, h - 3)
    i.shape(body, col)
    if lid:
        i.shape(rect(x, y, w, 3), shade(col, 1.1))
        for xx in range(x, x + w): i.put(xx, y + 2, shade(col, .7))     # тень под крышкой
    mx = x + w // 2 - 1
    for yy in range(y, y + h):
        i.put(mx, yy, shade(rib, 1.12)); i.put(mx + 1, yy, shade(rib, .8))
    if bow:   # две петли с дырками-обводкой
        m = {(mx - 2, y - 3), (mx - 1, y - 3), (mx + 2, y - 3), (mx + 3, y - 3),
             (mx - 2, y - 2), (mx, y - 2), (mx + 1, y - 2), (mx + 3, y - 2),
             (mx - 1, y - 1), (mx, y - 1), (mx + 1, y - 1), (mx + 2, y - 1)}
        i.shape(m, rib, flat=True)
        for (a, b) in m: i.put(a, b, shade(rib, 1.15) if b == y - 3 else (shade(rib, .85) if b == y - 1 else rib))
    return i


def check(i, x, y, c=CHECK, big=False):
    pts = [(0, 2), (1, 3), (2, 4), (3, 3), (4, 2), (5, 1), (6, 0)] if big else [(0, 1), (1, 2), (2, 3), (3, 2), (4, 1), (5, 0)]
    for a, b in pts:
        i.put(x + a, y + b + 1, shade(c, .45))
    for a, b in pts:
        i.put(x + a, y + b, c); i.put(x + a, y + b - 1, shade(c, 1.2) if big else c)


def mini_clock(i, x, y):
    i.shape(ell(x + 3, y + 3, 2.6, 2.6), (0xF6, 0xC0, 0x3E))
    for a, b in ((3, 2), (3, 3), (4, 3)):
        pass
    i.dots([(x + 2, y + 2), (x + 3, y + 2), (x + 4, y + 2), (x + 2, y + 3), (x + 4, y + 3), (x + 2, y + 4), (x + 3, y + 4), (x + 4, y + 4)], CREAM)
    i.dots([(x + 3, y + 2), (x + 3, y + 3), (x + 4, y + 3)], O)


def padlock(i, x, y, c=GOLD):
    i.shape(rect(x, y + 3, 6, 5), c)
    for a, b in ((1, 2), (1, 1), (2, 0), (3, 0), (4, 1), (4, 2)):
        i.put(x + a, y + b, (0xC9, 0xCF, 0xD9))
    i.put(x + 2, y + 5, O); i.put(x + 3, y + 5, O); i.put(x + 2, y + 6, O)


def flake_pts(cx, cy, r=5):
    pts = set()
    for k in range(-r, r + 1): pts |= {(cx + k, cy), (cx, cy + k)}
    for k in range(-(r - 2), r - 1): pts |= {(cx + k, cy + k), (cx + k, cy - k)}
    for s in (-1, 1):
        pts |= {(cx + s * (r - 1), cy - 1), (cx + s * (r - 1), cy + 1), (cx - 1, cy + s * (r - 1)), (cx + 1, cy + s * (r - 1))}
    return pts


def snowflake_ico(i, cx=7, cy=7, r=6, col=SKY):
    pts = flake_pts(cx, cy, r)
    i.shape(pts, col, flat=True)
    for (x, y) in pts:
        if (x - cx) + (y - cy) < 0: i.put(x, y, shade(col, 1.25))
    i.put(cx, cy, WHITE)
    return i


def arrow(i, col, left=True):
    pts = poly([(1, 7), (7, 1), (7, 5), (14, 5), (14, 10), (7, 10), (7, 14)])
    if not left: pts = {(15 - x, y) for x, y in pts}
    i.shape(pts, col)
    return i


def cell(col, mark=None):
    im = ctile(16, 16, col)
    return im


# ---------------------------------------------------------------- иконки
def I(): return Ico(16)


def adv_open(col):
    """открытая дверца адвента: тёмная ниша, створка слева, подарок внутри"""
    im = Image.new('RGBA', (16, 16), (0, 0, 0, 0)); px = im.load()
    for y in range(16):
        for x in range(16):
            if (x in (0, 15)) and (y in (0, 15)): continue
            if x in (0, 15) or y in (0, 15): c = O
            elif y == 1 or x == 4: c = shade(WOOD_D, .45)
            else: c = shade(WOOD_D, .72 - .16 * y / 16)
            px[x, y] = c + (255,)
    # створка: перспективная полоса цвета двери
    for y in range(1, 15):
        for x in range(1, 4):
            c = shade(col, 1.25 if x == 1 else (1.0 if x == 2 else .7))
            px[x, y] = c + (255,)
    px[2, 7] = (0xF6, 0xCF, 0x5E, 255); px[2, 8] = (0xC8, 0x8E, 0x2E, 255)
    g = Ico(16); gift(g, col, x=5, y=6, w=10, h=8)
    im.alpha_composite(g.im, (0, 0))
    return im


def adv_ready_frames():
    frames = []
    spark_sets = [((2, 2), (13, 13)), ((13, 2), (2, 13)), ((7, 1), (8, 14)), ((1, 8), (14, 7))]
    glow = [1.0, 1.12, 1.25, 1.12]
    for f in range(4):
        im = Image.new('RGBA', (16, 16), (0, 0, 0, 0)); px = im.load()
        g = glow[f]
        for y in range(16):
            for x in range(16):
                edge = x in (0, 15) or y in (0, 15)
                inner = x in (1, 14) or y in (1, 14)
                if (x in (0, 15)) and (y in (0, 15)): continue
                if edge: px[x, y] = shade(GOLD, .62 * g) + (255,)
                elif inner: px[x, y] = shade((0xFF, 0xD8, 0x6A), min(1.2, g)) + (255,)
        for (sx, sy) in spark_sets[f]:
            for a, b in ((0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)):
                X, Y = sx + a, sy + b
                if 0 <= X < 16 and 0 <= Y < 16: px[X, Y] = (WHITE if (a, b) == (0, 0) else (0xFF, 0xEE, 0xB0)) + (255,)
        frames.append(im)
    out = Image.new('RGBA', (16, 64), (0, 0, 0, 0))
    for k, im in enumerate(frames): out.alpha_composite(im, (0, 16 * k))
    return out


def adv_missed():
    """замёрзшая дверца: ледяная корка, трещины, снежинка"""
    im = ctile(16, 16, FROST_D)
    px = im.load()
    for (x, y) in ((3, 4), (4, 5), (5, 5), (6, 6), (11, 10), (12, 11), (10, 9), (3, 11), (4, 12)):
        px[x, y] = shade(FROST_D, .7) + (255,)
    for (x, y) in ((2, 2), (3, 2), (2, 3), (12, 2), (13, 3)):
        px[x, y] = WHITE + (255,)
    i = Ico(16); snowflake_ico(i, 8, 8, 4, (0xE8, 0xF5, 0xFF))
    im.alpha_composite(i.im)
    return im


def adv_tomorrow():
    i = I()
    i.shape(ell(4.5, 4.5, 3.6, 3.6), (0xF6, 0xC0, 0x3E))
    for (x, y) in ell(4.5, 4.5, 2.4, 2.4): i.put(x, y, (0xF7, 0xF2, 0xE8))
    i.dots([(4, 2), (4, 3), (4, 4), (5, 4), (6, 4)], O)
    return i.im


ICONS = {}


def reg(name):
    def d(fn): ICONS[name] = fn; return fn
    return d


for _n, _c in (('blue', ICE), ('gold', GOLD), ('green', GREEN), ('red', RED)):
    ICONS[f'adv_open_{_n}'] = (lambda c: (lambda: adv_open(c)))(_c)
ICONS['adv_ready'] = adv_ready_frames
ICONS['adv_missed'] = adv_missed
ICONS['adv_tomorrow'] = adv_tomorrow


@reg('box_ready')
def _():
    i = I(); gift(i, RED)
    i.sparkle(13, 3, WHITE); i.put(2, 6, WHITE)
    return i.im


@reg('box_big')
def _():
    i = I()
    i.shape(rect(1, 7, 14, 7), RED); i.shape(rect(0, 4, 16, 3) - {(0, 4), (15, 4)}, shade(RED, 1.08))
    for yy in range(4, 15): i.put(7, yy, shade(RIB, 1.12)); i.put(8, yy, shade(RIB, .82))
    for xx in range(0, 16):
        if xx not in (7, 8): i.put(xx, 5, RIB)
    i.shape(ell(4.5, 2, 2.4, 1.6) | ell(11.5, 2, 2.4, 1.6), RIB)
    i.put(7, 3, shade(RIB, 1.2)); i.put(8, 3, shade(RIB, .9))
    return i.im


@reg('box_claimed')
def _():
    i = I()
    i.shape(rect(2, 8, 12, 6), GREEN)
    for yy in range(8, 14): i.put(7, yy, shade(RIB, 1.12)); i.put(8, yy, shade(RIB, .82))
    lid = poly([(1, 4), (12, 1), (13, 4), (2, 7)])
    i.shape(lid, shade(GREEN, 1.1))
    check(i, 5, 9, (0xE9, 0xFF, 0xEC), big=True)
    return i.im


@reg('box_locked')
def _():
    i = I(); gift(i, SLATE, rib=(0xA9, 0xAF, 0xBD))
    padlock(i, 5, 7)
    return i.im


@reg('box_missed')
def _():
    i = I(); gift(i, FROST_D, rib=(0xD8, 0xEC, 0xFA))
    for (x, y) in ((3, 8), (4, 8), (3, 9), (11, 11), (12, 11), (10, 12), (2, 4), (3, 4), (12, 4)):
        i.put(x, y, WHITE)
    i.sparkle(12, 8, WHITE)
    return i.im


@reg('box_tomorrow')
def _():
    i = I(); gift(i, VIOLET)
    i.shape(ell(11.5, 11.5, 3.2, 3.2), (0xF6, 0xC0, 0x3E))
    i.dots([(11, 10), (12, 10), (10, 11), (13, 11), (10, 12), (13, 12), (11, 13), (12, 13), (11, 11), (12, 12)], CREAM)
    i.dots([(11, 10), (11, 11), (12, 11)], O)
    return i.im


@reg('btn_claim')
def _():
    i = I(); gift(i, GREEN)
    check(i, 4, 8, (0xF0, 0xFF, 0xF2), big=True)
    return i.im


@reg('btn_back')
def _(): return arrow(I(), SKY, True).im


@reg('btn_prev')
def _(): return arrow(I(), GOLD, True).im


@reg('btn_next')
def _(): return arrow(I(), GOLD, False).im


@reg('btn_close')
def _():
    i = I()
    pts = line(3, 3, 12, 12, 2) | line(3, 12, 12, 3, 2)
    i.shape(pts, BERRY); return i.im


@reg('btn_info')
def _():
    i = I(); i.shape(ell(7.5, 7.5, 6, 6), (0x4E, 0x8E, 0xE0))
    i.dots([(7, 3), (8, 3), (7, 4), (8, 4)], CREAM)
    i.dots([(7, y) for y in range(6, 12)] + [(8, y) for y in range(6, 12)] + [(6, 6), (6, 11), (9, 11)], CREAM)
    return i.im


@reg('btn_star')
def _():
    i = I()
    i.shape(poly([(7, 0), (9, 5), (15, 5), (10, 9), (12, 15), (7, 11), (3, 15), (5, 9), (0, 5), (5, 5)]), GOLD)
    return i.im


@reg('btn_calendar')
def _():
    i = I()
    i.shape(rect(1, 3, 14, 12), (0xF4, 0xEE, 0xE2), flat=True)
    for y in range(3, 7):
        for x in range(1, 15): i.put(x, y, shade(RED, 1.15 - .1 * (y - 3)))
    for x in range(1, 15): i.put(x, 14, (0xD6, 0xCC, 0xBE))
    for x in (4, 11): i.put(x, 1, (0xC9, 0xCF, 0xD9)); i.put(x, 2, (0xC9, 0xCF, 0xD9)); i.put(x, 3, (0x8A, 0x90, 0x9C))
    D = {'3': ['###', '..#', '.##', '..#', '###'], '1': ['.#', '##', '.#', '.#', '.#']}
    x0 = 4
    for ch in '31':
        for yy, r in enumerate(D[ch]):
            for xx, v in enumerate(r):
                if v == '#': i.put(x0 + xx, 8 + yy, (0xB8, 0x2F, 0x3A))
        x0 += len(D[ch][0]) + 2
    return i.im


@reg('btn_boss')
def _():
    i = I()
    i.shape(ell(7.5, 8, 6, 5) | rect(4, 10, 8, 4), (0xE6, 0xEE, 0xF6))
    for (x, y) in ((5, 8), (6, 8), (5, 9), (6, 9), (9, 8), (10, 8), (9, 9), (10, 9)):
        i.put(x, y, SKY if y == 8 else (0x3F, 0x7F, 0xC8))
    i.dots([(7, 11), (8, 11)], (0x55, 0x60, 0x78))
    i.dots([(5, 13), (7, 13), (9, 13)], (0x9A, 0xA8, 0xBC))
    i.shape({(4, 2), (4, 3), (5, 3), (6, 2), (7, 1), (7, 2), (7, 3), (8, 2), (9, 3), (10, 3), (10, 2), (6, 3), (8, 3), (9, 2)} | rect(4, 3, 7, 1), (0x9F, 0xD4, 0xF5))
    return i.im


@reg('btn_newyear')
def _():
    i = I()
    cols = [BERRY, RIB, SKY, CHECK, (0xC9, 0xA8, 0xFF), BERRY, SKY, RIB]
    dirs = ((0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1))
    mask = set()
    for dx, dy in dirs: mask |= {(7 + dx * t, 7 + dy * t) for t in range(2, 7)}
    mask |= ell(7, 7, 1.5, 1.5)
    i.shape(mask, RIB, flat=True)
    for k, (dx, dy) in enumerate(dirs):
        for t in range(2, 7):
            i.put(7 + dx * t, 7 + dy * t, shade(cols[k], 1.2 if t == 6 else (1.0 if t > 3 else .9)))
        i.put(7 + dx * 6, 7 + dy * 6, WHITE)
    i.dots([(6, 7), (8, 7), (7, 6), (7, 8)], (0xFF, 0xE6, 0x8A)); i.put(7, 7, WHITE)
    return i.im


@reg('btn_quests')
def _():
    i = I()
    i.shape(rect(3, 2, 10, 12), PAPER)
    i.shape(rect(2, 1, 12, 2), shade(PAPER, .9)); i.shape(rect(2, 13, 12, 2), shade(PAPER, .9))
    for y in (5, 7, 9):
        for x in range(5, 11 if y != 9 else 9): i.put(x, y, (0x9C, 0x84, 0x6A))
    i.dots([(10, 10), (11, 10), (10, 11)], BERRY)
    return i.im


@reg('btn_season')
def _():
    i = I()
    i.shape(poly([(7, 0), (14, 7), (7, 15), (0, 7)]), VIOLET)
    i.dots([(5, 4), (4, 5), (6, 3)], (0xE8, 0xDC, 0xFF))
    i.dots([(7, y) for y in range(2, 14)], shade(VIOLET, 1.25))
    return i.im


@reg('btn_shop')
def _():
    i = I()
    i.shape(rect(2, 5, 12, 10), (0xB8, 0x7A, 0x48))
    i.dots([(5, 2), (5, 3), (5, 4), (6, 1), (7, 1), (8, 1), (9, 1), (10, 2), (10, 3), (10, 4)], (0x5A, 0x3A, 0x26))
    for (x, y) in flake_pts(8, 10, 3): i.put(x, y, WHITE)
    return i.im


@reg('btn_stash')
def _():
    i = I()
    i.shape(rect(1, 6, 14, 8), ICE)
    i.shape(rect(1, 3, 14, 3), shade(ICE, 1.1))
    for x in range(2, 14, 3):
        for y in range(7, 13): i.put(x, y, shade(ICE, .78))
    i.dots([(7, 6), (8, 6), (7, 7), (8, 7)], GOLD)
    for x in range(1, 15):
        i.put(x, 2, WHITE); i.put(x, 3, (0xDC, 0xEB, 0xF5) if x % 3 else WHITE)
    i.dots([(3, 1), (4, 1), (9, 1), (10, 1), (11, 1)], WHITE)
    return i.im


@reg('claimed')
def _():
    i = I()
    i.shape(rect(1, 7, 14, 7), WOOD)
    i.shape(rect(1, 3, 14, 4), shade(WOOD, 1.12))
    for x in range(1, 15): i.put(x, 7, shade(WOOD, .65))
    i.dots([(7, 5), (8, 5), (7, 6), (8, 6), (7, 7), (8, 7)], GOLD)
    check(i, 4, 9, CHECK, big=True)
    return i.im


@reg('cell_empty')
def _():
    im = Image.new('RGBA', (16, 16), (0, 0, 0, 0)); px = im.load()
    for y in range(16):
        for x in range(16):
            if (x in (0, 15)) and (y in (0, 15)): continue
            if x in (0, 15) or y in (0, 15): c = (0x7E, 0x71, 0x6E)
            elif x == 1 or y == 1: c = (0x8F, 0x83, 0x7C)
            else: c = (0xA6, 0x99, 0x8E)
            px[x, y] = c + (255,)
    return im


@reg('cell_done')
def _():
    im = ctile(16, 16, GREEN)
    i = Ico(16); check(i, 4, 6, (0xF0, 0xFF, 0xF2), big=True); im.alpha_composite(i.im)
    return im


@reg('cell_current')
def _():
    im = ctile(16, 16, GOLD)
    px = im.load()
    for (x, y) in ((7, 4), (8, 4), (6, 5), (9, 5), (5, 6), (10, 6)):
        pass
    i = Ico(16)
    i.shape(poly([(7, 3), (8, 6), (12, 6), (9, 8), (10, 12), (7, 10), (5, 12), (6, 8), (3, 6), (6, 6)]), (0xFF, 0xF0, 0xB8))
    im.alpha_composite(i.im)
    return im


@reg('clock')
def _():
    i = I()
    i.shape(ell(7.5, 8, 6.5, 6.5), (0xF6, 0xC0, 0x3E))
    for (x, y) in ell(7.5, 8, 4.6, 4.6): i.put(x, y, (0xF7, 0xF2, 0xE8))
    i.dots([(7, 4), (7, 5), (7, 6), (7, 7), (8, 8), (9, 9), (10, 9)], O)
    i.dots([(7, 3), (12, 8), (7, 12), (3, 8)], (0xA2, 0x9B, 0x99))
    i.dots([(2, 1), (3, 1), (12, 1), (13, 1)], (0xC9, 0xCF, 0xD9))
    return i.im


@reg('frost_shard')
def _():
    i = I()
    i.shape(poly([(12, 1), (14, 3), (5, 13), (2, 14), (3, 11)]), (0x8F, 0xCF, 0xF2))
    i.dots([(11, 3), (10, 4), (9, 5), (8, 6), (7, 7), (6, 8)], WHITE)
    i.sparkle(3, 3, WHITE)
    return i.im


@reg('ice_key')
def _():
    i = I()
    i.shape(ell(4, 4, 3, 3) - ell(4, 4, 1, 1), (0x8F, 0xCF, 0xF2))
    i.shape(line(6, 6, 13, 13, 2), (0x8F, 0xCF, 0xF2))
    i.shape({(10, 12), (11, 13), (12, 10), (13, 11)} | {(9, 13), (13, 9)}, (0x8F, 0xCF, 0xF2))
    i.dots([(3, 2), (2, 3)], WHITE)
    return i.im


@reg('quest_done')
def _():
    i = I(); i.shape(ell(7.5, 7.5, 6.5, 6.5), GREEN)
    check(i, 4, 6, (0xF0, 0xFF, 0xF2), big=True)
    return i.im


@reg('quest_lock')
def _():
    i = I()
    i.shape(rect(2, 7, 12, 8), GOLD)
    for (x, y) in ((4, 6), (4, 5), (4, 4), (5, 3), (6, 2), (7, 2), (8, 2), (9, 2), (10, 3), (11, 4), (11, 5), (11, 6)):
        i.put(x, y, (0xC9, 0xCF, 0xD9)); i.put(x + (1 if x < 7 else -1), y, (0x8A, 0x90, 0x9C)) if y > 3 else None
    i.dots([(7, 9), (8, 9), (7, 10), (8, 10), (7, 11), (8, 12)], shade(GOLD, .4))
    return i.im


@reg('snow_pile')
def _():
    i = I()
    i.shape(ell(7.5, 13, 7, 6) & rect(0, 6, 16, 9), (0xE8, 0xF0, 0xF6))
    for (x, y) in flake_pts(8, 4, 3): i.put(x, y, SKY)
    i.put(8, 4, WHITE)
    return i.im


@reg('snowflake')
def _():
    return snowflake_ico(I(), 7, 7, 7).im


def main():
    out = ITEM
    if '--out' in sys.argv: out = sys.argv[sys.argv.index('--out') + 1]
    os.makedirs(out, exist_ok=True)
    for name, fn in ICONS.items():
        im = fn()
        old = Image.open(os.path.join(ITEM, name + '.png'))
        assert im.size == old.size, (name, im.size, old.size)
        p = os.path.join(out, name + '.png'); im.save(p)
    print(len(ICONS), 'icons ->', out)


if __name__ == '__main__':
    main()
