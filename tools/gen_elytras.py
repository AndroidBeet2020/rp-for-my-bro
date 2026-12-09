#!/usr/bin/env python3
"""Рисует элитры StormProfile из ванильных текстур 1.21.4 (перекраска по яркости).
Для каждого id из design.yml: крыло (entity/equipment/wings), иконка (item), модель, items-определение, equipment.
Использование: python3 -I tools/gen_elytras.py <папка-результат>  (внутри будет assets/...)"""
import json, os, random, sys, yaml
from PIL import Image
OUT = sys.argv[1]
SRC = '/tmp/ely'  # wings.png 64x32, item.png 16x16 из minecraft-assets 1.21.4
cat = yaml.safe_load(open('/home/claude/StormProfile/src/main/resources/design.yml', encoding='utf-8'))['elytras']

def H(h): h = h.lstrip('#'); return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))
# палитры: тень, тело, свет (+ метка узора)
P = {
 'slime': ('1F7A22', '4FD13A', 'B8FF8A', 'blobs'),
 'red_sandstone': ('7A2E12', 'C0592A', 'E8955A', 'strata'),
 'swamp': ('1F2E14', '4A5E22', '7A8A3A', 'moss'),
 'sandstone': ('A88A52', 'DCC48A', 'F5E8B8', 'strata'),
 'seawater': ('0B3D6B', '1E8FB5', '7FE0E0', 'waves'),
 'soil': ('2E1C10', '6B4423', '9A6B3C', 'speck'),
 'crimson_leaf': ('4A0A18', 'A0182E', 'E04A5A', 'veins'),
 'lime': ('3F7F0A', '8FE01C', 'E4FF7A', None),
 'azure': ('0A3A8F', '2E7CF0', '9FD0FF', None),
 'sun': ('B85A00', 'FFB000', 'FFF08A', 'rays'),
 'cockroach': ('1E1008', '5A3010', 'A8651F', 'shell'),
 'leaves': ('1A4A14', '3E9A2C', '9BE066', 'veins'),
 'netherite': ('1A1618', '3F383C', '7A6E72', 'plates'),
 'gilded_blackstone': ('0E0C12', '2A2630', '55505E', 'gold'),
 'fly': ('0C1218', '2C3E48', '6FD6C0', 'shell'),
 'stone': ('4A4A4A', '868686', 'C4C4C4', 'speck'),
 'sandy': ('8C6A2A', 'D8B45A', 'FFE9A0', 'speck'),
 'pikmin': ('8A1456', 'E8408C', 'FFB0D8', 'veins'),
 'dragonfly': ('055A66', '12C0C8', 'C0FFF4', 'veins'),
 'jellyfish': ('3A1A7A', 'A04CE0', 'F0B8FF', 'waves'),
 'elven': ('1F5A3A', 'E8E0B0', 'FFFFFF', 'gold'),
}

def lum(c): return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]

def ramp(dark, mid, light, t):
    t = max(0.0, min(1.0, t))
    a, b, u = (dark, mid, t * 2) if t < .5 else (mid, light, (t - .5) * 2)
    return tuple(round(a[i] + (b[i] - a[i]) * u) for i in range(3))

def recolor(img, pal, seed, strength):
    img = img.convert('RGBA'); px = img.load(); w, h = img.size
    ls = [lum(px[x, y]) for y in range(h) for x in range(w) if px[x, y][3]]
    lo, hi = min(ls), max(ls); span = max(1, hi - lo)
    d, m, l, pat = H(pal[0]), H(pal[1]), H(pal[2]), pal[3]
    rnd = random.Random(seed)
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if not a: continue
            t = (lum((r, g, b)) - lo) / span
            if pat in ('speck', 'moss', 'blobs'):
                t += (rnd.random() - .5) * strength
            elif pat == 'strata':
                t += (((y // 2) % 3) - 1) * .07 * strength * 4
            elif pat == 'waves':
                t += ((x + y * 2) % 6 < 2) * .12
            elif pat == 'veins':
                t += (((x * 3 + y) % 7 == 0) * .22) - (((x + y * 3) % 9 == 0) * .12)
            elif pat == 'plates':
                t += (((x // 4 + y // 4) % 2) * .12) - .06
            elif pat == 'shell':
                t += (((x * 2 + y) % 8 < 2) * .16) - .04
            elif pat == 'rays':
                t += (((x - y) % 6 == 0) * .22)
            c = ramp(d, m, l, t)
            if pat == 'gold' and rnd.random() < .08: c = H('FFD500')
            px[x, y] = (*c, a)
    return img

def w(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'w', encoding='utf-8').write(text)

wings = Image.open(f'{SRC}/wings.png'); item = Image.open(f'{SRC}/item.png')
A = os.path.join(OUT, 'assets/stormrise')
for i, eid in enumerate(cat):
    pal = P[eid]
    os.makedirs(f'{A}/textures/entity/equipment/wings/elytra', exist_ok=True)
    os.makedirs(f'{A}/textures/item/elytra', exist_ok=True)
    recolor(wings, pal, i + 1, .30).save(f'{A}/textures/entity/equipment/wings/elytra/{eid}.png')
    recolor(item, pal, i + 101, .22).save(f'{A}/textures/item/elytra/{eid}.png')
    w(f'{A}/models/item/elytra/{eid}.json', json.dumps({'parent': 'minecraft:item/generated', 'textures': {'layer0': f'stormrise:item/elytra/{eid}'}}, indent=2) + '\n')
    w(f'{A}/items/elytra/{eid}.json', json.dumps({'model': {'type': 'minecraft:model', 'model': f'stormrise:item/elytra/{eid}'}}, indent=2) + '\n')
    w(f'{A}/equipment/elytra/{eid}.json', json.dumps({'layers': {'wings': [{'texture': f'stormrise:elytra/{eid}', 'use_player_texture': False}]}}, indent=2) + '\n')
print('elytras', len(cat))
