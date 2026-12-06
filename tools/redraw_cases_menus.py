#!/usr/bin/env python3
"""Меню кейсов StormCases в стиле StormRise (как /kits, /free, зимний ивент).

Слои шрифта: slots/cases/<имя>.png (176x126) и menu_header/cases/<имя>.png (158x21).
Раскладка та же, что у меню от Кента (клетки сундука 9x6):
  обычные кейсы: сцена 9x3 (кейс + название), два ряда клеток под призы, внизу три кнопки;
  keylist: плашка-подпись, 7x4 клеток по центру, боковые карточки, «Купить ключи».
Ширина глифа (крайний непрозрачный пиксель) сохранена, иначе в BMenu поедут отступы:
у обычных меню — 169, у keylist — 167.

python3 -I redraw_cases_menus.py [--out DIR]
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw
import winter_menus as W
import redraw_stormrise_menus as K

W.TOP = 0                      # слой слотов: верх GUI = строка 0 (у зимних меню 23)
ROOT = W.ROOT
GUI = os.path.join(ROOT, 'assets/stormrise/textures/gui')
FRAME = os.path.join(GUI, 'common/frame_r6.png')

# имя -> (название в шапке и на сцене, цвет сцены, эмблема на сундуке)
CASES = {
    'default':     ('Обычный кейс',        'blue',   'star'),
    'free':        ('Бесплатный кейс',     'pine',   'small_gift'),
    'quests':      ('Квест-кейс',          'teal',   'scroll'),
    'money':       ('Кейс с монетами',     'copper', 'ingot'),
    'krones':      ('Кейс с кронами',      'amber',  'crown'),
    'kits':        ('Кейс с наборами',     'violet', 'swords'),
    'donate':      ('Донат-кейс',          'berry',  'gem'),
    'megadonate':  ('Мега донат-кейс',     'red',    'orb'),
    'superdonate': ('Супер донат-кейс',    'violet', 'shard'),
}


def case_chest(d, x, y, board, emblem):
    """сундук-кейс: форма как у kit_chest, цвет подставки из карточки, своя эмблема"""
    outline, shade, local, light, edge, highlight = K.MATERIALS['wood']
    gold_outline, gold_shade, gold_local, gold, gold_light, _ = K.MATERIALS['gold']
    d.line((x + 1, y + 28, x + 43, y + 28), K.BOARDS[board][1], width=2)
    d.polygon([(x + 2, y + 12), (x + 11, y + 4), (x + 33, y + 4), (x + 42, y + 11), (x + 42, y + 22),
               (x + 36, y + 27), (x + 3, y + 27)], fill=outline)
    d.polygon([(x + 4, y + 12), (x + 12, y + 5), (x + 33, y + 5), (x + 40, y + 11), (x + 33, y + 15),
               (x + 4, y + 15)], fill=light)
    d.line((x + 13, y + 5, x + 29, y + 5), edge)
    d.line((x + 12, y + 6, x + 21, y + 6), highlight)
    d.rectangle((x + 4, y + 16, x + 33, y + 25), fill=local)
    d.line((x + 5, y + 17, x + 29, y + 17), light)
    d.line((x + 5, y + 24, x + 31, y + 24), shade)
    d.polygon([(x + 34, y + 16), (x + 41, y + 12), (x + 41, y + 21), (x + 35, y + 25), (x + 34, y + 25)], fill=shade)
    d.line((x + 35, y + 16, x + 40, y + 13), local)
    for band in (8, 28):
        d.line((x + band, y + 16, x + band, y + 24), gold_local, width=2)
        d.line((x + band, y + 16, x + band, y + 18), gold)
    d.rectangle((x + 17, y + 14, x + 23, y + 21), fill=gold_outline)
    d.rectangle((x + 18, y + 15, x + 22, y + 20), fill=gold_shade)
    d.line((x + 18, y + 15, x + 21, y + 15), gold_light)
    d.rectangle((x + 19, y + 16, x + 21, y + 18), fill=gold)
    K.put_sprite(d, emblem, x + 34, y + 12, shade)


def scene(cv, title, board, emblem):
    """сцена 9x3 клетки: кейс справа, название слева внизу (как в карточках /menu)"""
    x, y, w, h = W.cell_board(cv, 0, 0, 9, 3, board)
    d = ImageDraw.Draw(cv.im)
    case_chest(d, x + w - 55, y + 6, board, emblem)
    shadow = K.BOARDS[board][0]
    room = 92                                   # слева от сундука
    tw, _ = K.letters(title)
    if tw <= room:
        K.caption(d, x + 8, y + h - 13, room, title, shadow=shadow)
    else:
        words = title.split(' ')
        if len(words) > 1:                      # две строки
            first = ' '.join(words[:-1]); last = words[-1]
            K.caption(d, x + 8, y + h - 23, room, first, shadow=shadow)
            K.caption(d, x + 8, y + h - 13, room, last, shadow=shadow)
        else:
            K.caption(d, x + 8, y + h - 13, room, title, shadow=shadow)


def draw_case(name):
    title, board, emblem = CASES[name]
    cv = W.Cv(176, 126)
    scene(cv, title, board, emblem)
    W.kslots(cv, [(c, r) for r in (3, 4) for c in range(9)])
    W.label_card(cv, 0, 5, 3, 'Ключи', 'copper', 'key')
    W.label_card(cv, 3, 5, 3, 'Открыть', 'pine', 'lockbox')
    W.label_card(cv, 6, 5, 3, 'Купить', 'violet', 'crown')
    return cv.im


def draw_keylist():
    cv = W.Cv(176, 126)
    W.label_card(cv, 0, 0, 9, 'Выберите кейс для открытия', 'blue')
    W.kslots(cv, [(c, r) for r in range(1, 5) for c in range(1, 8)])
    for c in (0, 8):                            # боковые карточки со связкой ключей
        x, y, w, h = W.cell_board(cv, c, 1, 1, 4, 'violet')
        d = ImageDraw.Draw(cv.im)
        _, shadow, local, mid, light, _ = K.BOARDS['violet']
        cy_ = y + h // 2 + 3
        d.line((x + 3, cy_, x + 12, cy_), mid); d.line((x + 4, cy_ + 1, x + 12, cy_ + 1), local)
        K.put_sprite(d, 'key', x + 8, cy_, shadow)
    W.label_card(cv, 2, 5, 5, 'Купить ключи', 'berry', 'crown')
    return cv.im


def pad_width(im, right, bg):
    """крайний непрозрачный пиксель должен остаться на x=right: ставим точку цвета фона рамки"""
    if im.getbbox()[2] - 1 < right:
        im.putpixel((right, 60), bg + (255,))
    assert im.getbbox()[2] - 1 == right, (im.getbbox(), right)


def main():
    out = GUI
    if '--out' in sys.argv:
        out = sys.argv[sys.argv.index('--out') + 1]
    os.makedirs(f'{out}/slots/cases', exist_ok=True)
    os.makedirs(f'{out}/menu_header/cases', exist_ok=True)
    frame = Image.open(FRAME).convert('RGBA')
    bg = frame.getpixel((175, 60 + 23))[:3]     # панель рамки: GUI x=169 -> столбец 175 рамки
    jobs = {n: (draw_case(n), 169) for n in CASES}
    jobs['keylist'] = (draw_keylist(), 167)
    heads = {n: CASES[n][0] for n in CASES}
    heads['keylist'] = 'Ваши кейсы'
    for name, (im, right) in jobs.items():
        pad_width(im, right, bg)
        im.save(f'{out}/slots/cases/{name}.png', optimize=True)
        W.free_header(heads[name]).save(f'{out}/menu_header/cases/{name}.png', optimize=True)
        print(name)


if __name__ == '__main__':
    main()
