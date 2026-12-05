"""Набор для рисования плиток меню в стиле shop:main (Pillow).

Единый стиль: тёмная обводка (32,24,39), светлый кант слева/сверху, тёмный справа/снизу,
вертикальный градиент, зернистость, кремовый текст с тенью.
Иконки строятся из «форм» (маски пикселей) с автоматическим затенением — см. Ico и icons.
"""
import os, sys, random
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tinyfont as _tf
import pixfont as _pf

OUT = (32, 24, 39)
CREAM = (255, 244, 225)
TEXT = (255, 241, 215)
SHADOW = (35, 30, 45)


def shade(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c)


def mix(a, b, t):
    return tuple(int(a[i] * (1 - t) + b[i] * t) for i in range(3))


# ---------------------------------------------------------------- шрифты
TINY = dict(_tf.T)
TINY.update({
    # цифры 3x5
    '0': ['###', '#.#', '#.#', '#.#', '###'], '1': ['.#.', '##.', '.#.', '.#.', '###'],
    '2': ['##.', '..#', '.#.', '#..', '###'], '3': ['##.', '..#', '.#.', '..#', '##.'],
    '4': ['#.#', '#.#', '###', '..#', '..#'], '5': ['###', '#..', '##.', '..#', '##.'],
    '6': ['.##', '#..', '###', '#.#', '###'], '7': ['###', '..#', '.#.', '.#.', '.#.'],
    '8': ['###', '#.#', '###', '#.#', '###'], '9': ['###', '#.#', '###', '..#', '##.'],
    ':': ['.', '#', '.', '#', '.'], '#': ['#.#', '###', '#.#', '###', '#.#'], '₽': ['##.', '#.#', '##.', '###', '#..'],
    '?': ['##.', '..#', '.#.', '...', '.#.'], '!': ['#', '#', '#', '.', '#'], '/': ['..#', '..#', '.#.', '#..', '#..'],
    ',': ['.', '.', '.', '#', '#'], '+': ['...', '.#.', '###', '.#.', '...'], ' ': ['..'],
    # латиница 3x5 (где не совпадает с кириллицей)
    'A': ['.#.', '#.#', '###', '#.#', '#.#'], 'B': ['##.', '#.#', '##.', '#.#', '##.'], 'C': ['.##', '#..', '#..', '#..', '.##'],
    'D': ['##.', '#.#', '#.#', '#.#', '##.'], 'F': ['###', '#..', '##.', '#..', '#..'], 'G': ['.##', '#..', '#.#', '#.#', '.##'],
    'H': ['#.#', '#.#', '###', '#.#', '#.#'], 'I': ['###', '.#.', '.#.', '.#.', '###'], 'J': ['..#', '..#', '..#', '#.#', '.#.'],
    'K': ['#.#', '#.#', '##.', '#.#', '#.#'], 'L': ['#..', '#..', '#..', '#..', '###'], 'M': ['#...#', '##.##', '#.#.#', '#...#', '#...#'],
    'N': ['#..#', '##.#', '#.##', '#..#', '#..#'], 'O': ['.#.', '#.#', '#.#', '#.#', '.#.'], 'Q': ['.#.', '#.#', '#.#', '##.', '.##'],
    'R': ['##.', '#.#', '##.', '#.#', '#.#'], 'S': ['.##', '#..', '.#.', '..#', '##.'], 'T': ['###', '.#.', '.#.', '.#.', '.#.'],
    'U': ['#.#', '#.#', '#.#', '#.#', '###'], 'W': ['#...#', '#...#', '#.#.#', '##.##', '#...#'], 'X': ['#.#', '#.#', '.#.', '#.#', '#.#'],
    'Y': ['#.#', '#.#', '.#.', '.#.', '.#.'], 'Z': ['###', '..#', '.#.', '#..', '###'],
    'Щ': ['#.#.#', '#.#.#', '#.#.#', '#####', '....#'], 'Ъ': ['##..', '.#..', '.##.', '.#.#', '.##.'], 'Ю': ['#.##', '#.#.#', '###.#', '#.#.#', '#.##'],
    'Й': ['#..#', '#.##', '##.#', '#..#', '#..#'], 'Ё': ['###', '#..', '##.', '#..', '###'],
})
# Й с бревами — отдельно не рисуем, берём И
TINY['Й'] = ['#..#', '#.##', '##.#', '#..#', '#..#']
TINY['А'] = ['###', '#.#', '###', '#.#', '#.#']


