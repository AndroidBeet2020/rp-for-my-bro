#!/usr/bin/env python3
"""StormRise: плитки с нарисованной графикой вместо майнкрафт-предметов
(/free, /menu, /kit, /donate и shop:crown). Предмет в меню — невидимый (paper, model_data 19000),
вся картинка запечена в слот-слой шрифта, кликабельные зоны — списки слотов.

python3 -I redesign_tiles.py <BMenu dir (читается и перезаписывается)> <rp root>
"""
import sys, os, re, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw
from redraw_stormrise_menus import BOARDS, put_sprite
import tilekit as T
from tilekit import *

BM, RP = sys.argv[1], sys.argv[2]
MENU = f'{BM}/menu'
ST = f'{RP}/assets/stormrise'; TEX = f'{ST}/textures/gui'
hdr0 = Image.open(f'{TEX}/shop/main/header.png').convert('RGBA')
HSH = hdr0.getpixel((56, 15))


# ------------------------------------------------------------------ плашка «Назад»
def make_plate(w=54, h=18, label='НАЗАД'):
    import pixfont as pf
    pl = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    top = [hdr0.getpixel((20, y)) for y in range(0, 4)]
    mid = hdr0.getpixel((20, 10)); bot = [hdr0.getpixel((20, y)) for y in range(17, 21)]
    for y in range(h):
        for x in range(w):
            pl.putpixel((x, y), top[y] if y < 4 else (bot[y - (h - 4)] if y >= h - 4 else mid))
    for x in range(w):
        for y in range(h):
            lx = x if x < 3 else (x - (w - 3) if x >= w - 3 else None)
            if lx is not None:
                sx = lx if x < 3 else 155 + lx
                sy = y if y < 4 else (17 + (y - (h - 4)) if y >= h - 4 else 10)
                pl.putpixel((x, y), hdr0.getpixel((sx, sy)))
    arrow = ['..#', '.##', '###', '.##', '..#']
    if w >= 50:
        tw, pts = pf.text_bitmap(label)
    else:                                        # узкая плашка — мелкий шрифт
        tw = T.tiny_w(label); pts = None
    total = 3 + 4 + tw
    ox = (w - total) // 2; oy = 6
    shp = set()
    for yy, r in enumerate(arrow):
        for xx, c in enumerate(r):
            if c == '#': shp.add((ox + xx, oy + 1 + yy))
    if pts is not None:
        for x, y in pts: shp.add((ox + 7 + x, oy + y))
    for x, y in shp:
        if 0 <= x + 1 < w and 0 <= y + 1 < h: pl.putpixel((x + 1, y + 1), HSH)
    for x, y in shp: pl.putpixel((x, y), TEXT + (255,))
    if pts is None: draw_tiny(pl, label, ox + 7, oy + 1)
    return pl


# ------------------------------------------------------------------ плитки
def box(c, r, w, h):
    return 7 + 18 * c + 1, 17 + 18 * r + 1, 18 * w - 2, 18 * h - 2


def split_lines(s):
    return s.split('|')


def strip(im, c, r, w, name, hint, col, icon, name_col=CREAM, hint_col=(255, 214, 140), seed=0):
    """плитка-полоса w x 1 слот: иконка слева, подпись справа (до двух строк)"""
    x, y, W, H = box(c, r, w, 1)
    im.alpha_composite(tile(W, H, col, seed=seed), (x, y))
    # разделитель иконка | текст
    px = im.load()
    for yy in range(3, H - 3):
        px[x + 16, y + yy] = shade(col, 0.55) + (255,)
        px[x + 17, y + yy] = shade(col, 1.2) + (255,)
    put_icon(im, icon, x, y, col)
    avail = W - 20
    lines = [(l, name_col) for l in split_lines(name)] + ([(hint, hint_col)] if hint else [])
    tw = max(T.tiny_w(l) for l, _ in lines)
    assert tw <= avail, (name, hint, tw, avail)
    n = len(lines); total = 5 * n + (n - 1) * (2 if n == 2 else 1)
    yy = y + (H - total) // 2 + (0 if n > 1 else 0)
    for l, cc in lines:
        draw_tiny(im, l, x + 19, yy, cc); yy += 5 + (2 if n == 2 else 1)


