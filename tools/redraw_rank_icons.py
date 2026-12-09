"""Apply rank icon style A + '|' separator to every rank/*.png (7 px tall, white letter mask).
python3 -I tools/redraw_rank_icons.py [--dry]"""
import os, sys
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rank_variants as rv
files = sorted(f for f in os.listdir(rv.RANK) if f.endswith('.png'))
COLORS = {   # saturated plate colours for the colour variants (menu: Цвет префикса)
    'white': (214, 218, 232), 'gray': (140, 146, 160), 'yellow': (245, 190, 0), 'orange': (255, 122, 0),
    'lime': (88, 214, 28), 'aqua': (0, 196, 214), 'blue': (38, 110, 235), 'pink': (240, 70, 150),
    'red': (225, 34, 40), 'purple': (150, 70, 240), 'gold': (232, 150, 0), 'mint': (40, 200, 130)}
done, skipped, nosep = 0, [], []
for f in files:
    n = f[:-4]; im = Image.open(os.path.join(rv.RANK, f)).convert('RGBA')
    if im.height != 7: skipped.append(f); continue
    try:
        new, sx = rv.var_a_sep(n, COLORS.get(n.rsplit('_', 1)[-1]) if '_' in n else None)
    except Exception as e:
        skipped.append(f + ' ' + str(e)); continue
    if sx is None: nosep.append(f)
    if new.size != im.size: skipped.append(f + ' size'); continue
    if '--dry' not in sys.argv: new.save(os.path.join(rv.RANK, f))
    done += 1
print('done', done, 'skipped', skipped, 'no separator', nosep)