def tiny_w(s):
    w = 0
    for ch in s.upper():
        w += (2 if ch == ' ' else len(TINY[ch][0]) + 1)
    return max(0, w - 1)


def draw_tiny(im, s, x, y, color=TEXT, shadow=SHADOW):
    """Рисует 3x5-текст с тенью (+1,+1). Возвращает ширину."""
    px = im.load()
    pts = []
    cx = x
    for ch in s.upper():
        if ch == ' ':
            cx += 2
            continue
        rows = TINY[ch]
        for yy, r in enumerate(rows):
            for xx, c in enumerate(r):
                if c == '#': pts.append((cx + xx, y + yy))
        cx += len(rows[0]) + 1
    for (a, b) in pts:
        if 0 <= a + 1 < im.width and 0 <= b + 1 < im.height and shadow is not None:
            px[a + 1, b + 1] = shadow + (255,)
    for (a, b) in pts:
        if 0 <= a < im.width and 0 <= b < im.height: px[a, b] = color + (255,)
    return cx - x - 1


def text7_pts(s):
    """5x7 текст (REG из pixfont, без утолщения)."""
    MAP = dict(zip('ABCEHKMOPTXY', 'АВСЕНКМОРТХУ'))
    x = 0; pts = []
    for ch in s.upper():
        if ch == ' ': x += 3; continue
        ch = MAP.get(ch, ch)
        if ch == 'Й':
            rows = _pf.REG['И']; dy = 0
            pts += [(x + 1, -2), (x + 3, -2), (x + 2, -1)]
        else:
            rows = _pf.REG[ch]; dy = 0
        for yy, r in enumerate(rows):
            for xx, c in enumerate(r):
                if c == '#': pts.append((x + xx, yy + dy))
        x += max(len(r) for r in rows) + 1
    return x - 1, pts


def draw_text7(im, s, x, y, color=TEXT, shadow=SHADOW):
    w, pts = text7_pts(s)
    px = im.load()
    for (a, b) in pts:
        X, Y = x + a + 1, y + b + 1
        if 0 <= X < im.width and 0 <= Y < im.height: px[X, Y] = shadow + (255,)
    for (a, b) in pts:
        X, Y = x + a, y + b
        if 0 <= X < im.width and 0 <= Y < im.height: px[X, Y] = color + (255,)
    return w


