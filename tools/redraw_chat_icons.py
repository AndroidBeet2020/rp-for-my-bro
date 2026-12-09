"""Redraw chat tablet icons (34x34) in StormRise amber palette + white tintable error/success badge.
Glyph masks are taken from the original blue icons (light pixels inside the dark plate)."""
import sys, os
from PIL import Image
SRC = sys.argv[1]; DST = sys.argv[2]
NAMES = 'auc_m auc_r bell case casino ds pool present quest shield site sword tg vk'.split()
PLATE = {(70,100,126),(80,113,141),(62,88,113)}   # G F H of the old art

def mix(a,b,t): return tuple(round(a[i]+(b[i]-a[i])*t) for i in range(3))
def hexc(h): h=h.lstrip('#'); return tuple(int(h[i:i+2],16) for i in (0,2,4))

OUT   = hexc('#24140A')
F_LT, F_MD, F_DK = hexc('#FFD65C'), hexc('#FFB21A'), hexc('#D98200')
P_DK, P_MD, P_LT = hexc('#3B2310'), hexc('#53331A'), hexc('#6E4824')
G_LT, G_MD, G_DK = hexc('#FFF3DC'), hexc('#FFD500'), hexc('#F09A00')
SHADOW = hexc('#2A180B')

def glyph_mask(im):
    W=H=34; m=set()
    for y in range(H):
        xs=[x for x in range(W) if im.getpixel((x,y))[3] and im.getpixel((x,y))[:3] in PLATE]
        if not xs or not (6<=y<=27): continue
        a,b=min(xs),max(xs)
        for x in range(a,b+1):
            p=im.getpixel((x,y))
            if p[:3] not in PLATE: m.add((x,y))
    return m

def plate_shape():
    # rounded square 6..27, corner radius 3
    s=set()
    for y in range(6,28):
        for x in range(6,28):
            dx=min(x-6,27-x); dy=min(y-6,27-y)
            if dx<3 and dy<3 and dx+dy<3: continue   # chamfer
            s.add((x,y))
    return s

def tile(mask):
    out=Image.new('RGBA',(34,34),(0,0,0,0)); px=out.load()
    body=set()
    for y in range(34):
        for x in range(34):
            dx=min(x,33-x); dy=min(y,33-y)
            if dx<2 and dy<2 and dx+dy<2: continue
            body.add((x,y))
    for (x,y) in body:
        edge = any((x+a,y+b) not in body for a,b in ((1,0),(-1,0),(0,1),(0,-1)))
        if edge: px[x,y]=OUT+(255,); continue
        t=(x+y-2)/62
        inner = x in (1,32) or y in (1,32)
        if inner:
            c = F_LT if (x==1 or y==1) else F_DK
        else:
            c = mix(F_LT,F_MD,min(1,t*2.2)) if t<.45 else mix(F_MD,F_DK,(t-.45)/.55*0.9)
            c=tuple(c)
        px[x,y]=tuple(c)+(255,)
    plate=plate_shape()
    for (x,y) in plate:
        edge=any((x+a,y+b) not in plate for a,b in ((1,0),(-1,0),(0,1),(0,-1)))
        if edge: px[x,y]=OUT+(255,); continue
        t=(x+y-12)/30
        c=mix(P_DK,P_MD,max(0,min(1,t*1.4)))
        if x==7 or y==7: c=P_DK
        if x==26 or y==26: c=P_LT
        px[x,y]=tuple(c)+(255,)
    # glyph: shadow then lit body
    for (x,y) in mask:
        if (x+1,y+1) not in mask and (x+1,y+1) in plate: px[x+1,y+1]=SHADOW+(255,)
    xs=[p[0] for p in mask]; ys=[p[1] for p in mask]
    x0,x1,y0,y1=min(xs),max(xs),min(ys),max(ys)
    for (x,y) in mask:
        t=((x-x0)/max(1,x1-x0)*.5+(y-y0)/max(1,y1-y0)*.5)
        t=round(t*4)/4                      # 5 soft steps, no dither
        c=mix(G_LT,G_MD,t*2) if t<.5 else mix(G_MD,G_DK,(t-.5)*2)
        up=(x,y-1) not in mask; left=(x-1,y) not in mask
        dn=(x,y+1) not in mask; rt=(x+1,y) not in mask
        if up or left: c=mix(c,G_LT,.55)
        if dn or rt:   c=mix(c,G_DK,.45)
        px[x,y]=tuple(c)+(255,)
    return out

def badge():
    """white tintable '!' badge 9x14: white body, light-grey shade bottom/right, dark-grey '!' with a short soft shadow."""
    W,H=9,14
    im=Image.new('RGBA',(W,H),(0,0,0,0)); px=im.load()
    for y in range(H):
        for x in range(W):
            if min(x,W-1-x)==0 and min(y,H-1-y)==0: continue
            px[x,y]=(255,255,255,255)
    for x in range(1,W-1): px[x,H-1]=(205,205,205,255)
    for y in range(1,H-1): px[W-1,y]=(205,205,205,255)
    for y in (2,3,4,5,6,7,10,11):
        for x in (3,4): px[x,y]=(88,88,88,255)
    for y in (3,4,5,6,7,11): px[5,y]=(150,150,150,255)
    return im

if __name__=='__main__':
    os.makedirs(DST,exist_ok=True)
    for n in NAMES:
        im=Image.open(os.path.join(SRC,n+'.png')).convert('RGBA')
        tile(glyph_mask(im)).save(os.path.join(DST,n+'.png'))
    b=badge()
    b.save(os.path.join(DST,'error.png')); b.save(os.path.join(DST,'success.png'))
