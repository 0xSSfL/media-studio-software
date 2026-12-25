"""Barber Queue: short directed sequence. Existing Houma cast/compositor.
Original Main plates and exact integrated modules from supplied 95e2d78 archive.
"""
from pathlib import Path
import os,sys,math,json,subprocess,time,argparse
from functools import lru_cache
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageChops
import numpy as np
from shot_contract import Shot,Sequence,choice,validate_focus,alpha_edge
HERE=Path(__file__).resolve().parent; ROOT=HERE.parent
BASE=Path(os.environ.get("HOUMA_BENCHMARK",str(ROOT.parent/"04-Free-Delivery"/"working-portrait")))
DOT=Path(os.environ.get("HOUMA_DOT",str(ROOT/"main-repo/packages/houma/dot")))
sys.path.insert(0,str(DOT));os.environ.setdefault("HOUMA_ASSETS",str(BASE/"houma-excellence"))
from grip_motion import Track
import performance as P
from character_faces import mount
from character_look import install
from cinema2 import CinemaFrame
from p3_acting import ActorBlock,composite_block,seated_block
mount(P);install(P,"cafe")
W,H=960,540; FPS=24
FONT=BASE/"art/fonts/NotoSansArabic-Bold.ttf"
SEQ=Sequence([Shot("anticipation",78,"Amin dreads a tiny haircut","fringe and scissors"),
              Shot("fall",76,"One ridiculous curl falls, proving scale","curl"),
              Shot("reaction",110,"Amin processes the absurdity; Hassan punctures the triumph","Amin to Hassan eyeline")],
              {"snip":67,"release":67,"impact":105,"punchline":201})
PLATES=Path(os.environ.get("BARBERSHOP_PLATES",str(ROOT/"main-plates")))
def use_plate(name,blur=0):
    im=Image.open(PLATES/f"barbershop_{name}.png").resize((W,H),Image.Resampling.LANCZOS)
    if blur: im=im.filter(ImageFilter.GaussianBlur(blur))
    return CinemaFrame(im,preset="cafe",light=(-.7,-1),grain=.28,vignette=.09)
CLOSE=use_plate("close",2.1)
MEDIUM=use_plate("medium",1.3)
def E(t,k):return Track(k)(t)
def caption(f,t):
    if t<10 or 67<=t<134 or 154<=t<166:return
    if 134<=t<154: line="صافي. سالينا."
    elif 166<=t<201:line="غير هادي؟"
    elif t>=201:line="الطابور كان أطول من شعرك أولدي."
    else:return
    d=ImageDraw.Draw(f);font=ImageFont.truetype(str(FONT),24)
    tw=d.textlength(line,font=font,direction="rtl",language="ar")
    d.rounded_rectangle((W/2-tw/2-15,488,W/2+tw/2+15,527),radius=12,fill=(18,21,22,238))
    d.text((W/2,490),line,font=font,anchor="mt",direction="rtl",language="ar",fill=(255,245,217))
def bez(a,b,c,d,n=26):
    return [tuple((1-u)**3*a[i]+3*(1-u)**2*u*b[i]+3*(1-u)*u*u*c[i]+u**3*d[i] for i in (0,1)) for u in np.linspace(0,1,n)]
@lru_cache(maxsize=10)
def chair():
    # Shaded oxblood upholstery with a fixed grain and curved seams.
    w,h=380,475;y,x=np.mgrid[:h,:w];edge=np.clip((np.abs(x-w*.5)/(w*.5))**2,0,1)
    light=1.10-.52*edge-.24*y/h+.13*np.exp(-((x-92)/106)**2-((y-80)/190)**2)
    grain=np.random.default_rng(610).normal(0,1.4,(h,w))
    for cy in range(55,440,76):
        for cx in range(60,340,74):light-=.23*np.exp(-((x-cx)/15)**2-((y-cy)/13)**2)
    rgb=np.clip(np.stack([132*light+grain,54*light+grain,42*light+grain],-1),0,255).astype(np.uint8)
    mask=Image.new("L",(w,h));ImageDraw.Draw(mask).rounded_rectangle((8,2,372,465),60,fill=255)
    im=Image.fromarray(rgb).convert("RGBA");im.putalpha(mask);d=ImageDraw.Draw(im)
    d.rounded_rectangle((8,2,372,465),60,outline=(63,30,26),width=4)
    d.rounded_rectangle((18,12,362,455),53,outline=(184,93,64),width=2)
    for cy in range(55,440,76):
        for cx in range(60,340,74):
            d.ellipse((cx-5,cy-5,cx+5,cy+5),fill=(78,33,25),outline=(158,79,52))
            d.arc((cx-17,cy-16,cx+17,cy+16),202,302,fill=(153,71,46),width=2)
    return im