def banner(im, c, r, w, text, col, icon_l, icon_r=None, sub=None):
    x, y, W, H = box(c, r, w, 1)
    im.alpha_composite(tile(W, H, col, seed=r * 9 + c), (x, y))
    put_icon(im, icon_l, x + 1, y, col); put_icon(im, icon_r or icon_l, x + W - 17, y, col)
    tw = T.tiny_w(text)
    if sub:
        draw_tiny(im, text, x + (W - tw) // 2, y + 3)
        sw = T.tiny_w(sub); draw_tiny(im, sub, x + (W - sw) // 2, y + 9, (255, 214, 140))
    else:
        draw_tiny(im, text, x + (W - tw) // 2, y + 5)


def mini_gift(col, rib, big=False):
    """8x7 подарок для плитки награды"""
    i = Image.new('RGBA', (10, 9), (0, 0, 0, 0)); px = i.load()
    body = shade(col, 1.0)
    for yy in range(3, 9):
        for xx in range(0, 10):
            e = xx in (0, 9) or yy == 8
            px[xx, yy] = (OUT if e else (shade(col, 1.3) if (yy == 3 or xx == 1) else (shade(col, .7) if xx == 8 else body))) + (255,)
    for yy in range(4, 8): px[4, yy] = rib + (255,); px[5, yy] = rib + (255,)
    for xx in range(1, 9): px[xx, 5] = px[xx, 5] if xx in (4, 5) else shade(col, 1.12) + (255,)
    for (xx, yy) in ((3, 2), (4, 1), (5, 1), (6, 2), (3, 1), (6, 1), (2, 2), (7, 2)): px[xx, yy] = (rib if (xx, yy) in ((3, 2), (4, 1), (5, 1), (6, 2)) else OUT) + (255,)
    return i


def mini_star(col):
    i = Image.new('RGBA', (9, 9), (0, 0, 0, 0)); px = i.load()
    pts = {(4, 0), (3, 2), (4, 2), (5, 2), (0, 3), (1, 3), (2, 3), (3, 3), (4, 3), (5, 3), (6, 3), (7, 3), (8, 3),
           (1, 4), (2, 4), (3, 4), (4, 4), (5, 4), (6, 4), (7, 4), (2, 5), (3, 5), (4, 5), (5, 5), (6, 5), (2, 6), (3, 6), (5, 6), (6, 6), (1, 7), (2, 7), (6, 7), (7, 7), (3, 1), (4, 1), (5, 1)}
    for (x, y) in pts: px[x, y] = col + (255,)
    for (x, y) in ((3, 3), (4, 2), (3, 2)): px[x, y] = shade(col, 1.35) + (255,)
    for (x, y) in pts:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = (x + dx, y + dy)
            if q not in pts and 0 <= q[0] < 9 and 0 <= q[1] < 9: px[q] = OUT + (255,)
    return i


def reward_tile(im, c, r, n, col, kind):
    x, y, W, H = box(c, r, 1, 1)
    im.alpha_composite(tile(W, H, col, seed=n, stripes=False), (x, y))
    if kind == 'star': art = mini_star((255, 226, 110))
    else: art = mini_gift(shade(col, 1.15), (255, 244, 225))
    im.alpha_composite(art, (x + (W - art.width) // 2, y + 1))
    s = str(n); tw = T.tiny_w(s)
    draw_tiny(im, s, x + (W - tw) // 2 + (0 if tw % 2 else 0), y + 10)


def fmt(sl): return "'" + ','.join(map(str, sl)) + "'"
def cells(c, r, w=1, h=1): return [(r + j) * 9 + c + i for j in range(h) for i in range(w)]


# ------------------------------------------------------------------ yml
def read_menu(rel):
    s = open(f'{MENU}/{rel}.yml', encoding='utf-8').read()
    i = s.index('\nitems:\n') + len('\nitems:\n')
    head, body = s[:i], s[i:]
    anch = {}
    for m in re.finditer(r'(?m)^  ([^\s:#][^:\n]*):\s*\n    <<: \*(\S+)', body):
        anch.setdefault(m.group(1), m.group(2))
    return head, anch


def items_yml(spec, anch):
    out = ''
    for key, slots in spec:
        a = anch[key]
        out += f'  {key}:\n    <<: *{a}\n'
        if a != 'back-plate':
            out += '    material: paper\n    model_data: 19000\n'
        out += f'    slot: {fmt(slots)}\n'
    return out


FRAME_H = lambda R: 41 + 18 * R


def set_font(rel, R, slot_h):
    p = f'{ST}/font/menu/{rel}.json'
    j = json.load(open(p, encoding='utf-8'))
    for pr in j['providers']:
        if pr['type'] != 'bitmap': continue
        f = pr['file']
        if 'gui/common/frame_r' in f:
            pr['file'] = f'stormrise:gui/common/frame_r{R}.png'; pr['height'] = FRAME_H(R)
        elif f.startswith('stormrise:gui/slots/'): pr['height'] = slot_h
    json.dump(j, open(p, 'w', encoding='utf-8'), indent=2, ensure_ascii=True)


def save_menu(rel, R, sl_im, head, spec, anch, size=None):
    ns, nm = rel.split('/')
    os.makedirs(f'{TEX}/slots/{ns}', exist_ok=True)
    sl_im.save(f'{TEX}/slots/{ns}/{nm}.png')
    set_font(rel, R, sl_im.height)
    head = re.sub(r'(?m)^size: \d+', f'size: {R * 9}', head)
    open(f'{MENU}/{rel}.yml', 'w', encoding='utf-8').write(head + items_yml(spec, anch))


def canvas(R): return Image.new('RGBA', (176, 17 + 18 * R + 1), (0, 0, 0, 0))


def back_plate(im, c, r, w=3):
    im.alpha_composite(make_plate(18 * w, 18, 'НАЗАД'), (7 + 18 * c, 17 + 18 * r))


# ------------------------------------------------------------------ цвета категорий
C_GOLD = (200, 130, 40); C_RED = (190, 60, 90); C_GREEN = (50, 125, 70); C_TEAL = (45, 130, 160)
C_ORANGE = (190, 105, 50); C_PURPLE = (125, 75, 185); C_BLUE = (65, 105, 190); C_PINK = (190, 80, 140)
C_SLATE = (85, 95, 140); C_BROWN = (140, 95, 55)

# ================================================================== /menu
def do_main_menu():
    rel = 'main/menu'; head, anch = read_menu(rel); R = 6; im = canvas(R)
    rows = [
        [('donate_tile', 'ДОНАТ', 'РАНГИ', C_GOLD, I_gem()), ('kits_tile', 'НАБОРЫ', '/KIT', C_PURPLE, I_shulker(PURPLE)), ('shop_tile', 'МАГАЗИН', 'ТОВАРЫ', C_GREEN, I_emerald())],
        [('warps_tile', 'ВАРПЫ', 'ТОЧКИ', C_TEAL, I_pearl()), ('clans', 'КЛАНЫ', 'ВОЙНЫ', C_BLUE, I_shield()), ('ah', 'АУКЦИОН', 'ТОРГИ', C_ORANGE, I_gavel())],
        [('quests', 'ЗАДАНИЯ', 'НАГРАДЫ', C_BROWN, I_scroll()), ('events', 'ИВЕНТЫ', 'СОБЫТИЯ', C_SLATE, I_beacon()), ('duels', 'ДУЭЛИ', '1 НА 1', C_RED, I_swords())],
        [('mine', 'ШАХТА', 'СВОЯ', (70, 110, 120), I_pick()), ('buyers', 'СКУПКА', 'РЕСУРСЫ', C_GOLD, I_coins()), ('lottery', 'ЛОТЕРЕЯ', 'В 18:00', C_GREEN, I_clover())],
        [('crafts', 'КРАФТЫ', 'РЕЦЕПТЫ', C_BROWN, I_craft()), ('salary', 'ЗАРПЛАТА', 'РАЗ В 6Ч', (160, 105, 60), I_pouch()), ('rtp', 'ТЕЛЕПОРТ', 'РАНДОМ', C_TEAL, I_compass())],
        [('free', 'ДОНАТ', 'БЕСПЛ.', C_PINK, I_gift(PINK)), ('titles', 'СТИЛЬ', 'НИКА', C_SLATE, I_tag()), ('help', 'ПОМОЩЬ', 'ГАЙД', C_BLUE, I_help())],
    ]
    spec = []
    for r, row in enumerate(rows):
        for c3, (key, name, hint, col, ico) in enumerate(row):
            strip(im, c3 * 3, r, 3, name, hint, col, ico, seed=r * 3 + c3)
            spec.append((key, cells(c3 * 3, r, 3)))
    save_menu(rel, R, im, head, spec, anch)
    return im, spec


# ================================================================== /kit
KITS = {  # ключ: (название (| — перенос), цвет плитки, иконка)
    'item-3': ('СТРАННИК', (120, 125, 140), lambda: I_shulker(WHITE)),
    'item-4': ('ХРАНИ|ТЕЛЬ', (50, 115, 70), lambda: I_shulker((70, 170, 90))),
    'item-5': ('ИСКАТЕЛЬ', (90, 130, 45), lambda: I_shulker(LIME)),
    'item-6': ('ПРОВИ|ДЕЦ', (40, 125, 140), lambda: I_shulker(CYAN)),
    'item-14': ('АРХОНТ', (170, 95, 40), lambda: I_shulker(ORANGE)),
    'item-7': ('АСТРАЛ', (110, 65, 165), lambda: I_shulker(PURPLE)),
    'item-10': ('ТИТАН', (160, 125, 35), lambda: I_shulker((235, 200, 60))),
    'item-11': ('ГЕРЦОГ', (50, 85, 175), lambda: I_shulker(BLUE)),
    'item-12': ('КНЯЗЬ', (175, 75, 125), lambda: I_shulker(PINK)),
    'item-13': ('ИМПЕ|РАТОР', (160, 45, 50), lambda: I_shulker(RED)),
    'item-15': ('СПОНСОР', (95, 60, 150), lambda: I_shulker((175, 120, 235))),
    'item-16': ('ВИНТЕР', (45, 115, 165), lambda: I_shulker((110, 190, 240))),
    'item-1': ('ДИАБЛО', (110, 25, 30), lambda: I_shulker((170, 30, 30))),
    'item-18': ('RABBIT', (115, 115, 125), lambda: I_shulker(WHITE)),
    'item-9': ('ПЛЮС ПРО', (125, 70, 165), lambda: I_apple((175, 90, 230))),
}
SHORT = {  # 2 слота: (имя, цвет, иконка)
    'item-2': ('СТАРТ', (110, 110, 120), lambda: I_shulker((160, 160, 170))),
    'item-17': ('ПВП', (165, 50, 55), lambda: I_sword()),
    'item-8': ('ПЛЮС', (170, 130, 35), lambda: I_apple(GOLD)),
}
KIT_ORDER = ['item-3', 'item-4', 'item-5', 'item-6', 'item-14', 'item-7',
             'item-10', 'item-11', 'item-12', 'item-13', 'item-15', 'item-16',
             'item-1', 'item-18', 'item-9']
KIT_ICONS = {
    'item-4': ('shield', 'pine'),
    'item-5': ('pick', 'pine'),
    'item-6': ('orb', 'teal'),
    'item-13': ('crown', 'red'),
    'item-16': ('frost', 'blue'),
}


def short_tile(im, c, r, name, col, icon, seed):
    x, y, W, H = box(c, r, 2, 1)
    im.alpha_composite(tile(W, H, col, seed=seed), (x, y))
    # иконка 16px на 2-слотовой плитке: сдвигаем и ужимаем подпись под ней нет — подпись справа
    put_icon(im, icon, x - 1, y, col)
    tw = T.tiny_w(name); assert tw <= W - 18, (name, tw)
    draw_tiny(im, name, x + 15 + (W - 17 - tw) // 2, y + 5)


def refresh_kit_icons(im):
    for seed, key in enumerate(KIT_ORDER):
        if key not in KIT_ICONS:
            continue
        row, column = divmod(seed, 3)
        x, y, width, height = box(column * 3, row, 3, 1)
        _, color, _ = KITS[key]
        # Restore the original tile beneath the shulker before placing the new art.
        original_tile = tile(width, height, color, seed=seed)
        patch = original_tile.crop((0, 0, 16, height))
        icon, board = KIT_ICONS[key]
        put_sprite(ImageDraw.Draw(patch), icon, 8, 14, BOARDS[board][0])
        im.paste(patch, (x, y))


def do_kits():
    rel = 'kits/main'; head, anch = read_menu(rel); R = 6; im = canvas(R)
    spec = []
    for k, key in enumerate(KIT_ORDER):
        r, c3 = divmod(k, 3); name, col, ico = KITS[key]
        strip(im, c3 * 3, r, 3, name, None, col, ico(), seed=k)
        spec.append((key, cells(c3 * 3, r, 3)))
    name, col, ico = SHORT['item-2']
    strip(im, 0, 5, 3, name, None, col, ico(), seed=40); spec.append(('item-2', cells(0, 5, 3)))
    for k, key in enumerate(['item-17', 'item-8']):
        name, col, ico = SHORT[key]
        short_tile(im, 3 + 2 * k, 5, name, col, ico(), 41 + k)
        spec.append((key, cells(3 + 2 * k, 5, 2)))
    back_plate(im, 7, 5, 2)
    spec.append(('back', cells(7, 5, 2)))
    refresh_kit_icons(im)
    # item-19 (информационная звезда) в раскладку не помещается: 18 наборов + «Назад» занимают все 54 слота
    save_menu(rel, R, im, head, spec, anch)
    return im, spec


# ================================================================== /free
TIERS = [(4, (110, 175, 55)), (8, (45, 140, 70)), (12, (40, 145, 160)), (16, (80, 150, 220)), (19, (135, 75, 200)), (21, (200, 150, 40)), (22, (170, 55, 150))]


def tier_col(n):
    for lim, col in TIERS:
        if n <= lim: return col


def do_free(rel):
    head, anch = read_menu(rel); R = 6; im = canvas(R)
    spec = []
    # инфо: 3 слота
    x, y, W, H = box(3, 0, 3, 1)
    im.alpha_composite(tile(W, H, (60, 105, 150), seed=5), (x, y))
    put_icon(im, I_clock(), x, y, (60, 105, 150))
    draw_tiny(im, 'ВРЕМЯ', x + 19, y + 3); draw_tiny(im, 'В ИГРЕ', x + 19, y + 9, (255, 214, 140))
    spec.append(('info', cells(3, 0, 3)))
    slots = {1: 10, 8: 19, 15: 28}
    n = 1
    for row_start in (10, 19, 28):
        for k in range(7):
            sl = row_start + k; c, r = sl % 9, sl // 9
            reward_tile(im, c, r, n, tier_col(n), 'star' if n in (20, 21) else 'gift')
            spec.append((f'r{n}', [sl])); n += 1
    strip(im, 0, 4, 3, 'КЛЮЧ', 'VISUALS', (95, 70, 190), I_key(), seed=91); spec.append(('visuals', cells(0, 4, 3)))
    strip(im, 3, 4, 3, 'НАГРАДА', '#22', (150, 45, 135), I_egg(), seed=92); spec.append(('r22', cells(3, 4, 3)))
    strip(im, 6, 4, 3, 'КАК ЭТО', 'РАБОТАЕТ', (140, 100, 55), I_book((140, 70, 60)), seed=93); spec.append(('how', cells(6, 4, 3)))
    back_plate(im, 3, 5, 3); spec.append(('back', cells(3, 5, 3)))
    save_menu(rel, R, im, head, spec, anch)
    return im, spec


# ================================================================== /donate
def do_donate_main():
    rel = 'donate/main'; head, anch = read_menu(rel); R = 5; im = canvas(R)
    x, y, W, H = box(1, 1, 7, 2)
    im.alpha_composite(tile(W, H, (165, 105, 30), seed=3), (x, y))
    draw_text7(im, 'ДОНАТНЫЕ', x + 8, y + 8); draw_text7(im, 'РАНГИ', x + 8, y + 18)
    for (ix, iy, f) in ((66, 12, I_gem(CYAN)), (80, 3, I_crown()), (96, 12, I_gem((235, 110, 200)))):
        put_icon(im, f, x + ix, y + iy, (165, 105, 30))
    px = im.load()
    for sx, sy in ((62, 6), (78, 24), (112, 8), (108, 26), (60, 24)): px[x + sx, y + sy] = CREAM + (255,)
    for xx in range(5, W - 4): px[x + xx, y + H - 4] = (120, 70, 20, 255)
    spec = [('groups', cells(1, 1, 7, 2))]
    back_plate(im, 3, 4, 3); spec.append(('back', cells(3, 4, 3)))
    save_menu(rel, R, im, head, spec, anch)
    return im, spec


RANKS = {  # ключ: (подпись, цвет акцента, иконка)
    'item-1': ('СТРАННИК', (97, 200, 120), lambda: I_compass()),
    'item-2': ('ХРАНИТ.', (85, 199, 217), lambda: I_shield((60, 170, 200))),
    'item-3': ('ИСКАТЕЛЬ', (170, 230, 100), lambda: I_spyglass()),
    'item-4': ('ПРОВИД.', (140, 150, 255), lambda: I_eye()),
    'item-5': ('АРХОНТ', (90, 160, 255), lambda: I_star((130, 190, 255))),
    'item-6': ('АСТРАЛ', (190, 130, 255), lambda: I_shard()),
    'item-7': ('ТИТАН', (255, 140, 90), lambda: I_anvil()),
    'item-8': ('ГЕРЦОГ', (215, 205, 175), lambda: I_ingot()),
    'item-9': ('КНЯЗЬ', (215, 140, 255), lambda: I_crown((200, 150, 255))),
    'item-10': ('SPONSOR', (215, 190, 255), lambda: I_shulker(PURPLE)),
    'item-11': ('ИМПЕРАТ.', (255, 170, 60), lambda: I_egg()),
    'item-12': ('WINTER', (90, 225, 255), lambda: I_snow()),
    'item-13': ('D.HELPER', (110, 230, 150), lambda: I_leaf()),
}


def do_donate_groups():
    rel = 'donate/groups'; head, anch = read_menu(rel); R = 6; im = canvas(R)
    s = open(f'{MENU}/_shared/items/donate.yml', encoding='utf-8').read()
    prices = {}
    for k in RANKS:
        i = s.index(f'donate-groups-{k}: &'); seg = s[i:i + 700]
        m = re.search(r'&#[0-9A-Fa-f]{6}(\d+) ₽', seg); prices[k] = m.group(1)
    spec = []
    for k, key in enumerate(RANKS):
        r, c3 = divmod(k, 3); name, acc, ico = RANKS[key]
        strip(im, c3 * 3, r, 3, name, prices[key] + ' ₽', shade(acc, 0.42), ico(), name_col=tuple(min(255, int(v * 1.05 + 25)) for v in acc), seed=k)
        spec.append((key, cells(c3 * 3, r, 3)))
    # КАК КУПИТЬ — в 15-й ячейке (ряд 4, справа)
    strip(im, 3, 4, 3, 'КАК', 'КУПИТЬ', (120, 85, 45), I_book((150, 80, 60)), seed=70); spec.append(('item-15', cells(3, 4, 3)))
    back_plate(im, 3, 5, 3); spec.append(('back', cells(3, 5, 3)))
    # item-14 (старая «НАЗАД») заменена умной плашкой: убираем из раскладки
    save_menu(rel, R, im, head, spec, anch)
    return im, spec


# ================================================================== shop:crown
CROWN = {
    'potions': ('ЗЕЛЬЯ', None, (150, 60, 200), lambda: I_flask(PINK)),
    'weapons': ('ОРУЖИЕ', None, (205, 65, 65), lambda: I_swords()),
    'armor': ('БРОНЯ', 'PVP', (70, 115, 195), lambda: I_chest_armor()),
    'rashodniki': ('РАСХОД', 'НИКИ', (70, 160, 95), lambda: I_apple()),
    'arrows': ('СТРЕЛЫ', None, (215, 135, 55), lambda: I_arrow()),
    'stormitems': ('КАСТОМ', 'ПРЕДМ.', (95, 95, 160), lambda: I_shard((110, 110, 235))),
    'spawners': ('СПАВ|НЕРЫ', None, (40, 135, 145), lambda: I_cage()),
    'furnaces': ('ВСЕ ДЛЯ', 'PVE', (165, 110, 60), lambda: I_furnace()),
    'balls': ('ШАРЫ', None, (225, 105, 165), lambda: I_ball()),
    'instruments': ('ИНСТРУМ.', None, (190, 160, 55), lambda: I_pick()),
    'enchbooks': ('КНИГИ', 'ЧАР', (120, 75, 195), lambda: I_book()),
    'premiumkits': ('ПРЕМИУМ', 'КИТЫ', (195, 55, 95), lambda: I_chest(PINK)),
}


def do_crown():
    rel = 'shop/crown'; head, anch = read_menu(rel); R = 6; im = canvas(R)
    spec = []
    banner(im, 0, 0, 9, 'СЕЗОННЫЕ ПРЕДМЕТЫ', (70, 160, 215), I_snow(), I_snow())
    spec.append(('season', cells(0, 0, 9)))
    for i, (key, (a, b, col, ico)) in enumerate(CROWN.items()):
        r, c3 = 1 + i // 3, i % 3
        strip(im, c3 * 3, r, 3, a, b, col, ico(), seed=i)
        spec.append((key, cells(c3 * 3, r, 3)))
    back_plate(im, 3, 5, 3); spec.append(('back', cells(3, 5, 3)))
    # season_g и *_g (невидимые копии) больше не нужны — один предмет на несколько слотов
    save_menu(rel, R, im, head, spec, anch)
    return im, spec


if __name__ == '__main__':
    if sys.argv[3:] == ['--kit-icons']:
        path = f'{TEX}/slots/kits/main.png'
        with Image.open(path) as source:
            kit_layer = source.convert('RGBA')
        refresh_kit_icons(kit_layer)
        kit_layer.save(path, optimize=True)
        sys.exit(0)
    todo = {'main/menu': do_main_menu, 'kits/main': do_kits, 'free/main': lambda: do_free('free/main'), 'free/second': lambda: do_free('free/second'),
            'donate/main': do_donate_main, 'donate/groups': do_donate_groups, 'shop/crown': do_crown}
    for k, f in todo.items():
        im, spec = f(); print('ok', k, 'items', len(spec))