# ---------------------------------------------------------------- плитка
def tile(w, h, col, seed=0, stripes=True):
    """Плитка w x h px (как плашки шопа): обводка, свет/тень, градиент, зерно."""
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    px = im.load()
    rnd = random.Random(seed * 977 + w * 31 + h + sum(col))
    for y in range(h):
        for x in range(w):
            corner = (x in (0, w - 1)) and (y in (0, h - 1))
            if corner: continue
            if x in (0, w - 1) or y in (0, h - 1):
                px[x, y] = OUT + (255,); continue
            t = (y - 1) / max(1, h - 3)
            c = shade(col, 1.14 - 0.42 * t + 0.10 * (1 - x / max(1, w - 1)))
            if x == 1 or y == 1: c = shade(col, 1.28)
            if x == w - 2 or y == h - 2: c = shade(col, 0.66)
            if (x == 1 and y == 1) or (x == w - 2 and y == h - 2): c = shade(col, 0.95)
            px[x, y] = c + (255,)
    # зернистость
    for _ in range(w * h // 14):
        x, y = rnd.randrange(2, w - 2), rnd.randrange(2, h - 2)
        px[x, y] = shade(col, rnd.choice((1.14, 0.9, 0.93))) + (255,)
    if stripes and h >= 16:   # тёмная нижняя полоска как у стойки на плашках
        for x in range(2, w - 2):
            px[x, h - 3] = shade(col, 0.78) + (255,)
    return im


def socket(im, x, y, col, n=16):
    """Утопленная ячейка под иконку."""
    px = im.load()
    for dy in range(n):
        for dx in range(n):
            if dx in (0, n - 1) or dy in (0, n - 1):
                c = shade(col, 0.35) if (dx == 0 or dy == 0) else shade(col, 1.25)
            else:
                c = shade(col, 0.55 - 0.1 * dy / n)
            px[x + dx, y + dy] = c + (255,)


def ramp(base, t):
    """t 0..1: тёмный сдвиг в холодный фиолет, светлый — в тёплый кремовый."""
    SH = (58, 34, 92); LT = (255, 240, 205)
    if t < 0.5:
        k = 0.62 + 0.76 * t
        c = shade(base, k); return mix(c, SH, 0.30 * (0.5 - t) * 2)
    c = shade(base, 1.0 + 0.1 * (t - 0.5))
    return mix(c, LT, 0.55 * (t - 0.5) * 2)


def put_icon(im, ico, x, y, col):
    """иконка на плитку: мягкое свечение сзади + тень под ней"""
    px = im.load(); n = ico.n; cx, cy = x + n / 2, y + n / 2
    for yy in range(y, y + n):
        for xx in range(x, x + n):
            if not (0 <= xx < im.width and 0 <= yy < im.height) or px[xx, yy][3] == 0: continue
            d = ((xx - cx) ** 2 + (yy - cy) ** 2) ** 0.5
            if d < 9:
                a = 0.16 * (1 - d / 9)
                r, g, b, al = px[xx, yy]; px[xx, yy] = tuple(int(v + (255 - v) * a) for v in (r, g, b)) + (al,)
    sh = Image.new('RGBA', (n, n), (0, 0, 0, 0)); sp = sh.load(); ip = ico.im.load()
    for yy in range(n):
        for xx in range(n):
            if ip[xx, yy][3]: sp[xx, yy] = shade(col, 0.4) + (150,)
    im.alpha_composite(sh, (x + 1, y + 1)); im.alpha_composite(ico.im, (x, y))


# ---------------------------------------------------------------- формы и иконки
def rect(x, y, w, h): return {(i, j) for i in range(x, x + w) for j in range(y, y + h)}


def ell(cx, cy, rx, ry):
    out = set()
    for j in range(int(cy - ry - 1), int(cy + ry + 2)):
        for i in range(int(cx - rx - 1), int(cx + rx + 2)):
            if ((i - cx) / (rx + .5)) ** 2 + ((j - cy) / (ry + .5)) ** 2 <= 1.0: out.add((i, j))
    return out


def poly(pts):
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    W, H = max(xs) + 2, max(ys) + 2
    m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).polygon(pts, fill=255)
    px = m.load()
    return {(i, j) for i in range(W) for j in range(H) if px[i, j] > 0}


def line(x0, y0, x1, y1, t=1):
    out = set()
    n = max(abs(x1 - x0), abs(y1 - y0), 1)
    for k in range(n + 1):
        x = round(x0 + (x1 - x0) * k / n); y = round(y0 + (y1 - y0) * k / n)
        for a in range(t):
            for b in range(t): out.add((x + a, y + b))
    return out