@lru_cache(maxsize=4)
def cloth(size):
    # Editable cloth shading, fixed texture to prevent flicker.
    w,h=size;y,x=np.mgrid[0:h,0:w];u=x/w;v=y/h
    folds=np.sin((u-.5)*(27-10*v)+.7*v)+.45*np.sin(u*55+7*v)
    base=222+15*folds - 24*v + 10*np.exp(-((u-.21)/.19)**2) - 10*np.exp(-((u-.84)/.18)**2)
    rng=np.random.default_rng(12);base+=rng.normal(0,.8,(h,w))
    rgb=np.stack([base+10,base+4,base-9],axis=-1);a=np.zeros((h,w),np.uint8)
    mask=Image.new("L",(w,h));d=ImageDraw.Draw(mask)
    left=bez((.39*w,0),(.34*w,.10*h),(.12*w,.04*h),(.07*w,.58*h))+bez((.07*w,.58*h),(.02*w,.78*h),(0,.87*h),(0,h))
    right=[(w-x,y) for x,y in reversed(left)]
    d.polygon(left+right,fill=255)
    im=Image.fromarray(np.uint8(np.clip(rgb,0,255))).convert("RGBA");im.putalpha(mask)
    return im
def cape(f,x,neck,scale=1):
    w,h=round(425*scale),round(280*scale);y=round(neck-3)
    f.alpha_composite(cloth((w,h)),(round(x-w/2),y))
    d=ImageDraw.Draw(f);d.arc((x-55*scale,y-8*scale,x+55*scale,y+25*scale),0,180,fill=(77,62,52),width=max(2,round(4*scale)))
    d.rounded_rectangle((x-6*scale,y+13*scale,x+6*scale,y+30*scale),3,fill=(69,64,60),outline=(205,192,174))
def curl(f,x,y,s=1,angle=0):
    # one distinct hooked lock; draw at 4x and rotate around the same anchor.
    im=Image.new("RGBA",(120,120));d=ImageDraw.Draw(im)
    path=bez((62,88),(24,83),(19,38),(49,28))+bez((49,28),(90,13),(110,67),(68,72))+bez((68,72),(44,75),(44,49),(62,47))
    for i,(a,b) in enumerate(zip(path,path[1:])):
        width=round(5+17*math.sin(math.pi*(i+1)/len(path))**.6)
        d.line((a,b),fill=(43,25,20),width=width)
        r=width/2;d.ellipse((a[0]-r,a[1]-r,a[0]+r,a[1]+r),fill=(43,25,20))
    d.line(bez((60,86),(32,91),(13,61),(39,38)),fill=(66,37,25),width=3)
    d.line(bez((57,84),(31,75),(15,49),(39,30)),fill=(83,45,26),width=2)
    d.line(bez((57,80),(24,68),(35,38),(60,32))+bez((60,32),(88,35),(89,57),(71,63)),fill=(131,81,44),width=5,joint="curve")
    d.line(bez((58,76),(30,66),(40,42),(60,39)),fill=(169,106,58),width=2,joint="curve")
    im=im.resize((max(1,int(120*s)),max(1,int(120*s))),Image.Resampling.LANCZOS).rotate(angle,Image.Resampling.BICUBIC,expand=True)
    px,py=round(x-im.width/2),round(y-im.height/2)
    f.alpha_composite(im,(px,py))
    bb=im.getchannel("A").getbbox()
    return tuple(v+(px if i%2==0 else py) for i,v in enumerate(bb))
