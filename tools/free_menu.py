#!/usr/bin/env python3
"""«Бесплатный донат» (free/main, free/second) в стиле главного меню + новая кнопка «Назад» во всех меню.

Раскладка слотов прежняя (как в конфиге BMenu): инфо — слоты 3–5, награды 1–21 — ряды 1–3 по 7 слотов
со 2-й колонки, нижний ряд — Visuals / Награда 22 / Справка, «Назад» — плашка в 6-м ряду.
Плитки рисуются функциями redraw_stormrise_menus (display_face, спрайты, шрифт с тенью),
углы скругляются round_tiles.

python3 -I free_menu.py
"""
import sys, os, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw
import redraw_stormrise_menus as R
import reletter_menus as RL
import round_tiles as RT

GUI = R.GUI

# ------------------------------------------------------------------ новые спрайты
R.SPRITES['clock'] = ('steel', 'gold', """
    ...aaaaa...
    .aa55554aa.
    .a5541443a.
    a544414433a
    a444414432a
    a4444D1132a
    a333333221a
    .a3332221a.
    .aa22211aa.
    ...aaaaa...
    """)
R.SPRITES['mini_star'] = ('gold', 'gold', """
    ....a....
    ...a5a...
    aaa554aaa
    a5554433a
    .a54432a.
    .a43a32a.
    a32a.a21a
    aa.....aa
    """)
R.SPRITES['back_arrow'] = ('gold', 'gold', """
    ...a.....
    ..a5a....
    .a55aaaaa
    a5544444a
    a4433322a
    .a32aaaaa
    ..a2a....
    ...a.....
    """)
# подарок: коробка с крышкой, лента по центру, бант; свет сверху-слева
R.SPRITES['gift_box'] = ('ruby', 'gold', """
    ..aa....aa..
    .aEDa..aDBa.
    ..aDCaaCBa..
    aaaaaEDaaaaa
    a5554ED4432a
    a3333DC2221a
    .a443DC322a.
    .a433DC321a.
    .a332DC221a.
    .a322CB211a.
    .aaaaaaaaaa.
    """)
# закрытая книга: обложка с табличкой, снизу блок страниц
R.SPRITES['book_closed'] = ('violet', 'paper', """
    .aaaaaaaaa.
    a245555554a
    a24FFFFE43a
    a24DCCCB33a
    a244444333a
    a243333322a
    a233333221a
    a2EFFFFFFEa
    a1DDDDDDDCa
    .aaaaaaaaa.
    """)
for name in ('clock', 'mini_star', 'back_arrow', 'gift_box', 'book_closed'):
    rows = R.SPRITES[name][2].split()
    assert len({len(r) for r in rows}) == 1, (name, [len(r) for r in rows])

# латиница для «Visuals»
for k, v in RL.EXTRA.items():
    R.TYPE.setdefault(k, v)

DIGITS = {  # 3x5
    '0': '###|#.#|#.#|#.#|###', '1': '.#.|##.|.#.|.#.|###', '2': '##.|..#|.#.|#..|###',
    '3': '##.|..#|.#.|..#|##.', '4': '#.#|#.#|###|..#|..#', '5': '###|#..|##.|..#|##.',
    '6': '.##|#..|###|#.#|###', '7': '###|..#|.#.|.#.|.#.', '8': '###|#.#|###|#.#|###',
    '9': '###|#.#|###|..#|##.',
}


def digits(draw, text, x, y, color, shadow):
    pts, cx = [], x
    for ch in text:
        rows = DIGITS[ch].split('|')
        pts += [(cx + i, y + j) for j, r in enumerate(rows) for i, c in enumerate(r) if c == '#']
        cx += 4
    ink = set(pts)
    draw.point(list({(a, b + 1) for a, b in ink} | {(a + 1, b + 1) for a, b in ink} - ink), shadow)
    draw.point(list(ink), color)
    return cx - x - 1


def box(c, r, w=1):
    return 8 + 18 * c, 18 + 18 * r, 18 * w - 2


def tier(n):
    return 'pine' if n <= 7 else 'teal' if n <= 14 else 'violet' if n <= 19 else 'amber'


def reward(draw, n):
    sl = 9 + (n - 1) // 7 * 9 + 1 + (n - 1) % 7
    c, r = sl % 9, sl // 9
    x, y, w = box(c, r)
    board = tier(n)
    R.display_face(draw, x, y, w, 16, board)
    outline, shadow, local, mid, light, rim = R.BOARDS[board]
    if n >= 20:
        R.put_sprite(draw, 'star', x + 8, y + 13, shadow)
    else:
        R.put_sprite(draw, 'gift_box', x + 8, y + 13, shadow)
    if n == 1:
        # количество 1 игра не рисует — рисуем «1» как ванильный счётчик: белым, тень 3F3F3F, там же
        one = ['..#..', '.##..', '..#..', '..#..', '..#..', '..#..', '#####']
        ink = {(x + 11 + i, y + 9 + j) for j, r in enumerate(one) for i, c in enumerate(r) if c == '#'}
        draw.point([(a + 1, b + 1) for a, b in ink], '#3F3F3F')
        draw.point(list(ink), '#FFFFFF')


