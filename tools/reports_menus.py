#!/usr/bin/env python3
"""Меню плагина StormReports: слои слотов, шапки, шрифты и превью.

Рамка общая (gui/common/frame_rN), шапка — из /free с новой надписью, карточки и слоты как в /kits.
Клетки совпадают с раскладкой плагина.

python3 -I reports_menus.py [preview.png]
"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw
import redraw_stormrise_menus as R
import reletter_menus as RL
import round_tiles as RT
import pixfont

GUI = R.GUI
ASSETS = GUI.parents[2]
for k, v in RL.EXTRA.items():
    R.TYPE.setdefault(k, v)

PAGE = [10 + 9 * r + c for r in range(4) for c in range(7)]
# карточки-кнопки 3x2 (первый столбец, подпись, цвет); предмет плагина лежит в среднем верхнем слоте
CARDS = {
    'report': ((0, 'Читы', 'red'), (3, 'Прочее', 'blue'), (6, 'Своя', 'violet')),
    'confirm': ((1, 'Выдать', 'pine'), (5, 'Отмена', 'red')),
}
# id: (рядов, надпись, клетки-слоты)
MENUS = {
    'report':     (3, 'ЖАЛОБА', [4]),
    'players':    (6, 'ИГРОКИ', PAGE + [45, 53]),
    'my_reports': (6, 'МОИ ЖАЛОБЫ', PAGE + [45, 53]),
    'reports':    (6, 'ЖАЛОБЫ', PAGE + [45, 49, 50, 53]),
    'suspect':    (6, 'РАЗБОР ЖАЛОБ', [4] + PAGE + [46, 47, 48, 50, 52]),
    'bans':       (6, 'БАНЫ', [4] + PAGE + [45, 49, 53]),
    'mutes':      (6, 'МУТЫ', [4] + PAGE + [45, 49, 53]),
    'confirm':    (3, 'НАКАЗАТЬ', [4]),
}


def well(d, x, y):
    d.rectangle((x, y, x + 17, y + 17), fill='#887A78')
    d.rectangle((x + 1, y + 1, x + 16, y + 16), fill='#C8BFB8')
    d.line((x + 1, y + 1, x + 16, y + 1), '#A29B99')
    d.line((x + 1, y + 1, x + 1, y + 16), '#A29B99')
    d.line((x + 2, y + 16, x + 16, y + 16), '#EAE1CF')
    d.line((x + 16, y + 2, x + 16, y + 16), '#EAE1CF')


def slot_well(d, slot):
    well(d, 7 + 18 * (slot % 9), 17 + 18 * (slot // 9))


def overlay(name):
    rows, _, slots = MENUS[name]
    img = Image.new('RGBA', (176, 18 + 18 * rows))
    d = ImageDraw.Draw(img)
    cards = []
    if name in CARDS:
        for col, label, board in CARDS[name]:
            x, y = 8 + 18 * col, 36
            R.display_face(d, x, y, 52, 33, board)
            cards.append((x, y, 52, 33, board))
            well(d, 7 + 18 * (col + 1), 35)
            R.caption(d, x, y + 21, 52, label, center=True, shadow=R.BOARDS[board][0])
    for s in slots:
        slot_well(d, s)
    # скругление карточек
    px = img.load()
    for x, y, w, h, board in cards:
        dark = RT.hx(R.BOARDS[board][0])
        for cx, cy, ix, iy in ((x, y, x + 1, y + 1), (x + w - 1, y, x + w - 2, y + 1),
                               (x, y + h - 1, x + 1, y + h - 2), (x + w - 1, y + h - 1, x + w - 2, y + h - 2)):
            px[cx, cy] = (0, 0, 0, 0)
            px[ix, iy] = RT.mix(dark, px[ix, iy][:3], 0.45) + (255,)
    # клиент считает ширину глифа по последнему непрозрачному столбцу
    if px[175, img.height - 1][3] == 0:
        px[175, img.height - 1] = (0, 0, 0, 1)
    return img


def header(label):
    img = Image.open(GUI / 'menu_header/free/main.png').convert('RGBA')
    px = img.load()
    bg = px[12, 10]
    for y in range(5, 17):
        for x in range(8, img.width - 8):
            px[x, y] = bg
    width, points = pixfont.text_bitmap(label)
    left = (img.width - width) // 2
    for x, y in points:
        px[left + x, 7 + y] = (0xFF, 0xF1, 0xD7, 255)
    return img


def sp(*codes):
    return ''.join(chr(0xF800 + c) for c in codes)


TITLE = sp(4, 3, 2) + '' + sp(8, 6, 5, 3, 2, 1) + '' + sp(8, 6, 4) + ''


def build():
    space = json.load(open(ASSETS / 'stormrise/font/menu/free/main.json', encoding='utf-8'))['providers'][0]
    assert space['type'] == 'space'
    for sub in ('slots/reports', 'menu_header/reports'):
        os.makedirs(GUI / sub, exist_ok=True)
    os.makedirs(ASSETS / 'stormrise/font/menu/reports', exist_ok=True)
    for name, (rows, label, _) in MENUS.items():
        overlay(name).save(GUI / f'slots/reports/{name}.png', optimize=True)
        header(label).save(GUI / f'menu_header/reports/{name}.png', optimize=True)
        font = {'providers': [space,
            {'type': 'bitmap', 'file': f'stormrise:gui/common/frame_r{rows}.png', 'ascent': 36, 'height': 41 + 18 * rows, 'chars': ['']},
            {'type': 'bitmap', 'file': f'stormrise:gui/slots/reports/{name}.png', 'ascent': 13, 'height': 18 + 18 * rows, 'chars': ['']},
            {'type': 'bitmap', 'file': f'stormrise:gui/menu_header/reports/{name}.png', 'ascent': 17, 'height': 21, 'chars': ['']}]}
        with open(ASSETS / f'stormrise/font/menu/reports/{name}.json', 'w', encoding='utf-8') as f:
            json.dump(font, f, indent=2)


def screen(name):
    """GUI так, как сложит слои клиент (без проверки в игре)."""
    rows = MENUS[name][0]
    cv = Image.new('RGBA', (196, 41 + 18 * rows + 8), (84, 80, 86, 255))
    ox, oy = 10, 26
    for path, x, y in ((GUI / f'common/frame_r{rows}.png', -6, -23),
                       (GUI / f'slots/reports/{name}.png', 0, 0),
                       (GUI / f'menu_header/reports/{name}.png', 9, -4)):
        cv.alpha_composite(Image.open(path).convert('RGBA'), (ox + x, oy + y))
    return cv


# в превью вместо предметов — спрайты из репозитория (в игре будут обычные предметы Minecraft)
ITEMS = {
    'report': {4: 'armor', 10: 'swords', 13: 'scroll', 16: 'book'},
    'confirm': {4: 'armor', 11: 'emerald', 15: 'gem'},
    'players': {10: 'armor', 11: 'armor', 12: 'armor', 13: 'armor'},
    'my_reports': {10: 'armor', 11: 'armor'},
    'reports': {10: 'armor', 11: 'armor', 12: 'armor', 49: 'flask', 50: 'compass'},
    'suspect': {4: 'armor', 10: 'swords', 11: 'scroll', 46: 'arrow', 47: 'spyglass', 48: 'orb', 50: 'pick', 52: 'flask'},
    'bans': {4: 'armor', 49: 'scroll', **{s: 'cage' for s in PAGE[:14]}},
    'mutes': {4: 'armor', 49: 'cage', **{s: 'scroll' for s in PAGE[:11]}},
}


def with_items(name):
    cv = screen(name)
    d = ImageDraw.Draw(cv)
    for slot, sprite in ITEMS.get(name, {}).items():
        R.put_sprite(d, sprite, 10 + 16 + 18 * (slot % 9), 26 + 32 + 18 * (slot // 9), '#887A78')
    return cv


def preview(out):
    order = ['report', 'confirm', 'players', 'my_reports', 'reports', 'suspect', 'bans', 'mutes']
    shots = {n: with_items(n) for n in order}
    W = 196 * 4
    sheet = Image.new('RGBA', (W, 107 + 161 * 2), (84, 80, 86, 255))
    sheet.alpha_composite(shots['report'], (196, 0))
    sheet.alpha_composite(shots['confirm'], (392, 0))
    for i, n in enumerate(order[2:]):
        sheet.alpha_composite(shots[n], (196 * (i % 4) if i < 4 else 196 * (i - 4 + 1), 107 + 161 * (i // 4)))
    sheet.resize((sheet.width * 3, sheet.height * 3), Image.NEAREST).save(out)


if __name__ == '__main__':
    build()
    if len(sys.argv) > 1:
        preview(sys.argv[1])
    print('меню:', ', '.join(MENUS), '| title:', TITLE.encode('unicode_escape').decode())