def scissors(f,tip,opening,scale=1):
    # Real continuous sleeve to frame edge; joint and two blades share a pivot.
    tx,ty=tip;px=tx+117*scale;py=ty+5*scale;d=ImageDraw.Draw(f)
    # Forearm enters frame, not two detached arms.
    d.line([(W+20,py+64*scale),(px+126*scale,py+32*scale)],fill=(40,47,46),width=round(60*scale))
    d.line([(px+152*scale,py+43*scale),(px+111*scale,py+26*scale)],fill=(238,224,193),width=round(45*scale))
    d.rounded_rectangle((px+42*scale,py-22*scale,px+134*scale,py+42*scale),round(25*scale),fill=(112,66,39),outline=(49,28,22),width=round(3*scale))
    d.ellipse((px+43*scale,py-19*scale,px+105*scale,py+11*scale),fill=(142,87,49),outline=(71,42,29),width=max(1,round(2*scale)))
    for j in range(3):
        d.arc((px+(60+j*13)*scale,py-3*scale,px+(85+j*13)*scale,py+33*scale),20,160,fill=(74,43,29),width=max(1,round(2*scale)))
    for k in (-1,1):
        a=k*opening;end=(tx,ty+a*scale);ring=(px+68*scale,py-a*.54*scale)
        d.line([(px,py),ring],fill=(54,52,46),width=round(11*scale))
        d.ellipse((ring[0]-17*scale,ring[1]-13*scale,ring[0]+17*scale,ring[1]+13*scale),outline=(53,47,41),width=round(8*scale))
        d.ellipse((ring[0]-17*scale,ring[1]-13*scale,ring[0]+17*scale,ring[1]+13*scale),outline=(205,202,180),width=round(4*scale))
        poly=[(px+8*scale,py-5*scale),(end[0],end[1]),(tx+27*scale,ty+a*.70*scale-7*scale),(px+8*scale,py-13*scale)]
        d.polygon(poly,fill=(180,192,187),outline=(61,67,62))
        d.line([poly[1],poly[3]],fill=(255,246,218),width=max(1,round(2*scale)))
    d.ellipse((px-6*scale,py-6*scale,px+6*scale,py+6*scale),fill=(214,158,75),outline=(61,41,24),width=2)
def actor(f,c,name,x,g,h,expr,gaze,lean=0,head=0,blink=0,mouth=0,seat=False,flip=False,hands=None):
    po=P.Pose(expr=expr,gaze=gaze,lean=lean,head=head,blink=blink,mouth=mouth,turn=gaze[0]*.45,hands=hands or {})
    b=ActorBlock(name,x,g,h,po,flip)
    if seat:
        layer=Image.new("RGBA",f.size);out=composite_block(layer,c,b,shadow=0,wrap=.67)
        ma=layer.getchannel("A");offset=Image.new("L",f.size);offset.paste(ma,(7,6))
        offset=offset.filter(ImageFilter.GaussianBlur(6)).point(lambda z:round(z*.34))
        f.paste((49,27,25,255),(0,0,W,H),offset)
        f.alpha_composite(layer)
    else:out=composite_block(f,c,b,shadow=.8,wrap=.67)
    return out,po
def silhouette_anchor(name,h,pose,out):
    # Reuse the rig's exact transformed head alpha and pivot. This is a
    # screen-space brow/temple prop anchor, not a new rig or a guessed x/y.
    prev=getattr(P,"_phase2_turn",0);P._phase2_turn=round(pose.turn*12)
    try:
        sp,off=P._xhead(name,pose.expr,round(pose.gaze[0]*12),round(pose.gaze[1]*9),round(pose.blink*8),round(pose.mouth*8),round(h/P.R.ground_local(name),4),round(pose.lean+pose.head,1),False)
    finally:P._phase2_turn=prev
    edge_x,y=alpha_edge(sp.getchannel("A"),.43,"right")
    # draw_actor adds the tiny yaw shift on the neck pivot.
    r=math.radians(pose.lean);nx,ny=out["neck"];shift=h*.013*pose.turn
    return nx+math.cos(r)*shift+off[0]+edge_x+5,ny+math.sin(r)*shift+off[1]+y
def anticipation_actor(f,c,t):
    ex=choice(t,[(0,"tracking"),(23,"shocked"),(54,"wince"),(74,"tracking")])
    head=E(t,[(0,-1),(24,-6),(47,-10),(65,-13),(73,3),(95,0)])
    gaze=(E(t,[(0,.5),(20,1),(66,1),(85,.25)]),-.5)
    a,po=actor(f,c,"amin",330,612,520,ex,gaze,lean=E(t,[(0,0),(47,-4),(65,-9),(82,0)]),head=head,seat=True)
    return a,silhouette_anchor("amin",520,po,a)
@lru_cache(maxsize=1)
def released_anchor():
    return anticipation_actor(CLOSE.start(),CLOSE,SEQ.events["release"])[1]