class Ico:
    """Холст иконки: слоями кладём формы; каждая получает обводку и затенение."""
    def __init__(s, n=16):
        s.n = n; s.im = Image.new('RGBA', (n, n), (0, 0, 0, 0)); s.px = s.im.load()

    def put(s, x, y, c):
        if 0 <= x < s.n and 0 <= y < s.n: s.px[x, y] = tuple(c) + (255,)

    DITHER = True; STEPS = 8; OUT_MIX = (0.32, 0.5)   # winter_icons смягчает: без дизеринга, меньше ступеней

    def shape(s, mask, base, outline=True, flat=False, glow=None):
        """Мягкое затенение: рампа с цветовым сдвигом (тени в фиолетовый, свет в тёплый),
        нормаль из размытой маски, дизеринг между ступенями, цветная (не чёрная) обводка."""
        if not mask: return s
        if outline:
            for (x, y) in mask:
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    q = (x + dx, y + dy)
                    if q not in mask:
                        lit = (dx < 0 or dy < 0)
                        s.put(q[0], q[1], mix(shade(base, 0.5 if lit else 0.36), OUT, s.OUT_MIX[0] if lit else s.OUT_MIX[1]))
        if flat:
            for (x, y) in mask: s.put(x, y, base)
            return s
        ys = [p[1] for p in mask]; y0, y1 = min(ys), max(ys)
        def bl(x, y):
            return sum(1 for a in (-1, 0, 1) for b in (-1, 0, 1) if (x + a, y + b) in mask) / 9.0
        for (x, y) in mask:
            nx = -(bl(x + 1, y) - bl(x - 1, y)); ny = -(bl(x, y + 1) - bl(x, y - 1))
            lit = nx * -0.6 + ny * -0.8                         # свет сверху-слева
            depth = sum(1 for a in (-1, 0, 1) for b in (-1, 0, 1) if (x + a, y + b) in mask)
            t = 0.52 + 0.85 * lit - 0.2 * (y - y0) / max(1, y1 - y0) 
            t += 0.12 * (depth >= 9)
            # ступени + дизеринг 2x2
            steps = s.STEPS; v = max(0.0, min(0.999, t)) * (steps - 1)
            lo = int(v); fr = v - lo
            thr = 0.5 + ((0.18 if (x + y) & 1 else -0.18) if s.DITHER else 0)
            k = lo + (1 if fr > thr else 0)
            s.put(x, y, ramp(base, k / (steps - 1)))
        return s

    def dots(s, pts, c):
        for (x, y) in pts: s.put(x, y, c)
        return s

    def sparkle(s, x, y, c=CREAM):
        s.dots([(x, y), (x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)], c); return s

    def glyph(s, ch, x, y, c=CREAM):
        rows = TINY[ch]
        for yy, r in enumerate(rows):
            for xx, v in enumerate(r):
                if v == '#': s.put(x + xx, y + yy, c)
        return s


# палитра предметов
GOLD = (240, 190, 60); GOLD_D = (200, 140, 40)
WOOD = (150, 100, 55); WOOD_L = (190, 135, 75)
STEEL = (170, 180, 195); STEEL_D = (110, 120, 140)
GREEN = (60, 190, 100); CYAN = (80, 200, 225); RED = (215, 70, 70)
PURPLE = (155, 90, 215); PINK = (235, 120, 170); BLUE = (80, 130, 220); WHITE = (235, 235, 240)
ORANGE = (235, 140, 55); LIME = (140, 210, 70); BROWN = (110, 70, 45)


def I_gem(c=CYAN):
    i = Ico(); i.shape(poly([(3, 6), (5, 2), (10, 2), (12, 6), (7, 13)]), c)
    i.dots([(5, 4), (6, 3), (6, 5)], shade(c, 1.5)); i.dots([(5, 6), (7, 6), (9, 6)], shade(c, 1.45)); return i


def I_shulker(c=PURPLE, lid=None):
    lid = lid or shade(c, 1.12)
    i = Ico()
    i.shape(rect(2, 6, 12, 8), shade(c, 0.9)); i.shape(rect(2, 2, 12, 5), lid, outline=False)
    for x in range(3, 13): i.put(x, 7, shade(c, 0.45))
    i.shape(rect(6, 5, 4, 4), shade(c, 1.45), flat=True)
    i.dots([(7, 6), (8, 6)], shade(c, 0.5))
    i.dots([(3, 3), (4, 3), (5, 3)], shade(c, 1.5)); return i


def I_chest(c=WOOD_L):
    i = Ico(); i.shape(rect(1, 4, 14, 10), c); i.shape(rect(1, 4, 14, 3), shade(c, 1.2))
    i.dots([(x, 8) for x in range(2, 14)], shade(c, 0.6)); i.shape(rect(7, 7, 2, 3), GOLD_D); return i


def I_emerald():
    i = Ico(); i.shape(poly([(4, 3), (11, 3), (14, 8), (8, 14), (2, 8)]), (50, 200, 110))
    i.dots([(5, 5), (6, 4), (5, 6)], (170, 255, 200)); i.dots([(8, 6), (9, 7), (7, 10)], (30, 130, 70)); return i


def I_pearl(c=(60, 190, 175)):
    i = Ico(); i.shape(ell(7.5, 7.5, 5.5, 5.5), c)
    i.dots([(5, 4), (6, 4), (4, 5), (4, 6)], (190, 255, 245)); i.dots([(9, 9), (10, 8), (8, 10)], shade(c, .55)); return i


