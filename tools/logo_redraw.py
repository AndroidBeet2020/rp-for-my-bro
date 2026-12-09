"""Логотип STORMRISE, нарисованный с нуля (буквы заданы клетками), в янтарной палитре.

Размер клетки CELL px; наклон, объёмная «выдавка» вниз-вправо, светлый кант слева-сверху,
тёмная обводка. Варианты A (наклон, янтарь) и B (прямой, «металл»: крем сверху, янтарь снизу).

python3 -I tools/logo_redraw.py --preview OUT.png
"""
import sys
from PIL import Image

G = {
 'S': ['.######.', '########', '##....##', '##......', '.######.', '..######', '......##', '##....##', '########', '.######.'],
 'T': ['########', '########'] + ['..####..'] * 8,
 'O': ['.######.', '########'] + ['##....##'] * 6 + ['########', '.######.'],
 'R': ['#######.', '########', '##....##', '##....##', '#######.', '#######.', '##..###.', '##...###', '##....##', '##....##'],
 'M': ['###..###', '########', '########', '##.##.##', '##.##.##'] + ['##....##'] * 5,
 'I': ['######', '######'] + ['..##..'] * 6 + ['######', '######'],
 'E': ['########', '########', '##......', '##......', '#######.', '#######.', '##......', '##......', '########', '########'],
}
WORD = 'STORMRISE'


def hx(s): return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))
def mix(a, b, t): return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def build(variant='A', cell=3, gap=1, ext=3, outline=2):
    slant = 0.30 if variant == 'A' else 0.0
    lh = 10 * cell
    pad = outline + ext + 2
    # маски букв
    x = pad + int(lh * slant); cols = []
    cells = set()
    for ch in WORD:
        g = G[ch]; w = len(g[0])
        for r, row in enumerate(g):
            for c, v in enumerate(row):
                if v == '#':
                    for dy in range(cell):
                        for dx in range(cell):
                            yy = pad + r * cell + dy; xx = x + c * cell + dx + int((lh - 1 - (r * cell + dy)) * slant)
                            cells.add((xx, yy))
        x += w * cell + gap * cell
    W = x + pad + int(lh * slant); H = lh + 2 * pad
    M = cells
    EXT = set()
    for d in range(1, ext + 1):
        for (xx, yy) in M: EXT.add((xx + d, yy + d))
    EXT -= M
    UNION = M | EXT
    OUT = set()
    for (xx, yy) in UNION:
        for dy in range(-outline, outline + 1):
            for dx in range(-outline, outline + 1):
                if dx * dx + dy * dy <= outline * outline + 1: OUT.add((xx + dx, yy + dy))
    OUT -= UNION
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); px = im.load()
    for (xx, yy) in OUT:
        if 0 <= xx < W and 0 <= yy < H: px[xx, yy] = hx('24140A') + (255,)
    for (xx, yy) in EXT:
        d = max(xx - 0, 0)
        px[xx, yy] = hx('8A4F00') + (255,)
    # нижний слой выдавки темнее
    for (xx, yy) in EXT:
        if (xx - 1, yy - 1) in EXT and (xx - 2, yy - 2) in EXT: px[xx, yy] = hx('5E3300') + (255,)
    ramp_A = ['FFF0B8', 'FFD94A', 'FFD500', 'FFC20A', 'FFB21A', 'F09A00', 'D98200']
    ramp_B = ['FFFFFF', 'FFF3DC', 'FFE9A8', 'FFD500', 'FFB21A', 'F09A00', 'D98200']
    ramp = ramp_A if variant == 'A' else ramp_B
    ys = [yy for (_, yy) in M]; y0, y1 = min(ys), max(ys)
    for (xx, yy) in M:
        t = (yy - y0) / (y1 - y0 + 1)
        if variant == 'A': stops = [0.10, 0.28, 0.46, 0.62, 0.78, 0.90, 1.01]
        else: stops = [0.06, 0.30, 0.46, 0.52, 0.76, 0.90, 1.01]   # резкий переход на середине = «металл»
        col = hx(ramp[next(i for i, s in enumerate(stops) if t < s)])
        if (xx - 1, yy) not in M: col = mix(col, (255, 255, 255), .38)       # кант слева
        elif (xx, yy - 1) not in M: col = mix(col, (255, 255, 255), .30)     # кант сверху
        elif (xx + 1, yy) not in M: col = mix(col, (36, 20, 10), .25)        # тень справа
        px[xx, yy] = col + (255,)
    return im


if __name__ == '__main__':
    out = sys.argv[sys.argv.index('--preview') + 1]
    a, b = build('A'), build('B')
    S = 4; w = max(a.width, b.width) * S + 40
    o = Image.new('RGBA', (w, (a.height + b.height) * S + 60), (58, 62, 70, 255))
    o.alpha_composite(a.resize((a.width * S, a.height * S), Image.NEAREST), (20, 20))
    o.alpha_composite(b.resize((b.width * S, b.height * S), Image.NEAREST), (20, 40 + a.height * S))
    o.save(out); print(a.size, b.size)
