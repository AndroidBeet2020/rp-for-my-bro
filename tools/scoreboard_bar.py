"""Вертикальная полоска скорборда (TAB sidebar): сегменты up1/mid1/down1.

Глифы \\ue003 (верх), \\ue006 (середина), \\ue019 (низ) из assets/minecraft/font/default.json.
Текстуры серые: TAB красит их цветом строки (&#FFB000 -> &#FFAA00), поэтому одна
текстура работает с любым цветом и с любой темой /design.

Рамка не меняется: холст 8x9, заняты столбцы 2..5 (как раньше) -> ширина глифа та же.
Свет сверху-слева: левый кант светлый, правый край — тень/обводка,
скруглённые концы, верх светлее, низ уходит в тень.

python3 -I tools/scoreboard_bar.py            # записать текстуры
python3 -I tools/scoreboard_bar.py --preview OLD_DIR OUT.png   # превью old/new
"""
import os, sys
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STICK = os.path.join(ROOT, 'assets/icons/textures/stick')
W, H, X0 = 8, 9, 1          # холст и первый занятый столбец

# яркость столбцов 1..5. Стиль эталона (ReallyWorld): плотная ровная полоска 5 px,
# концы срезаны на 1 px с каждой стороны, почти без градиента (кант на 1 px чуть темнее),
# цвет и ход по блоку задаёт TAB. Правый занятый столбец (5) прежний -> ширина глифа и текст те же.
_ = None
BASE = (246, 255, 255, 255, 238)
CAP = (_, 250, 255, 252, _)          # срез на конце
UP = [CAP] + [BASE] * 8
MID = [BASE] * 9
DOWN = [BASE] * 8 + [CAP]


def build(rows):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    px = im.load()
    for y, row in enumerate(rows):
        for i, v in enumerate(row):
            if v is not None: px[X0 + i, y] = (v, v, v, 255)
    return im


SEGMENTS = {'up1': UP, 'mid1': MID, 'down1': DOWN}


def write():
    for name, rows in SEGMENTS.items():
        p = os.path.join(STICK, f'{name}.png')
        build(rows).save(p); print(p)


