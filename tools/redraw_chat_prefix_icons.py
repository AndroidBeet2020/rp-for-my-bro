"""Chat prefix icons: global G (\\ue037, chat/g.png) and local L (\\ue036, chat/l.png), 9x9.
Soft StormRise style: rounded tile, light top-left edge, darker bottom-right, short letter shadow, no black blocks.
python3 -I tools/redraw_chat_prefix_icons.py [OUT_DIR]   (default: assets/icons/textures/chat)"""
import os, sys
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'assets/icons/textures/chat')
def h(s): s = s.lstrip('#'); return tuple(int(s[i:i+2], 16) for i in (0, 2, 4))
def mix(a, b, t): return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))
LETTER = {   # exactly the old letter shapes (5x5 at x2..6, y2..6)
    'g': ['.####', '##...', '##.##', '##.##', '.####'],
    'l': ['##...', '##...', '##...', '##.##', '#####'],
}
THEME = {   # outline, light, mid, dark, letter, letter shadow  (blue family like the old tiles)
    'g': (h('#0A0C1E'), h('#7FE3FF'), h('#8FB8FD'), h('#A79BFA'), h('#F2FAFF'), None),
    'l': (h('#0A0C1E'), h('#58C4E6'), h('#6E8EDB'), h('#8678D2'), h('#F2FAFF'), None),
}
def draw(k):
    ol, lt, md, dk, lc, sh = THEME[k]
    im = Image.new('RGBA', (9, 9), (0, 0, 0, 0)); px = im.load()
    for y in range(9):
        for x in range(9):
            if min(x, 8 - x) == 0 and min(y, 8 - y) == 0: continue
            if x in (0, 8) or y in (0, 8): px[x, y] = ol + (255,); continue
            t = ((x - 1) + (y - 1)) / 12
            c = mix(lt, md, t * 2) if t < .5 else mix(md, dk, (t - .5) * 2)
            if x == 1 or y == 1: c = mix(c, lt, .5)
            px[x, y] = c + (255,)
    rows = LETTER[k]
    for dy, r in enumerate(rows):          # shadow first
        for dx, ch in enumerate(r):
            if ch == '#':
                x, y = 2 + dx + 1, 2 + dy + 1
                if sh and x <= 7 and y <= 7 and rows[dy][dx + 1:dx + 2] != '#' and (dy + 1 >= 5 or rows[dy + 1][dx:dx + 1] != '#'):
                    px[x, y] = sh + (255,)
    for dy, r in enumerate(rows):          # letter on top
        for dx, ch in enumerate(r):
            if ch == '#':
                c = lc
                px[2 + dx, 2 + dy] = c + (255,)
    return im
if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    for k in 'gl': draw(k).save(os.path.join(OUT, k + '.png'))
