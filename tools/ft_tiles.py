#!/usr/bin/env python3
"""Плитки меню StormRise в «плиточном» стиле (крупные плитки с чёрным контуром, фаской,
дизер-градиентом, крупными белыми заглавными буквами и обведёнными иконками).
Цвета — наши BOARDS / MATERIALS из redraw_stormrise_menus.

Конфиги BMenu не нужны: расположение плиток берётся из текущих текстур слоёв
(каждая плитка опознаётся по тому, что старый отрисовщик даёт пиксель-в-пиксель тот же кусок),
затем плитка перерисовывается на том же месте. Всё вне плиток (плашка «Назад» и т.п.) не трогается.

python3 -I ft_tiles.py            # перерисовать все меню из redraw_stormrise_menus
python3 -I ft_tiles.py --check    # только найти плитки, ничего не сохранять
"""
import sys, os, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw
import redraw_stormrise_menus as R

GUI = R.GUI
K = (21, 17, 29)                       # почти чёрный контур
WHITE = (255, 251, 242)


def hx(c):
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) if isinstance(c, str) else tuple(c[:3])


def mix(a, b, t):
    a, b = hx(a), hx(b)
    return tuple(round(a[i] * (1 - t) + b[i] * t) for i in range(3))


# ------------------------------------------------------------------ шрифт 7px заглавными
CAPS = {
    'А': '.##.|#..#|#..#|####|#..#|#..#|#..#', 'Б': '####|#...|#...|###.|#..#|#..#|###.',
    'В': '###.|#..#|#..#|###.|#..#|#..#|###.', 'Г': '####|#...|#...|#...|#...|#...|#...',
    'Д': '.###.|.#.#.|.#.#.|.#.#.|.#.#.|#####|#...#', 'Е': '####|#...|#...|###.|#...|#...|####',
    'Ж': '#.#.#|#.#.#|#.#.#|.###.|#.#.#|#.#.#|#.#.#', 'З': '###.|...#|...#|.##.|...#|...#|###.',
    'И': '#..#|#..#|#..#|#.##|##.#|#..#|#..#', 'Й': '.##.|....|#..#|#.##|##.#|#..#|#..#',
    'К': '#..#|#..#|#.#.|##..|#.#.|#..#|#..#', 'Л': '.###|.#.#|.#.#|.#.#|.#.#|.#.#|##.#',
    'М': '#...#|##.##|#.#.#|#...#|#...#|#...#|#...#', 'Н': '#..#|#..#|#..#|####|#..#|#..#|#..#',
    'О': '.##.|#..#|#..#|#..#|#..#|#..#|.##.', 'П': '####|#..#|#..#|#..#|#..#|#..#|#..#',
    'Р': '###.|#..#|#..#|###.|#...|#...|#...', 'С': '.###|#...|#...|#...|#...|#...|.###',
    'Т': '#####|..#..|..#..|..#..|..#..|..#..|..#..', 'У': '#..#|#..#|#..#|.###|...#|...#|###.',
    'Ф': '.###.|#.#.#|#.#.#|#.#.#|.###.|..#..|..#..', 'Х': '#..#|#..#|.##.|.##.|.##.|#..#|#..#',
    'Ц': '#..#.|#..#.|#..#.|#..#.|#..#.|#####|....#', 'Ч': '#..#|#..#|#..#|.###|...#|...#|...#',
    'Ш': '#.#.#|#.#.#|#.#.#|#.#.#|#.#.#|#.#.#|#####', 'Щ': '#.#.#.|#.#.#.|#.#.#.|#.#.#.|#.#.#.|######|.....#',
    'Ъ': '##..|.#..|.#..|.##.|.#.#|.#.#|.##.', 'Ы': '#...#|#...#|#...#|##..#|#.#.#|#.#.#|##..#',
    'Ь': '#...|#...|#...|###.|#..#|#..#|###.', 'Э': '###.|...#|...#|.###|...#|...#|###.',
    'Ю': '#..##.|#.#..#|#.#..#|###..#|#.#..#|#.#..#|#..##.', 'Я': '.###|#..#|#..#|.###|.#.#|#..#|#..#',
    'R': '###.|#..#|#..#|###.|#.#.|#..#|#..#', 'I': '###|.#.|.#.|.#.|.#.|.#.|###',
    '0': '.##.|#..#|#.##|##.#|#..#|#..#|.##.', '1': '.#.|##.|.#.|.#.|.#.|.#.|###',
    '2': '###.|...#|...#|.##.|#...|#...|####', '3': '###.|...#|...#|.##.|...#|...#|###.',
    '4': '#..#|#..#|#..#|####|...#|...#|...#', '5': '####|#...|#...|###.|...#|...#|###.',
    '6': '.##.|#...|#...|###.|#..#|#..#|.##.', '7': '####|...#|...#|..#.|.#..|.#..|.#..',
    '8': '.##.|#..#|#..#|.##.|#..#|#..#|.##.', '9': '.##.|#..#|#..#|.###|...#|...#|.##.',
    '.': '.|.|.|.|.|.|#', '-': '...|...|...|###|...|...|...', '+': '...|.#.|.#.|###|.#.|.#.|...',
}
LAT = {'A': 'А', 'B': 'В', 'C': 'С', 'E': 'Е', 'H': 'Н', 'K': 'К', 'M': 'М', 'O': 'О', 'P': 'Р', 'T': 'Т', 'X': 'Х', 'Ё': 'Е'}


