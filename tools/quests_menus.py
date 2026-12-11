#!/usr/bin/env python3
"""Меню плагина StormQuests: слои слотов, шапки, шрифты и превью.

Устроено как reports_menus.py: общая рамка, шапка из /free, карточки и слоты как в /kits.
Клетки совпадают с menu/*.yml плагина.

python3 -I -B quests_menus.py [preview.png]
"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw
import reports_menus as M
import redraw_stormrise_menus as R

GUI, ASSETS = M.GUI, M.ASSETS
TASKS = [10 + 9 * r + c for r in range(4) for c in range(7)]
ROWS = [17, 26, 35, 44]
M.MENUS = {
    'main':    (3, 'КВЕСТЫ', []),
    'line':    (6, 'ЗАДАНИЯ', [4] + TASKS + ROWS + [45, 49, 53]),
    'confirm': (3, 'СБРОС', [4]),
}
M.CARDS = {
    'main': ((0, 'Кузьмич', 'pine'), (3, 'Борода', 'copper'), (6, 'Следопыт', 'violet')),
    'confirm': ((1, 'Сброс', 'pine'), (5, 'Отмена', 'red')),
}
ITEMS = {
    'main': {10: 'emerald', 13: 'shield', 16: 'beacon'},
    'confirm': {4: 'scroll', 11: 'emerald', 15: 'gem'},
    'line': {4: 'beacon', **{s: 'emerald' for s in TASKS[:7]}, TASKS[7]: 'swords',
             **{s: 'scroll' for s in TASKS[8:]}, 17: 'crate', 26: 'crate', 35: 'crate', 44: 'crate',
             45: 'scroll', 49: 'crate', 53: 'gem'},
}


def build():
    space = json.load(open(ASSETS / 'stormrise/font/menu/free/main.json', encoding='utf-8'))['providers'][0]
    for sub in ('slots/quests', 'menu_header/quests'):
        os.makedirs(GUI / sub, exist_ok=True)
    os.makedirs(ASSETS / 'stormrise/font/menu/quests', exist_ok=True)
    for name, (rows, label, _) in M.MENUS.items():
        M.overlay(name).save(GUI / f'slots/quests/{name}.png', optimize=True)
        M.header(label).save(GUI / f'menu_header/quests/{name}.png', optimize=True)
        font = {'providers': [space,
            {'type': 'bitmap', 'file': f'stormrise:gui/common/frame_r{rows}.png', 'ascent': 36, 'height': 41 + 18 * rows, 'chars': ['']},
            {'type': 'bitmap', 'file': f'stormrise:gui/slots/quests/{name}.png', 'ascent': 13, 'height': 18 + 18 * rows, 'chars': ['']},
            {'type': 'bitmap', 'file': f'stormrise:gui/menu_header/quests/{name}.png', 'ascent': 17, 'height': 21, 'chars': ['']}]}
        with open(ASSETS / f'stormrise/font/menu/quests/{name}.json', 'w', encoding='utf-8') as f:
            json.dump(font, f, indent=2)


def screen(name):
    """GUI так, как сложит слои клиент (без проверки в игре)."""
    rows = M.MENUS[name][0]
    cv = Image.new('RGBA', (196, 41 + 18 * rows + 8), (84, 80, 86, 255))
    ox, oy = 10, 26
    for path, x, y in ((GUI / f'common/frame_r{rows}.png', -6, -23),
                       (GUI / f'slots/quests/{name}.png', 0, 0),
                       (GUI / f'menu_header/quests/{name}.png', 9, -4)):
        cv.alpha_composite(Image.open(path).convert('RGBA'), (ox + x, oy + y))
    d = ImageDraw.Draw(cv)
    for slot, sprite in ITEMS.get(name, {}).items():
        R.put_sprite(d, sprite, 10 + 16 + 18 * (slot % 9), 26 + 32 + 18 * (slot // 9), '#887A78')
    return cv


def preview(out):
    shots = [screen(n) for n in ('main', 'line', 'confirm')]
    sheet = Image.new('RGBA', (sum(s.width for s in shots), max(s.height for s in shots)), (84, 80, 86, 255))
    x = 0
    for s in shots:
        sheet.alpha_composite(s, (x, 0))
        x += s.width
    sheet.resize((sheet.width * 4, sheet.height * 4), Image.NEAREST).save(out)


if __name__ == '__main__':
    build()
    if len(sys.argv) > 1:
        preview(sys.argv[1])
    print('готово')