# ------------------------------------------------------------------ превью
def preview(old_dir, out):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import tilekit as tk
    import pixfont as pf
    # недостающие в pixfont символы — только для превью
    pf.REG.update({
        'D': ['####.', '#...#', '#...#', '#...#', '#...#', '#...#', '####.'],
        'S': ['.####', '#....', '#....', '.###.', '....#', '....#', '####.'],
        'G': ['.####', '#....', '#....', '#..##', '#...#', '#...#', '.####'],
        'N': ['#...#', '##..#', '#.#.#', '#..##', '#...#', '#...#', '#...#'],
        'L': ['#....', '#....', '#....', '#....', '#....', '#....', '#####'],
        'Z': ['#####', '....#', '...#.', '..#..', '.#...', '#....', '#####'],
        '/': ['....#', '...#.', '...#.', '..#..', '.#...', '.#...', '#....'],
        '(': ['..#', '.#.', '#..', '#..', '#..', '.#.', '..#'],
        ')': ['#..', '.#.', '..#', '..#', '..#', '.#.', '#..'],
    })

    S = 4                                    # пикселей экрана на единицу GUI
    LINE = 9
    # строки скорборда из утверждённого конфига; seg: u/m/d или None
    LINES = [
        ('', None), ('НИК: ANDROIDBEET', 'u'), ('РАНГ: ТИТАН', 'm'), ('ТИР: HT3 (1284)', 'm'),
        ('КЛАН: НЕТ', 'd'), ('', None), ('МОНЕТЫ: 12.4K', 'u'), ('КРОНЫ: 350', 'm'),
        ('У/С: 41/12', 'm'), ('НАИГРАНО: 36Ч', 'd'), ('', None),
        ('СМЕНИТЬ ТЕМУ: /DESIGN', 'u'), ('САЙТ: STORMRISE.XYZ', 'd'), ('', None)]
    LINE_TINT = [(0xFF, 0xB0, 0x00), (0xFF, 0xAE, 0x00), (0xFF, 0xAC, 0x00), (0xFF, 0xAA, 0x00)]
    # для тем: тот же ход по блоку, но от цвета темы (если TAB красит полоску под тему)
    THEMES = [('storm', None), ('ice', (0x9B, 0xE8, 0xFF)), ('blood', (0xFF, 0x8A, 0x8A))]

    def tints(base):
        if base is None: return LINE_TINT
        return [tuple(int(c * k) for c in base) for k in (1.0, 0.985, 0.97, 0.955)]

    def load(d):
        return {k: Image.open(os.path.join(d, f'{n}.png')).convert('RGBA')
                for k, n in (('u', 'up1'), ('m', 'mid1'), ('d', 'down1'))}

    def tint(im, c):
        im = im.copy(); px = im.load()
        for y in range(im.height):
            for x in range(im.width):
                r, g, b, a = px[x, y]
                if a: px[x, y] = (r * c[0] // 255, g * c[1] // 255, b * c[2] // 255, a)
        return im

    def board(glyphs, base):
        tw = max(tk.text7_pts(t)[0] for t, _ in LINES) + 14
        bw, bh = tw, LINE * (len(LINES) + 1)
        img = Image.new('RGBA', (bw, bh), (0, 0, 0, 0))
        # фон строк (как у ванильного сайдбара), заголовок плотнее
        img.alpha_composite(Image.new('RGBA', (bw, LINE), (0, 0, 0, 102)), (0, 0))
        img.alpha_composite(Image.new('RGBA', (bw, bh - LINE), (0, 0, 0, 77)), (0, LINE))
        t = 'MC.STORMRISE.XYZ'
        tk.draw_text7(img, t, (bw - tk.text7_pts(t)[0]) // 2, 1, (0xFF, 0xD5, 0x00), (0x40, 0x35, 0x00))
        big = img.resize((bw * S, bh * S), Image.NEAREST)
        cols = tints(base); k = 0
        for i, (text, seg) in enumerate(LINES):
            top = LINE * (i + 1)
            if seg:
                g = tint(glyphs[seg], cols[k % 4]); k = 0 if seg == 'd' else k + 1
                # как в игре: текстура 9px растянута на height 10, ascent 8 от базовой линии 7
                gh = 10 * S; gw = round(g.width * gh / g.height)
                gs = g.resize((gw, gh), Image.NEAREST)
                big.alpha_composite(gs, (0, (top + 7 - 8) * S))
            if text:
                line = Image.new('RGBA', (bw, LINE), (0, 0, 0, 0))
                key, val = (text.split(': ', 1) + [''])[:2] if ': ' in text else (text, '')
                w = tk.draw_text7(line, key + ':', 10, 1, (0xFF, 0xF3, 0xDC), (0x3F, 0x3C, 0x37))
                if val: tk.draw_text7(line, val, 10 + w + 4, 1, (0xFF, 0xD5, 0x00), (0x40, 0x35, 0x00))
                big.alpha_composite(line.resize((bw * S, LINE * S), Image.NEAREST), (0, top * S))
        return big

    old, new = load(old_dir), load(STICK)
    cells = []
    for name, base in THEMES:
        cells.append((f'{name} — было', board(old, base)))
        cells.append((f'{name} — стало', board(new, base)))
    cw, ch = cells[0][1].size
    pad, head = 24, 40
    sheet = Image.new('RGBA', (pad + len(cells) * (cw + pad), head + ch + pad + 240), (0, 0, 0, 255))
    # фон-«мир»: небо и трава, чтобы видеть полупрозрачность
    px = sheet.load()
    for y in range(sheet.height):
        t = y / sheet.height
        c = (int(120 + 40 * t), int(165 + 20 * t), int(220 - 30 * t)) if t < .62 else (88, 130, 60)
        for x in range(sheet.width): px[x, y] = c + (255,)
    for i, (label, im) in enumerate(cells):
        x = pad + i * (cw + pad)
        lab = Image.new('RGBA', (cw // 3, 12), (0, 0, 0, 0))
        tk.draw_text7(lab, label.upper().replace('—', '-').replace('/', ' '), 0, 2, (255, 255, 255), (30, 30, 30))
        sheet.alpha_composite(lab.resize((lab.width * 3, 36), Image.NEAREST), (x, 2))
        sheet.alpha_composite(im, (x, head))
    # крупный план сегментов: было / стало (белая текстура и с цветом #FFB000)
    zx = pad; zy = head + ch + pad + 30
    for nm, d in (('БЫЛО', old), ('СТАЛО', new)):
        lab = Image.new('RGBA', (60, 12), (0, 0, 0, 0))
        tk.draw_text7(lab, nm, 0, 2, (255, 255, 255), (30, 30, 30))
        sheet.alpha_composite(lab.resize((180, 36), Image.NEAREST), (zx, zy - 30))
        for col in ((255, 255, 255), (0xFF, 0xB0, 0x00)):
            for k in 'umd':
                g = tint(d[k], col).resize((8 * 18, 9 * 18), Image.NEAREST)
                sheet.alpha_composite(g, (zx, zy)); zx += 8 * 18 - 40
            zx += 60
        zx += 80
    sheet.convert('RGB').save(out); print(out)


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == '--preview':
        preview(sys.argv[2], sys.argv[3])
    else:
        write()