def I_shield(c=BLUE):
    i = Ico(); i.shape(poly([(2, 2), (13, 2), (13, 8), (7, 14), (2, 8)]), c)
    i.shape(rect(6, 4, 3, 7), GOLD, outline=False); i.shape(rect(4, 6, 7, 2), GOLD, outline=False); return i


def I_sword(x0=3, y0=12, x1=12, y1=3, blade=STEEL):
    i = Ico(); i.shape(line(x0 + 1, y0 - 1, x1, y1 + 1, 2), blade)
    i.shape(line(x0 - 1, y0 + 1, x0 + 2, y0 - 2, 1), WOOD, outline=False)
    i.shape(line(x0 + 1, y0 - 3, x0 + 4, y0, 1), GOLD, outline=False)
    return i


def I_swords():
    i = Ico()
    i.shape(line(2, 13, 12, 3, 2), STEEL); i.shape(line(13, 13, 3, 3, 2), (200, 210, 225))
    i.dots([(1, 14), (14, 14), (2, 13), (13, 13)], WOOD); return i


def I_gavel():
    i = Ico(); i.shape(line(3, 13, 10, 6, 2), WOOD_L); i.shape(poly([(7, 2), (12, 2), (14, 6), (11, 9), (6, 5)]), WOOD)
    i.shape(rect(2, 13, 10, 2), WOOD, outline=True); return i


def I_scroll():
    i = Ico(); i.shape(rect(3, 3, 10, 10), (240, 225, 185)); i.shape(rect(2, 2, 12, 2), (200, 150, 90)); i.shape(rect(2, 12, 12, 2), (200, 150, 90))
    i.dots([(7, 6), (7, 7), (7, 8), (7, 10)], RED); return i


def I_beacon():
    i = Ico(); i.shape(rect(2, 10, 12, 4), (60, 60, 75)); i.shape(rect(4, 6, 8, 5), (100, 230, 235)); i.shape(rect(6, 2, 4, 5), (255, 255, 255), flat=True)
    i.dots([(6, 7), (7, 7)], (200, 255, 255)); return i


def I_pick(head=(110, 200, 220)):
    i = Ico(); i.shape(line(4, 13, 11, 6, 1), WOOD_L)
    i.shape(poly([(3, 6), (6, 2), (13, 3), (14, 6), (11, 4), (7, 5)]), head); return i


def I_coins():
    i = Ico()
    for k, (x, y) in enumerate(((2, 9), (7, 10), (4, 5))):
        i.shape(ell(x + 4, y, 4.5, 2.2), GOLD); i.dots([(x + 3, y), (x + 4, y)], GOLD_D)
    return i


def I_clover():
    i = Ico(); c = (70, 200, 95)
    for (x, y) in ((5, 5), (10, 5), (5, 9), (10, 9)): i.shape(ell(x, y, 2.6, 2.6), c)
    i.shape(line(7, 11, 5, 14, 1), (40, 130, 60)); return i


def I_craft():
    i = Ico(); i.shape(rect(2, 2, 12, 12), WOOD_L); i.shape(rect(2, 2, 12, 3), (205, 150, 90))
    i.dots([(x, 8) for x in range(3, 13)] + [(x, 11) for x in range(3, 13)] + [(7, y) for y in range(5, 13)] + [(10, y) for y in range(5, 13)], WOOD); return i


def I_pouch(c=(190, 130, 70)):
    i = Ico(); i.shape(ell(7.5, 10, 5, 4), c); i.shape(poly([(5, 2), (10, 2), (9, 6), (6, 6)]), c)
    i.shape(rect(5, 6, 5, 1), RED, outline=False); i.dots([(7, 9), (8, 9), (7, 10), (8, 10), (7, 11)], GOLD); return i


def I_compass():
    i = Ico(); i.shape(ell(7.5, 7.5, 6, 6), (190, 185, 195)); i.shape(ell(7.5, 7.5, 4.2, 4.2), (60, 70, 110), outline=False)
    i.shape(poly([(7, 3), (9, 8), (7, 8)]), RED, outline=False); i.shape(poly([(7, 8), (9, 8), (7, 12)]), WHITE, outline=False); return i