def strip(draw, c, r, label, icon, board, badge=None):
    x, y, w = box(c, r, 3)
    R.card(draw, x, y, w, label, icon, board)
    if badge:
        # номер награды — значок поверх предмета
        tw = len(badge) * 4 - 1
        bx = x + 1
        outline = R.BOARDS[board][0]
        # золотые цифры с тёмной обводкой со всех сторон, без подложки
        pts = set()
        cx = bx + 1
        for ch in badge:
            rows = DIGITS[ch].split('|')
            pts |= {(cx + i, y + 10 + j) for j, r in enumerate(rows) for i, c in enumerate(r) if c == '#'}
            cx += 4
        ring = {(a + dx, b + dy) for a, b in pts for dx in (-1, 0, 1) for dy in (-1, 0, 1)} - pts
        draw.point(list(ring), R.INK)
        draw.point(list(pts), '#FFDC75')


def draw_free():
    img = Image.new('RGBA', (176, 126))
    d = ImageDraw.Draw(img)
    x, y, w = box(3, 0, 3)
    R.card(d, x, y, w, 'Онлайн', 'clock', 'blue')
    for n in range(1, 22):
        reward(d, n)
    strip(d, 0, 4, 'Visuals', 'key', 'violet')
    strip(d, 3, 4, 'Награда', 'gift_box', 'berry')     # «22» пишет количество предмета
    strip(d, 6, 4, 'Справка', 'book_closed', 'copper')
    return img


# ------------------------------------------------------------------ кнопка «Назад»
BACK = ('#2A2230', '#3E3346', '#4E4056', '#62506A', '#7C6680', '#A8899C')   # outline … rim


def back_plate(width):
    pl = Image.new('RGBA', (width, 18))
    d = ImageDraw.Draw(pl)
    R.BOARDS['_back'] = BACK
    R.LIGHT_SPREAD['_back'] = 0
    R.display_face(d, 0, 0, width, 18, '_back')
    del R.BOARDS['_back'], R.LIGHT_SPREAD['_back']
    alphabet = RL.NARROW if width < 50 else RL.REGULAR
    tw, _ = R.letters('Назад', alphabet)
    left = (width - tw - 10) // 2
    R.put_sprite(d, 'back_arrow', left + 4, 13, BACK[0])
    R.caption(d, left + 10, 5, tw, 'Назад', alphabet=alphabet, shadow=BACK[0])
    # скругление
    a = pl.load()
    for cx, cy, ix, iy in ((0, 0, 1, 1), (width - 1, 0, width - 2, 1), (0, 17, 1, 16), (width - 1, 17, width - 2, 16)):
        a[cx, cy] = (0, 0, 0, 0)
        a[ix, iy] = RT.mix(RT.hx(BACK[0]), a[ix, iy][:3], 0.45) + (255,)
    return pl


def find_plate(img):
    px = img.load()
    pts = [(x, y) for y in range(img.height) for x in range(img.width) if px[x, y][3] and px[x, y][:3] == (0x2D, 0x26, 0x34)]
    if not pts:
        return None
    x0, y0 = min(p[0] for p in pts), min(p[1] for p in pts)
    x1, y1 = max(p[0] for p in pts), max(p[1] for p in pts)
    if (y1 - y0 + 1) != 18 or (x1 - x0 + 1) not in (36, 54):
        return None
    return x0, y0, x1 - x0 + 1


def redraw_backs():
    done = []
    for p in sorted(glob.glob(str(GUI / 'slots' / '**' / '*.png'), recursive=True)):
        img = Image.open(p).convert('RGBA')
        loc = find_plate(img)
        if not loc:
            continue
        x, y, w = loc
        ob = img.getbbox()
        a = img.load()
        for yy in range(y, y + 18):
            for xx in range(x, x + w):
                a[xx, yy] = (0, 0, 0, 0)
        img.alpha_composite(back_plate(w), (x, y))
        assert img.getbbox()[2] == ob[2], p
        img.save(p, optimize=True)
        done.append(os.path.relpath(p, GUI / 'slots'))
    return done


if __name__ == '__main__':
    old = Image.open(GUI / 'slots/free/main.png').convert('RGBA')
    loc = (61, 107, 54)                                # место плашки «Назад» в free/* (слоты 48–50)
    for rel in ('free/main', 'free/second'):
        img = draw_free()
        img.alpha_composite(back_plate(loc[2]), loc[:2])
        for t in RT.find_tiles(img):
            RT.round_tile(img, *t)
        assert img.getbbox()[2] == old.getbbox()[2], (rel, img.getbbox(), old.getbbox())
        img.save(GUI / f'slots/{rel}.png', optimize=True)
        print(rel, 'ok')
    print('«Назад»:', ', '.join(redraw_backs()))
