"""Боссбар StormRise: плотная капсула 182x5 с рамкой цвета бара + мягкие деления.

Рамка (светлый верх, насыщенная середина, тёмный низ) считается от цвета бара,
у жёлтого — янтарная как у плашек автосообщений (#FFD65C -> #FFB21A -> #D98200).
Деления notched_6/10/12/20 — полупрозрачный оверлей 3 px поверх бара (как в ванили).
white_* не трогаем: в паке они полностью прозрачные (скрытый бар с глифом bossbar/region).

python3 -I tools/bossbar_frame.py
"""
import os
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'assets/minecraft/textures/gui/sprites/boss_bar')
W, H = 182, 5
WH, BK = (255, 255, 255), (24, 12, 6)
BASE = {'yellow': 'F5BE00', 'red': 'E12228', 'green': '58D61C',
        'blue': '266EEB', 'purple': '9646F0', 'pink': 'F04696'}


def hx(s): return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))
def mix(a, b, t): return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def canvas(): return Image.new('RGBA', (W, H), (0, 0, 0, 0))


def cut(im):
    for x, y in ((0, 0), (0, H - 1), (W - 1, 0), (W - 1, H - 1)):
        im.putpixel((x, y), (0, 0, 0, 0))
    return im


def fill_inner(im, rows):
    px = im.load()
    for y in range(1, H - 1):
        for x in range(1, W - 1):
            px[x, y] = rows[y - 1] + (255,)


def frame(c):
    b = hx(BASE[c])
    if c == 'yellow': return hx('FFD65C'), hx('FFB21A'), hx('D98200')
    return mix(b, WH, .32), mix(b, BK, .10), mix(b, BK, .38)


def background(c):
    b = hx(BASE[c]); top, mid, bot = frame(c); im = canvas(); px = im.load()
    for y in range(H):
        col = top if y == 0 else bot if y == H - 1 else mid
        for x in range(W): px[x, y] = col + (255,)
    for y in range(1, H - 1):
        px[0, y] = mix(top, mid, .4) + (255,); px[W - 1, y] = bot + (255,)
    d = mix(b, BK, .86)
    fill_inner(im, [mix(d, BK, .15), d, mix(d, WH, .06)])
    return cut(im)


def progress(c):
    b = hx(BASE[c]); im = canvas()
    fill_inner(im, [mix(b, WH, .5), b, mix(b, BK, .3)])
    return im


def notches(n):
    im = canvas(); px = im.load()
    for i in range(1, n):
        cx = round(i * W / n) - 1
        for dx, a in zip((-1, 0, 1), (70, 140, 70)):
            for y in range(H): px[cx + dx, y] = (18, 9, 4, a)
    return im


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    for c in BASE:
        background(c).save(f'{OUT}/{c}_background.png'); progress(c).save(f'{OUT}/{c}_progress.png')
    for n in (6, 10, 12, 20):
        notches(n).save(f'{OUT}/notched_{n}_background.png'); notches(n).save(f'{OUT}/notched_{n}_progress.png')
    print('ok', len(os.listdir(OUT)), 'files')
