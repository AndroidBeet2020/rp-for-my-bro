#!/usr/bin/env python3
"""Перерисовывает все меню (кроме shop:main и else:confirm) в стиле магазина StormRise.

Запуск:  python3 -I tools/gen_menu_art.py <папка plugins/BMenu/menu> <корень рп>
Делает: общие рамки gui/common/frame_r{3,5,6}.png, заголовки gui/menu_header/<ns>/<name>.png,
перекрашивает клетки слотов gui/slots/**, переписывает шрифты font/menu/** и title в yml.
"""
import sys, re, glob, json, os
from PIL import Image, ImageDraw, ImageFont

MENU_DIR, RP = sys.argv[1], sys.argv[2]
ST = f'{RP}/assets/stormrise'
TEX = f'{ST}/textures/gui'
SKIP = ('shop/main.yml', 'else/confirm.yml')

FILL = (221, 207, 192, 255)
BANNER = (56, 55, 67, 255)
TEXT = (255, 241, 215, 255)
SHADOW = (40, 36, 49, 255)

# ---------- рамки ----------
shop = Image.open(f'{TEX}/shop/main/frame.png').convert('RGBA')
os.makedirs(f'{TEX}/common', exist_ok=True)
def make_frame(rows):
    H = 41 + 18 * rows
    out = Image.new('RGBA', (shop.width, H), (0, 0, 0, 0))
    for y in range(H):
        if y < 41: ys = y
        elif y >= H - 5: ys = 126 + (y - (H - 5))
        else: ys = 60
        for x in range(shop.width):
            if y < 41 or x < 12 or x > 175: src = (x, ys)
            else: src = (40, ys)
            out.putpixel((x, y), shop.getpixel(src))
    out.save(f'{TEX}/common/frame_r{rows}.png')
    return H
FRAME_H = {r: make_frame(r) for r in (3, 5, 6)}

# ---------- клетки слотов ----------
def restyle_slots(path):
    im = Image.open(path).convert('RGBA')
    out = Image.new('RGBA', im.size, (0, 0, 0, 0))
    n = 0
    for cy in range((im.height - 17) // 18):
        for cx in range(9):
            x0, y0 = 7 + 18 * cx, 17 + 18 * cy
            if im.getpixel((x0 + 9, y0 + 9))[3] == 0: continue
            n += 1
            for dy in range(18):
                for dx in range(18):
                    if dx in (0, 17) or dy in (0, 17): c = (136, 122, 120)
                    elif dx == 1 or dy == 1: c = (162, 155, 153)
                    elif dx == 16 or dy == 16: c = (234, 225, 207)
                    else: c = (200, 191, 184)
                    out.putpixel((x0 + dx, y0 + dy), c + (255,))
    out.save(path)
    return n

# ---------- заголовок ----------
hdr = Image.open(f'{TEX}/shop/main/header.png').convert('RGBA')
FONT = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf', 9)
def make_header(text, dest):
    im = hdr.copy()
    for y in range(5, 15):
        for x in range(6, 152): im.putpixel((x, y), BANNER)
    t = text.upper()
    mask = Image.new('L', (200, 20), 0); d = ImageDraw.Draw(mask); d.fontmode = '1'
    d.text((2, 2), t, font=FONT, fill=255)
    bb = mask.getbbox(); mask = mask.crop(bb)
    w, h = mask.size
    if w > 140: raise SystemExit(f'заголовок слишком длинный: {text!r} ({w}px)')
    ox = 6 + (146 - w) // 2; oy = 6
    for y in range(h):
        for x in range(w):
            if mask.getpixel((x, y)) > 128:
                if im.getpixel((ox + x + 1, oy + y + 1)) == BANNER: im.putpixel((ox + x + 1, oy + y + 1), SHADOW)
    for y in range(h):
        for x in range(w):
            if mask.getpixel((x, y)) > 128: im.putpixel((ox + x, oy + y), TEXT)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    im.save(dest)

# ---------- меню ----------
done_slots = set(); report = []
for f in sorted(glob.glob(f'{MENU_DIR}/*/*.yml')):
    rel = os.path.relpath(f, MENU_DIR)
    if rel.startswith(('_shared', 'debug')) or rel in SKIP: continue
    s = open(f, encoding='utf-8').read()
    m = re.search(r'^title: "(.*)"[ \t]*$', s, re.M)
    size = int(re.search(r'^size: (\d+)', s, re.M).group(1))
    t = m.group(1)
    fontname = re.search(r'<font:stormrise:menu/([^>]+)>', t).group(1)
    text = re.sub(r'<font[^>]*>.*?</font>', '', t)
    text = re.sub(r'&#[0-9A-Fa-f]{6}|&.', '', text).strip()
    rows = size // 9
    ns, name = rel[:-4].split('/')
    jpath = f'{ST}/font/menu/{fontname}.json'
    j = json.load(open(jpath, encoding='utf-8'))
    space = [p for p in j['providers'] if p['type'] == 'space'][0]
    slots = [p for p in j['providers'] if p['type'] == 'bitmap' and '/slots/' in p['file']][0]
    spath = f"{TEX}/{slots['file'].split(':')[1][len('gui/'):]}"
    if spath not in done_slots:
        restyle_slots(spath); done_slots.add(spath)
    make_header(text, f'{TEX}/menu_header/{ns}/{name}.png')
    j['providers'] = [space,
        {'type': 'bitmap', 'file': f'stormrise:gui/common/frame_r{rows}.png', 'ascent': 36, 'height': FRAME_H[rows], 'chars': ['']},
        {'type': 'bitmap', 'file': slots['file'], 'ascent': slots['ascent'], 'height': slots['height'], 'chars': ['']},
        {'type': 'bitmap', 'file': f'stormrise:gui/menu_header/{ns}/{name}.png', 'ascent': 17, 'height': 21, 'chars': ['']}]
    json.dump(j, open(jpath, 'w', encoding='utf-8'), indent=2, ensure_ascii=True)
    new_title = ('title: "&f<font:stormrise:menu/%s>\\uF804\\uF803\\uF801\\uE000\\uF808\\uF806\\uF804\\uF803\\uF802'
                 '\\uE002\\uF808\\uF806\\uF804\\uF801\\uE001</font>"') % fontname
    s = s[:m.start()] + new_title + s[m.end():]
    open(f, 'w', encoding='utf-8').write(s)
    report.append((rel, size, text))
print(len(report), 'меню перерисовано,', len(done_slots), 'текстур слотов')
