#!/usr/bin/env python3
"""StormRise: перерисовка всех меню (кроме shop:main) — рамки, заголовки, раскладка, кнопка «Назад», confirm.
python3 -I redesign.py <src menu dir> <out BMenu dir> <rp root> [--dry]"""
import sys, os, re, glob, json, shutil, itertools, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image
import pixfont as pf
import tinyfont as tf

SRC, OUT, RP = sys.argv[1], sys.argv[2], sys.argv[3]
DRY = '--dry' in sys.argv
ST = f'{RP}/assets/stormrise'; TEX = f'{ST}/textures/gui'
TITLES_FROM = '/tmp/menu_backup'          # исходные тексты заголовков

SKIP = {'shop/main', 'else/confirm'}
GALLERY = lambda ns, nm: f'{ns}/{nm}' != 'shop/crown'   # раскладку автора сохраняем везде, кроме карточек shop/crown
DROP_KEYS = {('shop/premium_kits', 'blackpane'), ('shop/furnace', 'item2')}
INFO_PAT = re.compile(r'-(info|information|how|balance)$')
INFO_EXPLICIT = {'enchants-main-item-5', 'enchants-main-item-20', 'enchants-main-item-23', 'enchants-armor-item-12', 'donate-groups-item-15'}
TITLE_OVERRIDE = {'shop/season': 'СЕВЕРНОЕ СИЯНИЕ', 'else/confirm': 'ПОДТВЕРЖДЕНИЕ'}

BANNER_MAX = 144
# ---------------- цвета ----------------
TEXT = (255, 241, 215, 255)
hdr0 = Image.open(f'{TEX}/shop/main/header.png').convert('RGBA')
SHADOW = hdr0.getpixel((56, 15))
ROWCOL = {y: hdr0.getpixel((8, y)) for y in range(21)}

def make_header(text, dest):
    w, pts = pf.text_bitmap(text)
    if w > BANNER_MAX: raise SystemExit(f'заголовок {text!r} {w}px > {BANNER_MAX}')
    im = hdr0.copy()
    for y in range(4, 17):
        for x in range(6, 152): im.putpixel((x, y), ROWCOL[y])
    ox = 6 + (146 - w) // 2; oy = 8
    for x, y in pts:
        if 0 <= oy + y + 1 < 21: im.putpixel((ox + x + 1, oy + y + 1), SHADOW)
    for x, y in pts: im.putpixel((ox + x, oy + y), TEXT)
    os.makedirs(os.path.dirname(dest), exist_ok=True); im.save(dest)

# ---------------- рамки ----------------
shop = Image.open(f'{TEX}/shop/main/frame.png').convert('RGBA')
def make_frame(rows):
    H = 41 + 18 * rows
    out = Image.new('RGBA', (shop.width, H), (0, 0, 0, 0))
    for y in range(H):
        ys = y if y < 41 else (126 + (y - (H - 5)) if y >= H - 5 else 60)
        for x in range(shop.width):
            src = (x, ys) if (y < 41 or x < 12 or x > 175) else (40, ys)
            out.putpixel((x, y), shop.getpixel(src))
    os.makedirs(f'{TEX}/common', exist_ok=True); out.save(f'{TEX}/common/frame_r{rows}.png')
    return H
FRAME_H = {}

# ---------------- ячейки и плашка «Назад» ----------------
def cell_px(dx, dy):
    if dx in (0, 17) or dy in (0, 17): return (136, 122, 120)
    if dx == 1 or dy == 1: return (162, 155, 153)
    if dx == 16 or dy == 16: return (234, 225, 207)
    return (200, 191, 184)
def draw_cell(im, c, r):
    x0, y0 = 7 + 18 * c, 17 + 18 * r
    for dy in range(18):
        for dx in range(18): im.putpixel((x0 + dx, y0 + dy), cell_px(dx, dy) + (255,))

