#!/usr/bin/env python3
"""Дополнение к ресурспаку для /design: шрифты stormrise:menu/design/<экран> и шапки меню.
Рамка общая (gui/common/frame_rN), шапка из /free с новой надписью (как у меню репортов).
python3 -I design_menus.py <корень rp-for-my-bro> <куда писать>"""
import sys, os, json
from pathlib import Path
from PIL import Image, ImageDraw
ROOT = Path(sys.argv[1]); OUT = Path(sys.argv[2])
sys.path.insert(0, str(ROOT / 'tools'))
import pixfont

GUI = ROOT / 'assets/stormrise/textures/gui'
SCREENS = {  # экран: (рядов, надпись)
    'main': (6, 'ОФОРМЛЕНИЕ'), 'prefix': (6, 'ПРЕФИКС'), 'pcolor': (6, 'ЦВЕТ ПРЕФИКСА'), 'ncolor': (6, 'ЦВЕТ НИКА'),
    'theme': (6, 'ТЕМЫ'), 'brackets': (6, 'СКОБКИ'), 'bcolor': (6, 'ЦВЕТ СКОБОК'), 'tag': (6, 'ТЕГИ'),
    'tcolor': (6, 'ЦВЕТ ТЕГА'), 'killeffect': (6, 'ЭФФЕКТ УБИЙСТВА'), 'hitsound': (6, 'ЗВУК УДАРА'),
    'hitparticle': (6, 'ЧАСТИЦЫ УДАРА'), 'elytra': (6, 'ЭЛИТРЫ'), 'confirm': (3, 'ПОДТВЕРЖДЕНИЕ'),
}

LIST = [*range(10, 17), *range(19, 26), *range(28, 35)]
SLOTS = {'main': [4, 10, 12, 14, 16, 19, 21, 23, 25, 29, 31, 33, 40, 49], 'confirm': [11, 13, 15]}
for _n in SCREENS:
    SLOTS.setdefault(_n, [4] + LIST + [45, 48, 49, 50, 53])

def well(d, x, y):
    d.rectangle((x, y, x + 17, y + 17), fill='#887A78')
    d.rectangle((x + 1, y + 1, x + 16, y + 16), fill='#C8BFB8')
    d.line((x + 1, y + 1, x + 16, y + 1), '#A29B99')
    d.line((x + 1, y + 1, x + 1, y + 16), '#A29B99')
    d.line((x + 2, y + 16, x + 16, y + 16), '#EAE1CF')
    d.line((x + 16, y + 2, x + 16, y + 16), '#EAE1CF')

def slots_layer(name):
    rows = SCREENS[name][0]
    img = Image.new('RGBA', (176, 18 + 18 * rows)); d = ImageDraw.Draw(img)
    for s in SLOTS[name]: well(d, 7 + 18 * (s % 9), 17 + 18 * (s // 9))
    px = img.load()
    if px[175, img.height - 1][3] == 0: px[175, img.height - 1] = (0, 0, 0, 1)  # ширина глифа 176
    return img

def header(label):
    img = Image.open(GUI / 'menu_header/free/main.png').convert('RGBA')
    px = img.load(); bg = px[12, 10]
    for y in range(5, 17):
        for x in range(8, img.width - 8): px[x, y] = bg
    width, points = pixfont.text_bitmap(label)
    assert width <= 140, (label, width, 'надпись не помещается')
    left = (img.width - width) // 2
    for x, y in points: px[left + x, 7 + y] = (0xFF, 0xF1, 0xD7, 255)
    return img

space = json.load(open(ROOT / 'assets/stormrise/font/menu/free/main.json', encoding='utf-8'))['providers'][0]
assert space['type'] == 'space'
(OUT / 'assets/stormrise/textures/gui/menu_header/design').mkdir(parents=True, exist_ok=True)
(OUT / 'assets/stormrise/textures/gui/slots/design').mkdir(parents=True, exist_ok=True)
(OUT / 'assets/stormrise/font/menu/design').mkdir(parents=True, exist_ok=True)
for name, (rows, label) in SCREENS.items():
    h = header(label)
    h.save(OUT / f'assets/stormrise/textures/gui/menu_header/design/{name}.png', optimize=True)
    slots_layer(name).save(OUT / f'assets/stormrise/textures/gui/slots/design/{name}.png', optimize=True)
    font = {'providers': [space,
        {'type': 'bitmap', 'file': f'stormrise:gui/common/frame_r{rows}.png', 'ascent': 36, 'height': 41 + 18 * rows, 'chars': [chr(0xE000)]},
        {'type': 'bitmap', 'file': f'stormrise:gui/slots/design/{name}.png', 'ascent': 13, 'height': 18 + 18 * rows, 'chars': [chr(0xE001)]},
        {'type': 'bitmap', 'file': f'stormrise:gui/menu_header/design/{name}.png', 'ascent': 17, 'height': 21, 'chars': [chr(0xE002)]}]}
    with open(OUT / f'assets/stormrise/font/menu/design/{name}.json', 'w', encoding='utf-8') as f:
        json.dump(font, f, indent=2)

# превью: кадр так, как сложит клиент (без проверки в игре)
def screen(name):
    rows = SCREENS[name][0]
    cv = Image.new('RGBA', (196, 41 + 18 * rows + 8), (84, 80, 86, 255))
    ox, oy = 10, 26
    cv.alpha_composite(Image.open(GUI / f'common/frame_r{rows}.png').convert('RGBA'), (ox - 6, oy - 23))
    cv.alpha_composite(Image.open(OUT / f'assets/stormrise/textures/gui/slots/design/{name}.png').convert('RGBA'), (ox, oy))
    cv.alpha_composite(Image.open(OUT / f'assets/stormrise/textures/gui/menu_header/design/{name}.png').convert('RGBA'), (ox + 9, oy - 4))
    return cv
shots = [screen(n) for n in ('main', 'theme', 'confirm', 'killeffect')]
W = sum(s.width for s in shots) + 12 * (len(shots) + 1); H = max(s.height for s in shots) + 24
sheet = Image.new('RGBA', (W, H), (40, 38, 42, 255)); x = 12
for s in shots:
    sheet.alpha_composite(s, (x, 12)); x += s.width + 12
sheet = sheet.resize((sheet.width * 3, sheet.height * 3), Image.NEAREST)
sheet.save(OUT / 'preview.png')
print('ok', len(SCREENS))
