"""Логотип StormRise (escape/tab/sidebar) в янтарной палитре: перекраска по палитре, форма букв прежняя.

python3 -I tools/logo_amber.py [--preview OUT.png]
"""
import os, sys
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.path.join(ROOT, 'assets/icons/textures/logo')
def hx(s): return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4)) + (255,)
MAP = {  # старый синий/фиолетовый ряд -> янтарь, белое «RISE» -> крем
    (200, 248, 255): 'FFF0B8', (110, 220, 255): 'FFD500', (120, 160, 255): 'FFB21A',
    (160, 125, 250): 'F09A00', (62, 40, 150): 'C07000', (28, 16, 78): '7A4300',
    (8, 10, 26): '24140A', (20, 20, 26): '2E1A0C',
    (255, 255, 255): 'FFF8EA', (236, 238, 242): 'FFF3DC', (214, 218, 226): 'F2E2BE',
    (190, 196, 206): 'DDC99B', (120, 126, 140): '8E7A55', (70, 74, 86): '4A3A24',
}
NAMES = ('escape', 'tab', 'sidebar')


def recolor(src):
    im = src.convert('RGBA'); px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            if a and (r, g, b) in MAP: px[x, y] = hx(MAP[(r, g, b)])
            elif a: raise SystemExit(f'unknown color {(r, g, b)} at {x},{y}')
    return im


if __name__ == '__main__':
    if '--preview' in sys.argv:
        out = sys.argv[sys.argv.index('--preview') + 1]
        o = Image.new('RGBA', (243 * 3 * 2 + 30, 3 * 36 * 3 + 40), (60, 60, 66, 255))
        for i, n in enumerate(NAMES):
            old = Image.open(f'{DIR}/{n}.png').convert('RGBA'); new = recolor(old)
            o.alpha_composite(old.resize((729, 108), Image.NEAREST), (0, i * 118))
            o.alpha_composite(new.resize((729, 108), Image.NEAREST), (759, i * 118))
        o.save(out)
    else:
        for n in NAMES:
            p = f'{DIR}/{n}.png'; recolor(Image.open(p)).save(p)
