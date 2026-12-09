"""pack.png (64x64) — иконка пака StormRise: янтарная рамка, тёмная подложка, буквы SR.

python3 -I tools/pack_icon.py
"""
import os
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
N = 64
def hx(s): return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4)) + (255,)
def mix(a, b, t): return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3)) + (255,)

S = ['.####', '#....', '#....', '.###.', '....#', '....#', '####.']
R = ['####.', '#...#', '#...#', '####.', '#..#.', '#...#', '#...#']
K = 4  # шаг клетки; штрих жирнее: клетка рисуется (K+B) px
B = 2
LW, LH = 4 * K + K + B, 6 * K + K + B


def build():
    im = Image.new('RGBA', (N, N), (0, 0, 0, 0)); px = im.load()
    top, mid, bot = hx('FFD65C'), hx('FFB21A'), hx('D98200')
    for y in range(N):
        for x in range(N):
            px[x, y] = top if y < 2 else bot if y >= N - 2 else mid
    for y in range(2, N - 2):                       # боковые грани рамки
        for x in (0, 1): px[x, y] = mix(top, mid, .45)
        for x in (N - 2, N - 1): px[x, y] = bot
    for y in range(4, N - 4):                       # подложка
        t = (y - 4) / (N - 9)
        for x in range(4, N - 4): px[x, y] = mix(hx('2E1A0C'), hx('53331A'), t)
    for x, y in ((4, 4), (N - 5, 4)): px[x, y] = hx('24140A')
    ramp = [hx('FFF3DC'), hx('FFE98A'), hx('FFD500'), hx('FFB21A'), hx('F09A00'), hx('D98200'), hx('B36A00')]
    sh = hx('24140A')
    GAP = 4
    ox, oy = (N - (2 * LW + GAP)) // 2, (N - LH) // 2
    def letter(g, x0):
        cells = {(c, r) for r, row in enumerate(g) for c, ch in enumerate(row) if ch == '#'}
        for (c, r) in cells:                        # тень вниз-вправо
            for dy in range(K + B):
                for dx in range(K + B):
                    X, Y = x0 + c * K + dx + 2, oy + r * K + dy + 2
                    if 0 <= X < N and 0 <= Y < N and px[X, Y] != ramp[0]: px[X, Y] = sh
        for (c, r) in cells:
            for dy in range(K + B):
                for dx in range(K + B):
                    t = (r * K + dy) / (LH - 1)
                    col = ramp[min(len(ramp) - 1, int(t * len(ramp)))]
                    if dx == 0 and (c - 1, r) not in cells: col = mix(col, hx('FFFFFF'), .35)   # светлый левый кант
                    px[x0 + c * K + dx, oy + r * K + dy] = col
    letter(S, ox); letter(R, ox + LW + GAP)
    for x, y in ((0, 0), (N - 1, 0), (0, N - 1), (N - 1, N - 1), (1, 0), (0, 1), (N - 2, 0), (N - 1, 1), (0, N - 2), (1, N - 1), (N - 1, N - 2), (N - 2, N - 1)):
        px[x, y] = (0, 0, 0, 0)
    return im


if __name__ == '__main__':
    build().save(os.path.join(ROOT, 'pack.png'))
