"""Original Moroccan café painted surfaces; deterministic texture factory (PIL/Numpy)."""
from pathlib import Path
import math,random
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter, ImageOps
import sys as _sys; _sys.path.insert(0,str(Path(__file__).resolve().parent))
import config as _config
ROOT=_config.art_dir().parent; OUT=_config.art_dir()/'cafe_maps'
def rng(s):return random.Random(s)
def font(sz,ar=False,italic=False):
    paths= ['/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf','/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf'] if ar else ['/usr/share/fonts/truetype/artifacts/cormorant-garamond/CormorantGaramond-SemiBold.ttf','/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf']
    for p in paths:
        if Path(p).is_file(): return ImageFont.truetype(p,sz)
    return ImageFont.load_default()
def star(x,y,a,b,n=8,rot=0):return [(x+(a if i%2==0 else b)*math.cos(math.pi*i/n+rot),y+(a if i%2==0 else b)*math.sin(math.pi*i/n+rot)) for i in range(n*2)]
def multinoise(w,h,s,scales):
    g=np.random.default_rng(s); out=np.zeros((h,w),dtype=np.float32)
    for cell,amp in scales:
        a=g.normal(128,45,(max(3,h//cell),max(3,w//cell))).clip(0,255).astype('u1')
        out+=(np.asarray(Image.fromarray(a).resize((w,h),Image.Resampling.BICUBIC),dtype=np.float32)-128)*amp/45
    return out
def grain(im,s,v):
    a=np.asarray(im,dtype=np.float32);h,w=a.shape[:2];noise=np.random.default_rng(s).normal(0,v,(h,w,1));return Image.fromarray(np.uint8(np.clip(a+noise,0,255)))
def plaster():
    w,h=1900,720;r=rng(9)
    n=multinoise(w,h,44,[(250,13),(73,6),(29,2.8),(4,1.5),(1,1.5)])
    yg,xg=np.mgrid[:h,:w];shade=11*(1-yg/h)-4*yg/h
    # irregular regions of limewashed ochre and rosy earth. scale fixed so no temporal sparkle
    var=np.tanh(n/13)
    rgb=np.stack([185+n*.75+shade,128+n*.9+shade,82+n*.85+shade+var*2],axis=-1)
    im=Image.fromarray(np.uint8(rgb.clip(0,255)));d=ImageDraw.Draw(im,'RGBA')
    for i in range(10000):
        x=r.uniform(0,w);y=r.uniform(0,h);le=r.uniform(1,10);d.line([(x,y),(x+le,y+r.uniform(-1.7,1.7))],fill=r.choice([(254,226,180,28),(65,45,29,19),(251,204,146,37)]),width=r.choice([1,1,1,2]))
    for i in range(95):
        cx=r.randrange(w);cy=r.randrange(h);sc=r.uniform(3,16)
        pts=[(cx+math.cos(j*.68)*sc*r.uniform(.4,1.3),cy+math.sin(j*.68)*sc*r.uniform(.25,.65)) for j in range(10)]
        d.polygon(pts,fill=(107,62,35,r.randrange(15,40)))
    for cx,cy,size in [(120,105,53),(1610,96,68),(743,62,37),(1170,422,22),(75,480,40)]:
        p=(cx,cy)
        for j in range(size//4):
            q=(p[0]+r.uniform(-3,8),p[1]+r.uniform(2,6)); d.line([p,q], fill=(84,57,37,95),width=1)
            if j%3==0:d.line([q,(q[0]+r.uniform(-9,6),q[1]+r.uniform(0,8))],fill=(84,57,37,50));p=q
    im.save(OUT/'plaster.jpg',quality=94)
    # Separate mineral wash under the window / service bar; blend copper-green and pigments, not a flat RGB panel.
    a=np.asarray(im).astype(float);fac=.28*a[:,:,0]+.55*a[:,:,1]+.17*a[:,:,2]; idx=(fac-125.0)
    deep=np.stack([63+idx*.72,93+idx*.78,86+idx*.70],2).clip(0,255).astype('u1');Image.fromarray(deep).save(OUT/'tealplaster.jpg',quality=95)
def floor():
    w=1400;h=1300;r=rng(8);n=multinoise(w,h,7,[(150,7),(55,5),(11,2.5),(2,1.6)])
    a=np.array([151,106,74])+n[...,None]; im=Image.fromarray(np.uint8(a.clip(0,255)));d=ImageDraw.Draw(im,'RGBA')
    # Hand-laid rectangular terracotta slabs, not an endless orthogonal checker.
    cy=2;row=0
    while cy<h:
        th=108+r.randrange(-7,8);cx=-int((row%2)*94)
        while cx<w:
            tw=180+r.randrange(-12,14);off=r.randrange(6,26)
            pts=[(cx+2,cy+3),(cx+tw-3,cy+1),(cx+tw-3,cy+th-3),(cx+2,cy+th-1)]
            d.polygon(pts, fill=r.choice([(212,140,87,off),(109,72,59,off+6),(183,101,75,off+4)]))
            d.line([pts[3],pts[0],pts[1]], fill=(74,58,47,105),width=2);d.line([(cx+4,cy+4),(cx+tw-6,cy+3)],fill=(242,190,142,72),width=2)
            for _ in range(20):
                sx=cx+r.randrange(tw);sy=cy+r.randrange(th);d.arc((sx,sy,sx+r.randrange(1,8),sy+2),10,130,fill=(235,181,137,57))
            cx+=tw
        cy+=th;row+=1
    grain(im,63,2).save(OUT/'floor.jpg',quality=94)
def tile():
    # Repeating handcut eightfold khatem: glazed star, interlocking lozenges, broken bright glaze along top edges.
    w=h=512; r=rng(47); im=Image.new('RGB',(w,h),'#af926a');d=ImageDraw.Draw(im,'RGBA')
    for y in range(-128,641,128):
        for x in range(-128,641,128):
            for j in range(4):
                a=j*math.pi/2;ax,ay=math.cos(a),math.sin(a); bx,by=-ay,ax
                def pt(k,l):return (x+ax*k+bx*l,y+ay*k+by*l)
                d.polygon([pt(30,23),pt(54,13),pt(63,32),pt(57,54),pt(33,64),pt(13,55),pt(23,31)],fill=r.choice(['#267471','#226963','#3b7770','#397e74']),outline='#8f835f',width=2)
                d.polygon([pt(41,0),pt(64,-10),pt(86,0),pt(64,10)],fill='#d8b67b',outline='#8c805f',width=2)
            for rad,col in [(39,'#c7aa75'),(35,'#234e59'),(23,'#297877'),(16,'#cfac69'),(9,'#3e625c')]:
                d.polygon(star(x,y,rad,rad*.67,8,math.pi/8),fill=col)
            d.line([(x-29,y-14),(x-20,y-17),(x-18,y-27)],fill=(248,234,190,145),width=2)
            for i in range(18): 
                sx=x+r.randrange(-63,64);sy=y+r.randrange(-63,64);d.line([(sx,sy),(sx+3,sy-1)],fill=(248,225,166,70))
    grain(im,24,2.2).save(OUT/'zellige.jpg',quality=96)
def signs():
    w,h=1200,400;r=rng(35)
    n=multinoise(w,h,7,[(140,5),(38,3),(2,1.5)]);a=np.array([38,80,74])+n[...,None]; im=Image.fromarray(np.uint8(a.clip(0,255)));d=ImageDraw.Draw(im,'RGBA')
    for inset in [12,19,34]:d.rounded_rectangle((inset,inset,w-inset,h-inset),radius=26,outline=('#927951' if inset==19 else '#d9b477'),width=2 if inset!=12 else 5)
    for x in (72,w-72):
       d.polygon(star(x,h*.53,32,15),fill='#c09a62');d.ellipse((x-7,h*.53-7,x+7,h*.53+7),fill='#365c52')
    try:d.text((w/2,h*.37),'قهوة الحومة',fill='#f5d99a',font=font(122,True),anchor='mm',direction='rtl',language='ar',stroke_width=1)
    except Exception:d.text((w/2,h*.37),'قهوة الحومة',fill='#f5d99a',font=font(122,True),anchor='mm')
    d.text((w*.5,h*.76),'C A F É     D U     Q U A R T I E R',fill='#d7bf91',font=font(32),anchor='mm')
    for i in range(2000):
       x=r.randrange(w);y=r.randrange(h);d.line([(x,y),(x+r.randrange(2,8),y+r.choice([-1,0,1]))],fill=(60,44,36,r.randrange(10,70)))
    im.save(OUT/'sign.jpg',quality=95)
    # Chalk prices are scenic, not generated symbols. French below readable Darija.
    im=Image.new('RGB',(570,730),'#263d37'); d=ImageDraw.Draw(im,'RGBA')
    d.rounded_rectangle((12,10,558,718),25,outline='#999b7d',width=3)
    for txt,yy,sz in [('أتاي',150,105),('نص نص',335,87),('قهوة كحلة',505,79)]:
       d.text((285,yy),txt,font=font(sz,True),anchor='mm',fill='#ded7b5')
    for y in (230,406,605):d.line([(94,y),(475,y+2)],fill='#9b9f86',width=2)
    d.text((285,665),'M A R H B A',font=font(27),anchor='mm',fill='#d4a575')
    for i in range(8000):
       x=r.randrange(570);y=r.randrange(730); d.line([(x,y),(x+r.randrange(1,4),y-1)],fill=(201,192,155,r.randrange(10,40)))
    im.save(OUT/'menu.jpg',quality=92)
def medina():
    w,h=1024,850;r=rng(11);im=Image.new('RGB',(w,h));d=ImageDraw.Draw(im,'RGBA')
    for y in range(h):
        t=y/h;c=np.array([85,130,148])*(1-t)+np.array([196,189,157])*t; d.line([(0,y),(w,y)],fill=tuple(c.astype(int)))
    for layer in range(3):
      x=-60
      while x<w:
        ww=r.randrange(85,200);top=r.randrange(190,350)+layer*65
        cols=[[(112,147,153),(126,151,148)],[(112,134,137),(148,146,132)],[(86,115,116),(142,130,109)]][layer]
        c=r.choice(cols);d.rectangle((x,top,x+ww,h),fill=c);d.rectangle((x+ww*.78,top,x+ww,h),fill=tuple(int(a*.90) for a in c));d.rectangle((x-3,top-5,x+ww+3,top+4),fill=tuple(int(a*1.05) for a in c))
        for j in range(2):
          for k in range(2):
            xx=x+19+j*ww*.36;yy=top+35+k*86; d.rectangle((xx,yy,xx+20,yy+42),fill=(62+layer*2,89+layer*3,91));d.line([(xx+10,yy),(xx+10,yy+43)],fill='#819a97',width=3)
        if r.random()<.6:
            xx=x+ww*.63;d.line([(xx,top),(xx+4,top-33)],fill='#657e7c',width=2);d.line([(xx-12,top-28),(xx+15,top-32)],fill='#6a8381',width=2)
        x+=ww
    # Awning seen over the rain-softened opposite side of the lane.
    for i in range(12):
       x=-20+i*94; d.polygon([(x,595),(x+92,595),(x+106,665),(x+10,665)],fill=r.choice(['#a67b66','#c9b895','#769896']))
    for i in range(4):
        y=145+i*23
        pts=[(x,y+20*math.sin(x/285)) for x in range(0,w,12)];d.line(pts,fill=(65,86,84,132),width=2)
    im=im.filter(ImageFilter.GaussianBlur(3)); d=ImageDraw.Draw(im,'RGBA')
    for i in range(1600):
       x=r.randrange(w);y=r.randrange(h); dy=r.randrange(3,25);d.line([(x,y),(x-1,y+dy)],fill=(222,237,219,r.randrange(7,34)),width=r.choice([1,1,2]))
    for i in range(280):
       x=r.randrange(w);y=r.randrange(h);le=r.randrange(2,7)
       d.ellipse((x,y,x+2,y+le),fill=(54,85,85,55));d.arc((x,y,x+3,y+le),0,160,fill=(227,240,231,125))
    grain(im,42,1.2).save(OUT/'medina.jpg',quality=91)

def weave():
    w,h=1024,720;r=rng(97);n=multinoise(w,h,41,[(75,5),(22,3),(2,1.5)])
    yy,xx=np.mgrid[:h,:w]
    a=np.array([112,57,43])+n[...,None];im=Image.fromarray(np.uint8(a.clip(0,255))); d=ImageDraw.Draw(im,'RGBA')
    # Original hand-woven kilim: lozenges and broken off-register paired diamonds.
    c=['#d2a46a','#293f43','#ba845a','#9d5544','#c0a375','#324e4c']
    for k in range(10):
        inset=8+k*6;d.rectangle((inset,inset,w-inset,h-inset),outline=c[k%6],width=rd_w if (rd_w:=3+k%2) else 3)
    for y in range(99,h-85,58):
      for x in range(94+(y//58%2)*45,w-80,92):
        col=r.choice(c)
        d.polygon([(x,y-18),(x+29,y),(x,y+18),(x-29,y)],outline=col,width=3)
        d.line([(x,y-9),(x+12,y),(x,y+9),(x-12,y),(x,y-9)],fill=col,width=2)
    for i in range(13000):
        x=r.randrange(w);y=r.randrange(h);d.line((x,y,x+r.choice([3,4,5,8]),y+r.choice([0,0,1])),fill=r.choice([(232,191,128,39),(60,43,39,42)]))
    for y in range(0,h,3):d.line((0,y,w,y),fill=(39,34,28,20),width=1)
    im.save(OUT/'weave.jpg',quality=94)

def make(out=None):
    global OUT
    if out is not None: OUT=Path(out)
    OUT.mkdir(parents=True,exist_ok=True)
    for fn in (plaster,floor,tile,signs,medina,weave):fn()
    return OUT
if __name__=='__main__':make()
