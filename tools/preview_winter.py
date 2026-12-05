#!/usr/bin/env python3
"""Превью зимних меню как в игре (без клиента): ванильный сундук N рядов + слой шрифта.
python3 -I preview_winter.py <gui dir> <out.png> [--items=<item dir>] [меню ...]"""
import sys, os, json
from PIL import Image, ImageDraw
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROWS = {'menu': 5, 'advent': 6, 'advent_day': 3, 'shop': 6, 'pass_levels': 6, 'pass_quests': 6, 'pass_premium': 4}
TITLE = 'Зимний ивент'


def vanilla(n):
    """ванильный фон сундука: серый, слоты, подписи не рисуем"""
    h = 114 + 18 * n
    im = Image.new('RGBA', (176, h), (198, 198, 198, 255)); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 175, h - 1], outline=(0, 0, 0, 255))
    d.line([(1, 1), (174, 1)], fill=(255, 255, 255, 255)); d.line([(1, 1), (1, h - 2)], fill=(255, 255, 255, 255))
    d.line([(1, h - 2), (174, h - 2)], fill=(85, 85, 85, 255)); d.line([(174, 1), (174, h - 2)], fill=(85, 85, 85, 255))
    def slot(x, y):
        d.rectangle([x, y, x + 17, y + 17], fill=(139, 139, 139, 255))
        d.line([(x, y), (x + 16, y)], fill=(55, 55, 55, 255)); d.line([(x, y), (x, y + 16)], fill=(55, 55, 55, 255))
        d.line([(x + 1, y + 17), (x + 17, y + 17)], fill=(255, 255, 255, 255)); d.line([(x + 17, y + 1), (x + 17, y + 17)], fill=(255, 255, 255, 255))
    for r in range(n):
        for c in range(9): slot(7 + 18 * c, 17 + 18 * r)
    top = 18 * n + 30
    for r in range(3):
        for c in range(9): slot(7 + 18 * c, top + 18 * r)
    for c in range(9): slot(7 + 18 * c, top + 58)
    return im


def font_layer(gdir, name):
    im = Image.open(os.path.join(gdir, f'{name}.png')).convert('RGBA')
    # новые фоны: высота 41+18N, ascent 36; старые — ascent 23
    return im, (36 if im.height == 41 + 18 * ROWS[name] else 23)


# примерная раскладка предметов (как на скрине владельца), только для превью
ITEMS = {
    'menu': {(4, 1): 'snowflake', (4, 2): 'frost_shard', (4, 3): 'btn_season',
             (1, 4): 'btn_stash', (3, 4): 'btn_boss', (5, 4): 'btn_newyear', (7, 4): 'btn_quests'},
    'advent': {(0, 0): 'btn_back', (7, 0): 'btn_star', (8, 0): 'btn_info',
               (0, 1): 'adv_open_blue', (3, 1): 'adv_open_red', (6, 1): 'adv_open_green', (0, 2): 'adv_missed',
               (3, 2): 'adv_ready', (4, 2): 'adv_tomorrow'},
    'advent_day': {(1, 1): 'snowflake', (2, 1): 'frost_shard', (3, 1): 'ice_key', (0, 2): 'btn_back', (4, 2): 'btn_claim', (8, 2): 'btn_info'},
    'shop': {(1, 1): 'snowflake', (2, 1): 'frost_shard', (3, 1): 'ice_key', (4, 1): 'btn_season', (5, 1): 'snow_pile',
             (0, 5): 'btn_prev', (8, 5): 'btn_next', (4, 5): 'btn_back'},
    'pass_levels': {(1, 1): 'box_claimed', (2, 1): 'box_ready', (3, 1): 'box_tomorrow', (4, 1): 'box_tomorrow',
                    (1, 2): 'cell_done', (2, 2): 'cell_current', (3, 2): 'cell_empty', (4, 2): 'cell_empty',
                    (1, 3): 'box_locked', (2, 3): 'box_locked', (3, 3): 'box_big', (0, 5): 'btn_prev', (8, 5): 'btn_next'},
    'pass_quests': {(2, 1): 'quest_done', (3, 1): 'btn_quests', (4, 1): 'quest_lock', (2, 3): 'btn_quests', (3, 3): 'quest_lock',
                    (0, 5): 'btn_back', (4, 5): 'clock', (8, 5): 'btn_info'},
    'pass_premium': {(2, 1): 'gift_none', (4, 1): 'btn_star', (7, 1): 'box_big', (0, 3): 'btn_back', (8, 3): 'btn_claim'},
}


def render(gdir, name, tfont=None, idir=None):
    n = ROWS[name]
    layer, asc = font_layer(gdir, name)
    pad = 40
    W, H = 176 + 2 * pad, 114 + 18 * n + 2 * pad
    cv = Image.new('RGBA', (W, H), (52, 60, 72, 255))
    cv.alpha_composite(vanilla(n), (pad, pad))
    # глиф: верх = y_текста(6) + 7 - ascent (в координатах GUI), x = 0
    y0 = 6 + 7 - asc
    cv.alpha_composite(layer, (pad, pad + y0))
    if tfont:
        tfont(cv, pad + 8, pad + 6)
    if idir:
        for (c, r), it in ITEMS.get(name, {}).items():
            p = os.path.join(idir, it + '.png')
            if not os.path.exists(p): continue
            ic = Image.open(p).convert('RGBA').crop((0, 0, 16, 16))
            cv.alpha_composite(ic, (pad + 8 + 18 * c, pad + 18 + 18 * r))
    return cv


if __name__ == '__main__':
    gdir, out = sys.argv[1], sys.argv[2]
    idir = None
    args = sys.argv[3:]
    if args and args[0].startswith('--items='): idir = args[0].split('=', 1)[1]; args = args[1:]
    names = args or list(ROWS)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import tilekit as T
    def title(cv, x, y):
        T.draw_text7(cv, 'ЗИМНИЙ ИВЕНТ', x + 8, y, (0xFF, 0xF1, 0xD7), (63, 63, 63))
    if os.environ.get('NOTITLE'): title = None
    ims = [render(gdir, n, title, idir) for n in names]
    S = 3
    sheet = Image.new('RGBA', (sum(i.width for i in ims), max(i.height for i in ims)), (52, 60, 72, 255))
    x = 0
    for i in ims: sheet.alpha_composite(i, (x, 0)); x += i.width
    sheet.resize((sheet.width * S, sheet.height * S), Image.NEAREST).convert('RGB').save(out); print(out)