def I_gift(c=RED, rib=GOLD):
    i = Ico(); i.shape(rect(2, 6, 12, 8), c); i.shape(rect(1, 4, 14, 3), shade(c, 1.2))
    i.shape(rect(7, 4, 2, 10), rib, outline=False); i.shape(rect(6, 1, 4, 3), rib); return i


def I_tag():
    i = Ico(); i.shape(poly([(2, 4), (11, 4), (14, 8), (11, 12), (2, 12)]), (230, 215, 170))
    i.dots([(4, 8), (5, 8)], OUT); i.dots([(7, 7), (8, 7), (9, 7), (7, 9), (8, 9)], (120, 90, 60)); return i


def I_help():
    i = Ico(); i.shape(ell(7.5, 7.5, 6, 6), (70, 130, 225)); i.glyph('?', 6, 5, CREAM); return i


def I_spyglass():
    i = Ico(); i.shape(line(3, 12, 12, 3, 3), (200, 140, 60)); i.shape(line(11, 4, 13, 2, 3), GOLD)
    i.dots([(2, 13), (3, 13), (2, 12)], (110, 200, 235)); return i


def I_eye():
    i = Ico(); i.shape(poly([(1, 8), (5, 4), (10, 4), (14, 8), (10, 12), (5, 12)]), (235, 235, 245))
    i.shape(ell(7.5, 8, 2.5, 2.5), PURPLE); i.dots([(7, 7)], CREAM); return i


def I_star(c=GOLD):
    i = Ico(); i.shape(poly([(8, 1), (10, 6), (15, 6), (11, 9), (13, 14), (8, 11), (3, 14), (5, 9), (1, 6), (6, 6)]), c)
    i.dots([(7, 5), (7, 6)], (255, 250, 210)); return i


def I_shard(c=PURPLE):
    i = Ico(); i.shape(poly([(8, 1), (12, 8), (9, 14), (4, 9)]), c); i.dots([(7, 4), (7, 5), (6, 7)], shade(c, 1.6)); return i


def I_anvil():
    i = Ico(); i.shape(rect(2, 3, 12, 4), (95, 100, 115)); i.shape(rect(5, 7, 6, 3), (80, 85, 100)); i.shape(rect(3, 10, 10, 4), (70, 75, 90)); return i


def I_ingot(c=GOLD):
    i = Ico(); i.shape(poly([(2, 12), (4, 6), (13, 6), (14, 12)]), c); i.shape(poly([(4, 6), (6, 3), (12, 3), (13, 6)]), shade(c, 1.2)); return i


def I_crown(c=GOLD):
    i = Ico(); i.shape(poly([(1, 5), (4, 8), (8, 3), (12, 8), (15, 5), (14, 13), (2, 13)]), c)
    i.dots([(4, 11), (8, 11), (12, 11)], RED); i.dots([(2, 5), (8, 3), (14, 5)], CREAM); return i


def I_egg():
    i = Ico(); i.shape(ell(7.5, 8.5, 4.5, 6), (45, 20, 70)); i.dots([(5, 5), (5, 7), (7, 10), (9, 6), (10, 9), (8, 4)], (190, 60, 190)); return i


def I_snow():
    i = Ico(); c = (200, 235, 255)
    i.shape(line(7, 1, 7, 14, 2), c, outline=False); i.shape(line(1, 7, 14, 7, 2), c, outline=False)
    i.shape(line(3, 3, 12, 12, 1), c, outline=False); i.shape(line(12, 3, 3, 12, 1), c, outline=False)
    i.dots([(7, 7), (8, 7), (7, 8), (8, 8)], WHITE); return i


def I_flask(c=PINK):
    i = Ico(); i.shape(poly([(6, 2), (10, 2), (10, 6), (14, 13), (2, 13), (6, 6)]), (200, 225, 240))
    i.shape(poly([(5, 9), (11, 9), (13, 12), (3, 12)]), c, outline=False); i.shape(rect(5, 1, 6, 2), WOOD); return i


def I_chest_armor(c=BLUE):
    i = Ico(); i.shape(poly([(1, 3), (5, 2), (7, 4), (9, 4), (11, 2), (15, 3), (14, 8), (12, 8), (12, 14), (4, 14), (4, 8), (2, 8)]), c); return i