def make_plate(label='НАЗАД', w=54, h=18):
    """плашка как у заголовка: тёмный баннер с кремовой рамкой, текст жирным шрифтом шопа"""
    pl = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    top = [hdr0.getpixel((20, y)) for y in range(0, 4)]
    mid = hdr0.getpixel((20, 10)); bot = [hdr0.getpixel((20, y)) for y in range(17, 21)]
    for y in range(h):
        for x in range(w):
            if y < 4: c = top[y]
            elif y >= h - 4: c = bot[y - (h - 4)]
            else: c = mid
            pl.putpixel((x, y), c)
    for x in range(w):  # боковые рамки
        for y in range(h):
            lx = x if x < 3 else (x - (w - 3) if x >= w - 3 else None)
            if lx is not None:
                src_x = lx if x < 3 else 155 + lx
                src_y = y if y < 4 else (17 + (y - (h - 4)) if y >= h - 4 else 10)
                pl.putpixel((x, y), hdr0.getpixel((src_x, src_y)))
    # стрелка + текст
    arrow = ['..#', '.##', '###', '.##', '..#']      # ◄ 3x5
    tw, pts = pf.text_bitmap(label)
    total = 3 + 4 + tw
    ox = (w - total) // 2; oy = 6
    shp = set()
    for yy, r in enumerate(arrow):
        for xx, c in enumerate(r):
            if c == '#': shp.add((ox + xx, oy + 1 + yy))
    for x, y in pts: shp.add((ox + 7 + x, oy + y))
    for x, y in shp:
        if 0 <= x + 1 < w and 0 <= y + 1 < h: pl.putpixel((x + 1, y + 1), SHADOW)
    for x, y in shp: pl.putpixel((x, y), TEXT)
    return pl

def space_codes(d):
    out = ''; neg = d < 0; d = abs(d)
    for i in range(10):
        if d & (1 << i): out += chr((0xF801 if neg else 0xF820) + i)
    return out

def build_title(fontname, layers):
    """layers: [(char, x_target, png_width)] в порядке отрисовки"""
    x = 8; s = ''
    for ch, tx, w in layers:
        s += space_codes(tx - x) + ch; x = tx + w + 1
    esc = ''.join('\\u%04X' % ord(c) for c in s)
    return f'"&f<font:stormrise:menu/{fontname}>{esc}</font>"'

def write_font(fontname, providers):
    path = f'{ST}/font/menu/{fontname}.json'
    j = json.load(open(path, encoding='utf-8'))
    sp = [p for p in j['providers'] if p['type'] == 'space'][0]
    j['providers'] = [sp] + providers
    json.dump(j, open(path, 'w', encoding='utf-8'), indent=2, ensure_ascii=True)

# ---------------- раскладка ----------------
def row_cols(cnt):
    if cnt % 2 == 1: s = 4 - cnt // 2; return list(range(s, s + cnt))
    if cnt <= 4: s = 4 - (cnt - 1); return [s + 2 * i for i in range(cnt)]
    s = 1; return list(range(s, s + cnt))
