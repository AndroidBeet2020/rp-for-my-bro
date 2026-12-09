"""Apply rank icon style A + '|' separator to every rank/*.png (7 px tall, white letter mask).
python3 -I tools/redraw_rank_icons.py [--dry]"""
import os, sys
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rank_variants as rv
files = sorted(f for f in os.listdir(rv.RANK) if f.endswith('.png'))
done, skipped, nosep = 0, [], []
for f in files:
    n = f[:-4]; im = Image.open(os.path.join(rv.RANK, f)).convert('RGBA')
    if im.height != 7: skipped.append(f); continue
    try:
        new, sx = rv.var_a_sep(n)
    except Exception as e:
        skipped.append(f + ' ' + str(e)); continue
    if sx is None: nosep.append(f)
    if new.size != im.size: skipped.append(f + ' size'); continue
    if '--dry' not in sys.argv: new.save(os.path.join(rv.RANK, f))
    done += 1
print('done', done, 'skipped', skipped, 'no separator', nosep)