def I_apple(c=RED):
    i = Ico(); i.shape(ell(7.5, 9, 5, 4.6), c); i.shape(rect(7, 2, 2, 3), WOOD, outline=False); i.shape(poly([(9, 3), (12, 2), (11, 5)]), (70, 190, 80)); i.dots([(5, 7)], shade(c, 1.5)); return i


def I_arrow():
    i = Ico(); i.shape(line(2, 13, 12, 3, 1), WOOD_L); i.shape(poly([(10, 1), (15, 1), (15, 6)]), STEEL); i.shape(poly([(1, 10), (1, 14), (5, 14)]), WHITE); return i


def I_cage():
    i = Ico(); i.shape(rect(2, 2, 12, 12), (70, 75, 95)); i.shape(rect(4, 4, 8, 8), (30, 25, 45), outline=False)
    i.dots([(6, 6), (7, 7), (9, 8), (10, 6)], (230, 90, 70)); return i


def I_furnace():
    i = Ico(); i.shape(rect(2, 2, 12, 12), (140, 140, 150)); i.shape(rect(4, 7, 8, 5), (40, 35, 40), outline=False)
    i.dots([(6, 10), (7, 9), (8, 10), (9, 9)], ORANGE); i.dots([(x, 4) for x in range(4, 12)], (100, 100, 110)); return i


def I_ball(c=PINK):
    i = Ico(); i.shape(ell(7.5, 7.5, 6, 6), c); i.dots([(5, 4), (6, 4), (4, 5)], shade(c, 1.6)); i.dots([(x, 8) for x in range(3, 13)], shade(c, .6)); return i


def I_book(c=PURPLE):
    i = Ico(); i.shape(rect(2, 2, 11, 12), c); i.shape(rect(3, 3, 9, 10), (240, 225, 185), outline=False)
    i.dots([(5, 5), (6, 5), (7, 5), (8, 5), (5, 8), (6, 8), (7, 8)], shade(c, .8)); i.shape(rect(2, 2, 2, 12), shade(c, .8), outline=False); return i


def I_key(c=(130, 100, 230)):
    i = Ico(); i.shape(ell(5, 5, 3.5, 3.5), c); i.shape(line(7, 7, 13, 13, 2), c)
    i.dots([(11, 11), (12, 12), (13, 10), (10, 13)], shade(c, 1.4)); i.dots([(4, 4)], OUT); return i


def I_clock():
    i = Ico(); i.shape(ell(7.5, 7.5, 6, 6), (240, 230, 205)); i.shape(line(7, 3, 7, 8, 1), OUT, outline=False); i.shape(line(7, 8, 10, 10, 1), OUT, outline=False); return i


def I_leaf(c=(90, 210, 90)):
    i = Ico(); i.shape(poly([(2, 13), (3, 5), (10, 2), (14, 3), (13, 10), (6, 13)]), c); i.shape(line(3, 12, 11, 4, 1), shade(c, .5), outline=False); return i


def I_wrench():
    i = Ico(); i.shape(line(4, 12, 11, 5, 2), STEEL); i.shape(ell(11.5, 4.5, 3, 3), STEEL); i.dots([(12, 3), (13, 3)], (0, 0, 0)); return i


def I_boot():
    i = Ico(); i.shape(poly([(4, 2), (9, 2), (9, 9), (14, 11), (14, 14), (3, 14), (3, 6)]), (140, 95, 60)); i.dots([(5, 4), (6, 4)], (190, 140, 90)); return i


def I_heart(c=RED):
    i = Ico(); i.shape(poly([(2, 5), (4, 2), (7, 3), (8, 5), (9, 3), (12, 2), (14, 5), (8, 14)]), c); i.dots([(4, 4), (5, 4)], shade(c, 1.6)); return i


def I_tnt():
    i = Ico(); i.shape(rect(2, 4, 12, 9), (205, 70, 60)); i.shape(rect(2, 7, 12, 4), WHITE); i.glyph('T', 5, 7, (60, 40, 40)); i.shape(line(8, 4, 11, 1, 1), BROWN, outline=False); return i


def I_snowball():
    return I_ball((225, 240, 255))


def I_dragon():
    return I_egg()