def best_rows(n, max_rows):
    best = None
    for r in range(max(1, -(-n // 7)), min(max_rows, -(-n // 7) + 1) + 1):
        for cs in itertools.product([1, 2, 3, 4, 5, 7], repeat=r):
            if sum(cs) != n: continue
            avg = n / r; cs = list(cs)
            sc = sum((c - avg) ** 2 for c in cs) + 1.5 * (r - -(-n // 7))
            pal = cs == cs[::-1] and (r < 3 or cs[0] <= max(cs))
            full = all(c == cs[0] for c in cs[:-1]) and cs[-1] <= cs[0]
            if pal and r >= 3 and not (cs[0] <= cs[len(cs) // 2] and cs[-1] <= cs[len(cs) // 2]): pal = False
            if not (pal or full): sc += 3
            elif full and not pal: sc += 0.5
            if best is None or sc < best[0]: best = (sc, cs)
    return best[1] if best else None

def expand(v):
    out = []
    for p in str(v).strip("'\"").split(','):
        p = p.strip()
        if '-' in p: a, b = p.split('-'); out += range(int(a), int(b) + 1)
        elif p: out.append(int(p))
    return out


# ---------------- /free: цветные ячейки наград ----------------
TIER = {'lime': (120, 200, 60), 'green': (50, 150, 70), 'cyan': (40, 160, 170), 'lblue': (90, 170, 235), 'purple': (150, 80, 210),
        'star': (240, 190, 60), 'egg': (190, 60, 170), 'key': (120, 90, 220)}
def tier_of(key):
    if key == 'visuals': return 'key'
    m = re.fullmatch(r'r(\d+)', key)
    if not m: return None
    n = int(m.group(1))
    return 'lime' if n <= 4 else 'green' if n <= 8 else 'cyan' if n <= 12 else 'lblue' if n <= 16 else 'purple' if n <= 19 else 'star' if n <= 21 else 'egg'
def shade(c, k): return tuple(max(0, min(255, int(v * k))) for v in c)
def draw_tier_cell(im, c, r, col):
    x0, y0 = 7 + 18 * c, 17 + 18 * r
    for dy in range(18):
        for dx in range(18):
            if dx in (0, 17) or dy in (0, 17): px = shade(col, 0.45)
            elif dx == 1 or dy == 1: px = shade(col, 1.25)
            elif dx == 16 or dy == 16: px = shade(col, 0.7)
            else: px = shade(col, 0.95 - 0.25 * (dy / 18))
            im.putpixel((x0 + dx, y0 + dy), px + (255,))
def style_free(im, groups):
    placed = {}
    for g in groups.values():
        for it in g:
            t = tier_of(it['key'])
            if t:
                for sl in expand(it['slot']): placed[sl] = t
    for sl, t in placed.items(): draw_tier_cell(im, sl % 9, sl // 9, TIER[t])

report = []
def process(rel):
    ns, nm = rel.split('/'); key = rel
    s = open(f'{SRC}/{rel}.yml', encoding='utf-8').read()
    size = int(re.search(r'^size: (\d+)', s, re.M).group(1))
    im = re.search(r'^items:\n', s, re.M)
    head, body = s[:im.end()], s[im.end():]
    chunks = re.split(r'(?m)^(?=  [^\s#][^:\n]*:\s*$)', body)
    chunks = [c for c in chunks if c.strip()]
    items = []
    for c in chunks:
        k = re.match(r'  ([^:\n]+):', c).group(1)
        anchor = re.search(r'<<: \*(\S+)', c); sl = re.search(r"^    slot: (.*)$", c, re.M)
        items.append(dict(key=k, text=c, anchor=anchor.group(1) if anchor else '', slot=sl.group(1) if sl else None))
    back = [i for i in items if i['key'] == 'back']
    rest = [i for i in items if i['key'] != 'back' and (key, i['key']) not in DROP_KEYS]
    gallery = GALLERY(ns, nm)
    plate_item = lambda slots: ("  back:\n    <<: *back-plate\n    slot: '%s'\n" % ','.join(map(str, slots)))
    # группируем по исходному слоту
    groups = collections.OrderedDict()
    for i in sorted(rest, key=lambda i: min(expand(i['slot']))):
        groups.setdefault(i['slot'], []).append(i)
    info_groups = [g for g in groups.values() if any(INFO_PAT.search(i['anchor']) or i['anchor'] in INFO_EXPLICIT for i in g)]
    main_groups = [g for g in groups.values() if g not in info_groups]
    cells = set(); newslot = {}
    if gallery:
        occ = set()
        for g in groups.values():
            for sl in expand(g[0]['slot']): occ.add(sl)
        R = size // 9
        row_free = lambda r_: not any(9 * r_ + c in occ for c in (3, 4, 5))
        plate_row = None
        if row_free(R - 1): plate_row = R - 1
        elif row_free(0): plate_row = 0
        elif R < 6: R += 1; plate_row = R - 1
        mode = 'plate' if plate_row is not None else 'oldback'
        for g in groups.values():
            for sl in expand(g[0]['slot']): cells.add(sl)
        new_size = R * 9
    else:
        n = len(main_groups)
        for r_ in (6,):
            pass
        # доступно рядов под контент: до 5 (последний — для «Назад»)
        cs = best_rows(n, 5) if n else ()
        r = len(cs); R = min(6, r + 2) if n else 3
        if r + 2 > 6: R = 6
        start = 1 if r + 2 <= 6 else 0
        if n == 0: start = 1
        it = iter(main_groups)
        for ri, cnt in enumerate(cs):
            for c in row_cols(cnt):
                g = next(it)
                sl = 9 * (start + ri) + c
                for i in g: newslot[id(i)] = str(sl)
                cells.add(sl)
        occ_info = [1, 7, 0, 8, 2, 6]
        for gi, g in enumerate(info_groups):
            sl = 9 * (R - 1) + occ_info[gi]
            for i in g: newslot[id(i)] = str(sl)
            cells.add(sl)
        mode = 'plate'; plate_row = R - 1; new_size = R * 9
    # собираем yml
    new_items = ''
    for g in groups.values():
        for i in g:
            t = i['text']
            if not gallery and id(i) in newslot:
                t = re.sub(r"(?m)^    slot: .*$", f"    slot: '{newslot[id(i)]}'" if False else f"    slot: {newslot[id(i)]}", t)
            new_items += t if t.endswith('\n') else t + '\n'
    if mode == 'plate':
        slots = [9 * plate_row + c for c in (3, 4, 5)]
        new_items += plate_item(slots)
    else:
        new_items += ''.join(i['text'] for i in back)
        for b in back:
            for sl in expand(b['slot']): cells.add(sl)
    # тексты заголовка
    t0 = re.search(r'^title: "(.*)"', open(f'{TITLES_FROM}/{rel}.yml', encoding='utf-8').read(), re.M).group(1)
    txt = re.sub(r'<font[^>]*>.*?</font>', '', t0); txt = re.sub(r'&#[0-9A-Fa-f]{6}|&.', '', txt).strip()
    txt = TITLE_OVERRIDE.get(rel, txt)
    fontname = rel
    # ресурспак
    if not DRY:
        make_header(txt, f'{TEX}/menu_header/{ns}/{nm}.png')
        sl_im = Image.new('RGBA', (176, 17 + 18 * R + 1), (0, 0, 0, 0))
        for sl in cells: draw_cell(sl_im, sl % 9, sl // 9)
        if rel in ('free/main', 'free/second'): style_free(sl_im, groups)
        if mode == 'plate':
            pl = make_plate(); sl_im.alpha_composite(pl, (7 + 18 * 3, 17 + 18 * plate_row))
        os.makedirs(f'{TEX}/slots/{ns}', exist_ok=True); sl_im.save(f'{TEX}/slots/{ns}/{nm}.png')
        fh = FRAME_H[R]
        write_font(fontname, [
            {'type': 'bitmap', 'file': f'stormrise:gui/common/frame_r{R}.png', 'ascent': 36, 'height': fh, 'chars': ['']},
            {'type': 'bitmap', 'file': f'stormrise:gui/slots/{ns}/{nm}.png', 'ascent': 13, 'height': sl_im.height, 'chars': ['']},
            {'type': 'bitmap', 'file': f'stormrise:gui/menu_header/{ns}/{nm}.png', 'ascent': 17, 'height': 21, 'chars': ['']}])
    title = build_title(fontname, [('', -5, 188), ('', 10, 158), ('', 0, 176)])
    head2 = re.sub(r'^title: .*$', 'title: ' + title.replace('\\', '\\\\') if False else 'title: ' + title, head, flags=re.M) if False else head
    head2 = re.sub(r'(?m)^title: .*$', lambda m: 'title: ' + title, head)
    head2 = re.sub(r'(?m)^size: \d+', f'size: {new_size}', head2)
    out_path = f'{OUT}/menu/{rel}.yml'
    if not DRY: open(out_path, 'w', encoding='utf-8').write(head2 + new_items)
    # ascii-превью
    g = ['.'] * new_size
    for sl in cells:
        if sl < new_size: g[sl] = '#'
    if mode == 'plate':
        for c in (3, 4, 5): g[9 * plate_row + c] = 'B'
    report.append((rel, len(rest), new_size, mode, txt, pf.text_bitmap(txt)[0], [''.join(g[r_ * 9:r_ * 9 + 9]) for r_ in range(R)]))


# ---------------- shop/crown: карточки категорий ----------------
CARDS = {  # ключ: (цвет, строки подписи)
 'potions': ((150, 60, 200), ['ЗЕЛЬЯ']), 'weapons': ((205, 65, 65), ['ОРУЖИЕ']), 'armor': ((70, 115, 195), ['БРОНЯ', 'PVP']),
 'rashodniki': ((70, 160, 95), ['РАСХОД', 'НИКИ']), 'arrows': ((215, 135, 55), ['СТРЕЛЫ']), 'stormitems': ((95, 95, 160), ['КАСТОМ', 'ПРЕДМ.']),
 'spawners': ((40, 135, 145), ['СПАВНЕРЫ']), 'furnaces': ((165, 110, 60), ['ВСЕ ДЛЯ', 'PVE']), 'balls': ((225, 105, 165), ['ШАРЫ']),
 'instruments': ((205, 175, 65), ['ИНСТРУМ.']), 'enchbooks': ((120, 75, 195), ['КНИГИ', 'ЧАР']), 'premiumkits': ((195, 55, 95), ['ПРЕМИУМ', 'КИТЫ'])}
ORDER = ['potions', 'weapons', 'armor', 'rashodniki', 'arrows', 'stormitems', 'spawners', 'furnaces', 'balls', 'instruments', 'enchbooks', 'premiumkits']
SHADOW2 = (35, 30, 45, 255)
def card_base(w, h, col):
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    for y in range(h):
        for x in range(w):
            if x in (0, w - 1) or y in (0, h - 1): px = shade(col, 0.35)
            elif x == 1 or y == 1: px = shade(col, 1.3)
            elif x == w - 2 or y == h - 2: px = shade(col, 0.65)
            else: px = shade(col, 1.08 - 0.3 * (y / h))
            im.putpixel((x, y), px + (255,))
    # зернистость как у плашек шопа
    import random
    rnd = random.Random(w * 31 + h + sum(col))
    for _ in range(w * h // 18):
        x, y = rnd.randrange(2, w - 2), rnd.randrange(2, h - 2)
        im.putpixel((x, y), shade(col, rnd.choice((1.18, 0.88))) + (255,))
    return im
def put_text(im, lines, x, y0, h, center_w=None):
    n = len(lines); total = 5 * n + (n - 1)
    y = y0 + (h - total) // 2
    for ln in lines:
        w, pts = tf.text(ln)
        ox = x if center_w is None else x + (center_w - w) // 2
        for px, py in pts: im.putpixel((ox + px + 1, y + py + 1), SHADOW2)
        for px, py in pts: im.putpixel((ox + px, y + py), TEXT)
        y += 6
def socket(im, x, y, col):
    for dy in range(18):
        for dx in range(18):
            if dx in (0, 17) or dy in (0, 17): px = shade(col, 0.3)
            elif dx == 1 or dy == 1: px = shade(col, 0.5)
            elif dx == 16 or dy == 16: px = shade(col, 1.35)
            else: px = shade(col, 0.62)
            im.putpixel((x + dx, y + dy), px + (255,))

def process_crown(rel='shop/crown'):
    ns, nm = rel.split('/')
    s = open(f'{SRC}/{rel}.yml', encoding='utf-8').read()
    im = re.search(r'^items:\n', s, re.M); head, body = s[:im.end()], s[im.end():]
    chunks = [c for c in re.split(r'(?m)^(?=  [^\s#][^:\n]*:\s*$)', body) if c.strip()]
    byk = {re.match(r'  ([^:\n]+):', c).group(1): c for c in chunks}
    assert set(ORDER + ['season']) <= set(byk), set(byk)
    R = 6; sl_im = Image.new('RGBA', (176, 17 + 18 * R + 1), (0, 0, 0, 0))
    out = ''
    def setslot(c, slot): return re.sub(r"(?m)^    slot: .*$", f"    slot: '{slot}'", c)
    def ghost(key, slots):
        c = setslot(byk[key], ','.join(map(str, slots)))
        c = re.sub(r'(?m)^  ([^:\n]+):\s*$', f'  {key}_g:', c, count=1)
        c = re.sub(r'(?m)^(    <<: \*\S+)$', r"\1\n    material: paper\n    model_data: 19000", c, count=1)
        c = re.sub(r'(?m)^    (amount|glow|enchantments?):.*$\n?', '', c)
        return c
    # баннер сезона: ряд 0
    ban = card_base(162, 18, (80, 175, 225))
    put_text(ban, ['СЕЗОННЫЕ'], 20, 0, 18); put_text(ban, ['ПРЕДМЕТЫ'], 162 - 20 - 36, 0, 18)
    socket(ban, 72, 0, (80, 175, 225))
    for fx in (6, 12, 148, 154):    # снежинки
        for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)): ban.putpixel((fx + dx, 9 + dy), (235, 248, 255, 255))
    sl_im.alpha_composite(ban, (7, 17))
    out += setslot(byk['season'], 4)
    out += ghost('season', [0, 1, 2, 3, 5, 6, 7, 8])
    labels = {}
    for i, key in enumerate(ORDER):
        r, c = 1 + i // 3, i % 3; base = 9 * r + 3 * c
        col, lines = CARDS[key]
        card = card_base(54, 18, col); socket(card, 0, 0, col)
        w = max(tf.text(l)[0] for l in lines); assert w <= 34, (key, w)
        put_text(card, lines, 19, 0, 18, center_w=34)
        sl_im.alpha_composite(card, (7 + 18 * 3 * c, 17 + 18 * r))
        out += setslot(byk[key], base) + ghost(key, [base + 1, base + 2])
    pl = make_plate(); sl_im.alpha_composite(pl, (7 + 54, 17 + 18 * 5))
    out += "  back:\n    <<: *back-plate\n    slot: '48,49,50'\n"
    head2 = re.sub(r'(?m)^size: \d+', 'size: 54', head)
    title = build_title(rel, [('\ue000', -5, 188), ('\ue002', 10, 158), ('\ue001', 0, 176)])
    head2 = re.sub(r'(?m)^title: .*$', lambda m: 'title: ' + title, head2)
    t0 = re.search(r'^title: "(.*)"', open(f'{TITLES_FROM}/{rel}.yml', encoding='utf-8').read(), re.M).group(1)
    txt = re.sub(r'&#[0-9A-Fa-f]{6}|&.', '', re.sub(r'<font[^>]*>.*?</font>', '', t0)).strip()
    if not DRY:
        make_header(txt, f'{TEX}/menu_header/{ns}/{nm}.png')
        os.makedirs(f'{TEX}/slots/{ns}', exist_ok=True); sl_im.save(f'{TEX}/slots/{ns}/{nm}.png')
        write_font(rel, [
            {'type': 'bitmap', 'file': 'stormrise:gui/common/frame_r6.png', 'ascent': 36, 'height': FRAME_H[6], 'chars': ['\ue000']},
            {'type': 'bitmap', 'file': f'stormrise:gui/slots/{ns}/{nm}.png', 'ascent': 13, 'height': sl_im.height, 'chars': ['\ue001']},
            {'type': 'bitmap', 'file': f'stormrise:gui/menu_header/{ns}/{nm}.png', 'ascent': 17, 'height': 21, 'chars': ['\ue002']}])
        open(f'{OUT}/menu/{rel}.yml', 'w', encoding='utf-8').write(head2 + out)

if not DRY:
    for R in (3, 4, 5, 6): FRAME_H[R] = make_frame(R)
else:
    FRAME_H = {R: 41 + 18 * R for R in (3, 4, 5, 6)}
os.makedirs(f'{OUT}/menu', exist_ok=True)
for f in sorted(glob.glob(f'{SRC}/*/*.yml')):
    rel = os.path.relpath(f, SRC)[:-4]
    if rel.startswith(('_shared/', 'debug/', 'bauc/')) or rel in SKIP: continue
    if rel == 'shop/crown': process_crown(rel); continue
    process(rel)
json.dump(report, open('/tmp/redesign_report.json', 'w'), ensure_ascii=False)
for r in report:
    print(r[0], 'items', r[1], 'size', r[2], r[3], repr(r[4]), r[5]); print('\n'.join('   ' + x for x in r[6]))

# ============ confirm ============
if not DRY:
    rel = 'else/confirm'
    make_header(TITLE_OVERRIDE[rel], f'{TEX}/menu_header/else/confirm.png')
    cim = Image.new('RGBA', (176, 17 + 18 * 3 + 1), (0, 0, 0, 0)); draw_cell(cim, 4, 1)
    cim.save(f'{TEX}/slots/else/confirm.png') if os.path.isdir(f'{TEX}/slots/else') else (os.makedirs(f'{TEX}/slots/else'), cim.save(f'{TEX}/slots/else/confirm.png'))
    write_font('else/confirm', [
        {'type': 'bitmap', 'file': 'stormrise:gui/common/frame_r3.png', 'ascent': 36, 'height': FRAME_H[3], 'chars': ['']},
        {'type': 'bitmap', 'file': 'stormrise:gui/menu_header/else/confirm.png', 'ascent': 17, 'height': 21, 'chars': ['']},
        {'type': 'bitmap', 'file': 'stormrise:gui/slots/else/confirm.png', 'ascent': 13, 'height': cim.height, 'chars': ['']},
        {'type': 'bitmap', 'file': 'stormrise:gui/else/confirm/plate_yes.png', 'ascent': -8, 'height': 46, 'chars': ['']},
        {'type': 'bitmap', 'file': 'stormrise:gui/else/confirm/plate_no.png', 'ascent': -8, 'height': 46, 'chars': ['']}])
    import confirm_menu
    confirm_menu.draw()    # плитки «Да» / «Нет»
    t = build_title('else/confirm', [('', -5, 188), ('', 10, 158), ('', 7, 72), ('', 99, 72), ('', 0, 98)])
    p = f'{OUT}/menu/else/confirm.yml'
    c = open(p, encoding='utf-8').read()
    c = re.sub(r'(?m)^title: .*$', lambda m: 'title: ' + t, c)
    c = c.replace('# Слот 13 — сам покупаемый товар: кладётся командами buy-open (layer 0 set -me 13)', '# Слот 13 — сам покупаемый товар: кладётся командами buy-open (layer 2 set -me 13)')
    open(p, 'w', encoding='utf-8').write(c)
    # общие якоря
    p = f'{OUT}/menu/_shared/common.yml'
    c = open(p, encoding='utf-8').read()
    c = c.replace("layer: '0 set -me 13'", "layer: '2 set -me 13'")
    plate = '''  # Кнопка «Назад» в виде плашки (рисуется в ресурспаке, занимает 3 слота; предмет невидимый — model_data 19000).
  back-plate: &back-plate
    material: paper
    model_data: 19000
    name: '&#FF9A3C[✦] &#FFC93CНазад'
    lore:
      - ''
      - '&#FFC93C↪ Нажмите&#FAF0E6, чтобы вернуться'
    on_click:
      - sound: ui.button.click
      - back_or_close: ''
'''
    assert '\ncommon-items:\n' in c
    c = c.replace('\ncommon-items:\n', '\ncommon-items:\n' + plate, 1)
    open(p, 'w', encoding='utf-8').write(c)
