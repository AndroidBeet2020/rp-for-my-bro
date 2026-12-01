"""Умная «Назад»: есть предыдущее меню — вернуться, иначе открыть родительское меню раздела.
python3 -I smartback.py <BMenu/menu dir>"""
import sys, re, glob
base = sys.argv[1]
PARENT = {'kits:main': 'main:menu', 'enchants:main': 'main:menu', 'crafts:main': 'main:menu', 'donate:main': 'main:menu',
          'free:main': 'main:menu', 'free:second': 'free:main', 'donate:groups': 'donate:main', 'main:help': 'main:menu',
          'main:salary': 'main:menu', 'main:titles': 'main:menu', 'main:titles2': 'main:titles', 'main:warps': 'main:menu',
          'shop:crown': 'shop:main', 'shop:server': 'shop:main', 'shop:exchange': 'shop:server',
          'shop:premium_kits_razor': 'shop:premium_kits', 'shop:bubenchik': 'shop:balls', 'shop:shars': 'shop:balls'}
def parent(i):
    if i in PARENT: return PARENT[i]
    ns = i.split(':')[0]
    return {'kits': 'kits:main', 'enchants': 'enchants:main', 'crafts': 'crafts:main', 'shop': 'shop:crown', 'main': 'main:menu'}.get(ns, 'main:menu')
p = f'{base}/_shared/common.yml'
c = open(p, encoding='utf-8').read()
old = "      - sound: ui.button.click\n      - back_or_close: ''\n  back: &back\n"
new = ("      - sound: ui.button.click\n      - if: '{has_back_menu} == true'\n        do:\n          - back_or_close: ''\n"
       "        else:\n          - open: '{BACK_MENU}'\n  back: &back\n")
if old in c: c = c.replace(old, new, 1); open(p, 'w', encoding='utf-8').write(c)
n = 0
for f in glob.glob(f'{base}/*/*.yml'):
    if '/_shared/' in f or '/bauc/' in f: continue
    s = open(f, encoding='utf-8').read()
    if '*back-plate' not in s or re.search(r'^  BACK_MENU:', s, re.M): continue
    i = re.search(r"^id: '([^']+)'", s, re.M).group(1)
    s = re.sub(r'(?m)^(title: .*)$', lambda m: m.group(1) + f"\nargs:\n  BACK_MENU: '{parent(i)}'", s, count=1)
    open(f, 'w', encoding='utf-8').write(s); n += 1
print('menus with smart back:', n)
