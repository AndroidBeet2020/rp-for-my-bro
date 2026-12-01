"""Превью меню композицией слоёв шрифта (как в игре, без проверки клиентом).
python3 -I preview_menu.py <BMenu dir> <out dir> [id ...]"""
import sys, os, re, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image
import compose

BM, OUTD = sys.argv[1], sys.argv[2]
want = set(sys.argv[3:])
os.makedirs(OUTD, exist_ok=True)
for rel in sorted(want or ['main/menu', 'kits/main', 'free/main', 'free/second', 'donate/main', 'donate/groups', 'shop/crown']):
    s = open(f'{BM}/menu/{rel}.yml', encoding='utf-8').read()
    size = int(re.search(r'^size: (\d+)', s, re.M).group(1)); rows = size // 9
    title = re.search(r'^title: (.*)$', s, re.M).group(1).strip('"')
    layers = compose.parse_title(title, rel)
    W, H = 200, 41 + 18 * rows + 30
    cv = Image.new('RGBA', (W, H), (110, 110, 110, 255)); ox, oy = 12, 30
    for x, y, im, ch in layers: cv.alpha_composite(im, (ox + x, oy + y))
    out = f'{OUTD}/{rel.replace("/", "_")}.png'
    cv.resize((W * 4, H * 4), Image.NEAREST).save(out); print(out)
