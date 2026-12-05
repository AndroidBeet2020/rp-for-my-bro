"""Исправление мелких подписей в free/main, free/second, donate/groups: буквы к, и, х, м в мелком шрифте
не путаются с «н», подписи не заходят на контур (убираются только безопасные межбуквенные пробелы).
Меню перегенерируются тем же путём, что reletter_menus.draw_legacy_cards; плашка «Назад» берётся из текущей текстуры.
Цены привилегий — PRICES ниже (в конфиге BMenu: _shared/items/donate.yml).

python3 -I fix_legacy_captions.py"""
import sys, os
import tempfile
T=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,T)
FIX=True
PRICES=[49,99,129,199,269,300,389,469,519,899,599,499,1199]
BM=tempfile.mkdtemp(); os.makedirs(f'{BM}/menu/_shared/items')
open(f'{BM}/menu/_shared/items/donate.yml','w',encoding='utf-8').write(''.join(
    f"donate-groups-item-{i+1}: &x\n  name: '&#FFFFFF{p} ₽'\n" for i,p in enumerate(PRICES)))
from functools import partial
from PIL import Image
import reletter_menus as RL
args=sys.argv; sys.argv=['redesign_tiles.py',BM,str(RL.art.ROOT)]
import redesign_tiles as legacy
sys.argv=args
legacy.read_menu=lambda rel:(None,None)
legacy.save_menu=lambda *a,**k:None
if FIX:
    RL.NARROW['к']='2:#.#|##.|#..|##.|#.#'
    RL.NARROW['м']='2:#...#|##.##|#.#.#|#.#.#|#...#'
    RL.NARROW['и']='2:#..#|#.##|##.#|##.#|#..#'
    RL.NARROW['х']='2:#..#|.##.|.##.|.##.|#..#'
    _letters=RL.art.letters
    def smart_points(label, max_width):
        # обычный интервал; если не влезает — убираем пробелы только там, где буквы не слипаются
        w, pts = _letters(label, RL.NARROW)
        if w > max_width:
            glyphs=[]; x=0
            for ch in label:
                if ch==' ': glyphs.append(None); continue
                top,g=RL.NARROW[ch].split(':'); rows=g.split('|'); t=int(top)
                ink=[(a,b+t) for b,r in enumerate(rows) for a,c in enumerate(r) if c=='#']
                glyphs.append((max(map(len,rows)),ink))
            def score(i):
                a,b=glyphs[i],glyphs[i+1]
                if a is None or b is None: return 99
                ra={y for x,y in a[1] if x==a[0]-1}; lb={y for x,y in b[1] if x==0}
                return len(ra&lb)*10+len({y+d for y in ra for d in(-1,1)}&lb)
            gaps=sorted(range(len(glyphs)-1),key=score)
            safe=[i for i in gaps if score(i)<10]
            need=w-max_width
            if len(safe)<need: need=w-(max_width+1)      # одна колонка запаса до чёрного контура
            drop=set(safe[:need])
            assert len(drop)==need,(label,need,safe)
            pts=[];x=0
            for i,g in enumerate(glyphs):
                if g is None: x+=3
                else:
                    pts+=[(x+a,b) for a,b in g[1]]; x+=g[0]+(0 if i in drop else 1)
            w=x-1
        assert w <= max_width+1,(label,w)
        rows=(0,1,1,2,3,3,4,5,5)
        return w,{(x,rows[y]) for x,y in pts}
    RL.compact_points=smart_points
    legacy.draw_tiny=partial(RL.draw_legacy_caption,max_width=31)
else:
    legacy.draw_tiny=RL.draw_legacy_caption
legacy.draw_text7=partial(RL.draw_legacy_caption,compact=False)
GUI=RL.art.GUI
for name,gen in (('free/main',partial(legacy.do_free,'free/main')),('free/second',partial(legacy.do_free,'free/second')),('donate/groups',legacy.do_donate_groups)):
    new,_=gen()
    cur=Image.open(GUI/f'slots/{name}.png').convert('RGBA')
    out=cur.copy(); o,n,c=out.load(),new.load(),cur.load()
    # плитки — из новой отрисовки, всё вне плиток (прозрачное в new) — из текущей текстуры
    for y in range(out.height):
        for x in range(out.width):
            if n[x,y][3] and not (61<=x<=118 and y>=106):   # 61..118 × 106+ — плашка «Назад»
                o[x,y]=n[x,y]
    assert out.getbbox()==cur.getbbox(),name
    out.save(GUI/f'slots/{name}.png',optimize=True); print(name,'ok')