FOCUS=[]
def shot(frame):
    sh,local=SEQ.at(frame)
    if sh.name=="anticipation":
        t=local;c=CLOSE;f=c.start()
        f.alpha_composite(chair(),(133,118))
        # Actor anticipates, then shuts eyes before the snip, not on a timer.
        a,anchor=anticipation_actor(f,c,t)
        cape(f,330,a["neck"][1],1)
        if not SEQ.occurred(frame,"release"):curl(f,*anchor,.28,-20)
        else:
            age=t-67;rx,ry=released_anchor();curl(f,rx+age*7.0,ry+.16*age*age,.28,-20-age*4)
        if t>=67:anchor=released_anchor()
        tip=(anchor[0]+E(t,[(0,191),(22,124),(53,33),(65,0),(67,1),(78,170),(95,220)]),anchor[1]+E(t,[(0,-20),(65,0),(95,-22)]))
        op=E(t,[(0,25),(52,25),(65,21),(67,2),(75,15),(95,25)])
        scissors(f,tip,op,.88)
    elif sh.name=="fall":
        c=CLOSE;f=c.start()
        # Dedicated insert: no room or group clutter. Cloth is the stage.
        f.alpha_composite(cloth((1440,900)),(-240,-160))
        d=ImageDraw.Draw(f);d.arc((230,-104,730,40),0,180,fill=(89,71,53),width=7)
        age=local; y=E(age,[(0,53),(11,142),(20,288),(27,353),(30,329),(37,355),(57,355)])
        x=E(age,[(0,453),(20,486),(37,502),(57,502)])
        if age>18:
            r=E(age,[(18,2),(27,36),(30,21),(37,29),(57,29)])
            shadow=Image.new("RGBA",(W,H));ImageDraw.Draw(shadow).ellipse((x-r,374-r*.25,x+r,374+r*.25),fill=(71,49,40,90));f.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(5)))
        bb=curl(f,x,y,1.20, E(age,[(0,10),(27,166),(37,120),(57,120)]))
        if 38<=age<=72 and (age%12==0 or age==72):
            FOCUS.append({"frame":frame,"box":bb,**validate_focus(bb,(W,H),.12)})
    else:
        t=local;c=MEDIUM;f=c.start()
        # Cut to asymmetrical two-shot. Hassan doesn't laugh until Amin asks.
        f.alpha_composite(chair(),(52,125))
        ex=choice(t,[(0,"tracking"),(12,"deadpan"),(41,"shocked"),(57,"tracking"),(82,"sheepish")])
        a,_=actor(f,c,"amin",260,598,463,ex,(E(t,[(0,.1),(22,.25),(50,1),(109,-.2)]),E(t,[(0,1),(34,.8),(52,-.15),(109,.1)])),lean=E(t,[(0,2),(38,7),(56,0),(105,-4)]),head=E(t,[(0,5),(31,9),(55,-5),(109,2)]),blink=E(t,[(0,0),(34,0),(36,1),(39,0),(109,0)]),seat=True)
        cape(f,260,a["neck"][1],.90);curl(f,270,a["neck"][1]+108,.36,120)
        hx=660;he=choice(t,[(0,"deadpan"),(42,"tracking"),(58,"sheepish"),(88,"happy")])
        gesture=E(t,[(0,0),(42,0),(55,1),(77,1),(101,0)])
        actor(f,c,"hassan",hx,562,432,he,(-.95,E(t,[(0,.5),(38,.65),(58,-.1),(109,.2)])),lean=E(t,[(0,0),(45,-4),(80,-9),(109,1)]),head=E(t,[(0,-1),(44,2),(84,-5),(109,0)]),mouth=E(t,[(0,0),(46,0),(50,.55),(55,.1),(65,.55),(74,0),(109,0)]),hands={"right":(hx+70+28*gesture,482-64*gesture),"left":(hx-69-24*gesture,482-51*gesture)})
    caption(f,frame);return f.convert("RGB")
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--stills",action="store_true");ap.add_argument("--start",type=int,default=0);ap.add_argument("--end",type=int,default=SEQ.frames);ap.add_argument("--output",type=Path,default=ROOT/"masters"/"Barber-Payoff-Intervention.mp4");args=ap.parse_args()
    if args.stills:
        for n in (0,27,58,67,77,83,100,125,150,170,205,250):shot(n).save(ROOT/"evidence"/f"proof-{n:03}.jpg",quality=93)
        return
    assert 0<=args.start<args.end<=SEQ.frames
    start=time.monotonic()
    cmd=["ffmpeg","-v","error","-y","-f","rawvideo","-pixel_format","rgb24","-video_size",f"{W}x{H}","-framerate",str(FPS),"-i","-","-an","-c:v","libopenh264","-b:v","5M","-pix_fmt","yuv420p","-threads","2","-movflags","+faststart",str(args.output)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as p:
        for frame in range(args.start,args.end):p.stdin.write(shot(frame).tobytes())
        p.stdin.close()
        if p.wait()!=0:raise RuntimeError("encode failed")
    if FOCUS:
        (ROOT/"evidence"/"focus-checks.json").write_text(json.dumps(FOCUS,indent=2));assert all(q["pass"] for q in FOCUS),FOCUS
    print(json.dumps({"frames":args.end-args.start,"start_frame":args.start,"end_frame":args.end,"fps":FPS,"wall_s":round(time.monotonic()-start,2),"encoder":"libopenh264","renderer":str(DOT.name),"size":args.output.stat().st_size}))
if __name__=="__main__":main()