def caps_bitmap(label, tracking=1):
    pts, w = [], 0
    for ch in label.upper():
        if ch == ' ':
            w += 3
            continue
        ch = LAT.get(ch, ch)
        if ch not in CAPS:
            return None, None
        rows = CAPS[ch].split('|')
        pts += [(w + x, y) for y, r in enumerate(rows) for x, c in enumerate(r) if c == '#']
        w += len(rows[0]) + tracking
    return w - tracking, pts


def caption(draw, x, y, width, label, board, center=False):
    """Крупные заглавные с тенью вниз-вправо; если не влезает — старый строчный шрифт."""
    for tr in (1, 0):
        tw, pts = caps_bitmap(label, tr)
        if tw is not None and tw <= width:
            break
    else:
        tw = None
    if tw is None or tw > width:
        tw, pts = R.letters(label, R.TYPE)
        if tw > width:
            tw, pts = R.letters(label, R.NARROW_TYPE)
        y += 1
    left = x + ((width - tw) // 2 if center else 0)
    ink = {(left + a, y + b) for a, b in pts}
    sh = mix(R.BOARDS[board][0], K, 0.35)
    shadow = ({(a + 1, b + 1) for a, b in ink} | {(a, b + 1) for a, b in ink}) - ink
    draw.point(list(shadow), sh)
    draw.point(list(ink), WHITE)
    return left, tw


def text_width(label, width=999):
    for tr in (1, 0):
        tw, _ = caps_bitmap(label, tr)
        if tw is not None and tw <= width:
            return tw
    tw, _ = R.letters(label, R.TYPE)
    return tw


# ------------------------------------------------------------------ лицо плитки
def face(img, x, y, w, h, board, seed=''):
    outline, shadow, local, mid, light, rim = R.BOARDS[board]
    px = img.load()
    r, b = x + w - 1, y + h - 1
    for yy in range(y, b + 1):
        for xx in range(x, r + 1):
            px[xx, yy] = K + (255,)
    # вертикальный градиент mid → local → shadow c шахматным дизером на стыках
    ramp = [hx(mid), hx(local), hx(shadow)]
    inner = h - 3                                        # без канта сверху и тёмной полосы снизу
    for row in range(inner):
        t = row / max(1, inner - 1) * (len(ramp) - 1)
        i = min(int(t), len(ramp) - 2)
        f = t - i
        for xx in range(x + 1, r):
            if f < 0.35:
                c = ramp[i]
            elif f > 0.65:
                c = ramp[i + 1]
            else:
                c = ramp[i] if (xx + row) % 2 else ramp[i + 1]
            px[xx, y + 2 + row] = c + (255,)
    # силуэты на фоне — пара тёмных прямоугольников снизу (как «задник» сцены)
    hsh = hashlib.md5((seed + board).encode()).digest()
    sil = mix(local, shadow, 0.55)
    n = 2 if w >= 40 else 1
    for k in range(n):
        bw = max(4, min(w // 3, 6 + hsh[k] % 10))
        bh = max(2, min(h // 2, 3 + hsh[k + 4] % max(1, h // 3)))
        bx = x + 2 + (hsh[k + 8] * 7 + k * w // 2) % max(1, w - bw - 3)
        for yy in range(b - 1 - bh, b - 1):
            for xx in range(bx, bx + bw):
                if (xx, yy) != (bx, b - 1 - bh) and (xx, yy) != (bx + bw - 1, b - 1 - bh):
                    px[xx, yy] = sil + (255,)
    # кант: светлая строка сверху, светлый край слева сверху, тёмная полоса снизу
    for xx in range(x + 1, r):
        px[xx, y + 1] = hx(rim if (xx - x) < w * 0.6 else light) + (255,)
    for yy in range(y + 2, y + 2 + max(2, h // 3)):
        px[x + 1, yy] = hx(light) + (255,)
    dark = mix(shadow, K, 0.45)
    for xx in range(x + 1, r):
        px[xx, b - 1] = dark + (255,)
    # отбрасываемая тень под плиткой (в зазоре 2px между слотами)
    if b + 1 < img.height:
        for xx in range(x + 1, r + 1):
            if px[xx, b + 1][3] == 0:
                px[xx, b + 1] = K + (150,)


# ------------------------------------------------------------------ обведённые иконки
def outlined(layer):
    """Чёрная обводка 1px вокруг непрозрачного силуэта (как у предметов на их плитках)."""
    a = layer.load()
    W, H = layer.size
    solid = {(x, y) for y in range(H) for x in range(W) if a[x, y][3] > 0}
    ring = set()
    for x, y in solid:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = (x + dx, y + dy)
            if q not in solid and 0 <= q[0] < W and 0 <= q[1] < H:
                ring.add(q)
    for q in ring:
        a[q] = K + (255,)
    return layer


def sprite_layer(img, fn):
    lay = Image.new('RGBA', img.size)
    fn(ImageDraw.Draw(lay))
    # убираем «полки»-тени старого put_sprite (однопиксельные линии под предметом) — оставляем как есть,
    # они перекрасятся обводкой и читаются как подставка
    return outlined(lay)


def put_icon(img, name, cx, floor, maxx):
    lay = sprite_layer(img, lambda d: R.put_sprite(d, name, cx, floor, (0, 0, 0, 0)))
    # предмет не должен выйти правее x=maxx (ширина глифа шрифта считается по правому пикселю)
    a = lay.load()
    for y in range(lay.height):
        for x in range(maxx + 1, lay.width):
            a[x, y] = (0, 0, 0, 0)
    img.alpha_composite(lay)


# ------------------------------------------------------------------ плитки
def card(img, x, y, width, label, icon, board, kit=False):
    draw = ImageDraw.Draw(img)
    face(img, x, y, width, 16, board, label)
    right = x + width - 1
    if icon == 'frost':
        put_icon(img, 'frost', x + 13, y + 16, right)
        put_icon(img, 'crown', right - 14, y + 16, right)
        caption(draw, x + 26, y + 4, width - 52, label, board, center=True)
        return
    # иконка прижата к левому краю и «вылезает» за контур вниз, как у предметов на их плитках
    icon_cx = x + 6
    put_icon(img, icon, icon_cx, y + 16, right)
    tl = x + 12
    avail = right - tl - 1
    caption(draw, tl, y + 4, avail, label, board, center=True)


def home_card(img, x, y, width, height, label, icon, board):
    draw = ImageDraw.Draw(img)
    face(img, x, y, width, height, board, label)
    right = x + width - 1
    if height == 52:
        caption(draw, x + 3, y + 5, width - 6, label, board, center=True)
        lay = Image.new('RGBA', img.size)
        d = ImageDraw.Draw(lay)
        if icon == 'emerald':
            R.storefront(d, x + (width - 44) // 2, y + 22)
        else:
            R.kit_chest(d, x + (width - 44) // 2, y + 22)
        # убираем нарисованную старым кодом «тень-пол» под объектом (2px полоса цветом доски)
        a = lay.load()
        for yy in range(y + 50, y + 53):
            for xx in range(x, x + width):
                if 0 <= yy < lay.height:
                    a[xx, yy] = (0, 0, 0, 0)
        outlined(lay)
        a = lay.load()
        for yy in range(lay.height):
            for xx in range(right + 1, lay.width):
                a[xx, yy] = (0, 0, 0, 0)
        img.alpha_composite(lay)
    else:
        tw = text_width(label, width - 22)
        gx = x + ((width - tw - 16) // 2 if width > 90 else 10)
        put_icon(img, icon, gx + 6, y + 16, right)
        caption(draw, gx + 16, y + 4, tw, label, board)


# ------------------------------------------------------------------ поиск плиток в старой текстуре
def find_cards(old, cards, mode, loose=False):
    """mode: 'home' | 'card' | 'kit'. Возвращает {key: (x, y, w, h)}."""
    px = old.load()
    outlines = {hx(v[0]): k for k, v in R.BOARDS.items()}
    found = {}
    for r0 in range(6):
        for c0 in range(9):
            for hc in range(1, 7 - r0):
                for wc in range(1, 10 - c0):
                    x, y = 8 + 18 * c0, 18 + 18 * r0
                    w, h = 18 * wc - 2, 18 * hc - 2
                    if x + w > old.width or y + h > old.height:
                        continue
                    c = px[x, y]
                    if c[3] == 0 or hx(c) not in outlines:
                        continue
                    board = outlines[hx(c)]
                    per = [(i, y) for i in range(x, x + w)] + [(i, y + h - 1) for i in range(x, x + w)] + \
                          [(x, j) for j in range(y, y + h)] + [(x + w - 1, j) for j in range(y, y + h)]
                    if any(hx(px[p]) != hx(c) or px[p][3] == 0 for p in per):
                        continue
                    crop = old.crop((x, y, x + w, y + h)).tobytes()
                    for key, (label, icon, b) in cards.items():
                        if key in found:
                            continue
                        if b != board and not loose:
                            continue
                        b = board
                        t = Image.new('RGBA', old.size)
                        d = ImageDraw.Draw(t)
                        if mode == 'home':
                            R.home_card(d, x, y, w, h, label, icon, b)
                        elif mode == 'kit':
                            if h != 16: continue
                            R.kit_card(d, x, y, w, label, icon, b)
                        else:
                            if h != 16: continue
                            R.card(d, x, y, w, label, icon, b)
                        if t.crop((x, y, x + w, y + h)).tobytes() == crop:
                            found[key] = (x, y, w, h)
                            break
    return found


JOBS = [
    ('main/front', R.HOME, 'home'),
    ('main/all_sections', R.SECTIONS, 'card'),
    ('main/menu', R.MAIN, 'card'),
    ('kits/main', R.KITS, 'kit'),
    ('shop/crown', R.CROWN, 'card'),
]


def redraw(rel, cards, mode, save=True):
    path = GUI / 'slots' / f'{rel}.png'
    old = Image.open(path).convert('RGBA')
    found = find_cards(old, cards, mode)
    if set(cards) - set(found):                       # плитка могла быть нарисована другим цветом доски
        rest = {k: v for k, v in cards.items() if k not in found}
        extra = find_cards(old, rest, mode, loose=True)
        found.update(extra)
    missing = set(cards) - set(found)
    new = old.copy()
    a = new.load()
    # стираем старые плитки вместе с 1px вокруг (там будет тень/вылет иконки)
    for (x, y, w, h) in found.values():
        for yy in range(y, min(new.height, y + h + 1)):
            for xx in range(x, x + w):
                a[xx, yy] = (0, 0, 0, 0)
    for key, (x, y, w, h) in sorted(found.items(), key=lambda kv: (kv[1][1], kv[1][0])):
        label, icon, board = cards[key]
        if mode == 'home':
            home_card(new, x, y, w, h, label, icon, board)
        else:
            card(new, x, y, w, label, icon, board, kit=(mode == 'kit'))
    ob, nb = old.getbbox(), new.getbbox()
    assert ob[2] == nb[2], (rel, 'правый край глифа сдвинулся', ob, nb)
    if save:
        new.save(path, optimize=True)
    return found, missing


if __name__ == '__main__':
    check = '--check' in sys.argv
    only = [a for a in sys.argv[1:] if not a.startswith('--')]
    for rel, cards, mode in JOBS:
        if only and rel not in only:
            continue
        found, missing = redraw(rel, cards, mode, save=not check)
        print(f'{rel}: плиток {len(found)}/{len(cards)}' + (f'  не найдены: {sorted(missing)}' if missing else ''))
