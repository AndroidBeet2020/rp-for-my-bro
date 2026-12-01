import json,re
from PIL import Image,ImageDraw
RP='/home/claude/rp-for-my-bro/assets'
def parse_title(title,fontname):
    j=json.load(open(f'{RP}/stormrise/font/menu/{fontname}.json'))
    sp={};bm={}
    for p in j['providers']:
        if p['type']=='space':
            for k,v in p['advances'].items(): sp[k]=v
        else:
            for ch in p['chars']: bm[ch]=p
    inner=re.search(r'<font[^>]*>(.*)</font>',title).group(1)
    inner=re.sub(r'\\u([0-9A-Fa-f]{4})',lambda m:chr(int(m.group(1),16)),inner)
    x=8;out=[]
    for ch in inner:
        if ch in sp: x+=sp[ch]
        elif ch in bm:
            p=bm[ch];ns,path=p['file'].split(':');im=Image.open(f'{RP}/{ns}/textures/{path}').convert('RGBA')
            out.append((x,13-p['ascent'],im,ch));x+=im.width+1
    return out
def render(title,fontname,rows,dest,scale=3):
    layers=parse_title(title,fontname)
    W,H=200,41+18*rows+30
    cv=Image.new('RGBA',(W,H),(110,110,110,255));ox,oy=12,30   # GUI (0,0) at (ox,oy)
    for x,y,im,ch in layers: cv.alpha_composite(im,(ox+x,oy+y))
    d=ImageDraw.Draw(cv)
    for r in range(rows):
        for c in range(9): d.rectangle([ox+8+18*c,oy+18+18*r,ox+8+18*c+15,oy+18+18*r+15],outline=(255,0,0,255))
    cv.resize((W*scale,H*scale),Image.NEAREST).save(dest)
    return [(ch,x,y,im.size) for x,y,im,ch in layers]
