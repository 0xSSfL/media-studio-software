"""Optional fully animated illustrated Hassan reaction photographed at his cuff.
Original hero-pose SVG elements are separated into wrist, forearm, sweater,
face, cap and lids for a brief director insert (not a camera move on a cover).
It has no captions or audio; parent director supplies both during editorial.
"""
from functools import lru_cache
from pathlib import Path
import argparse,math,subprocess,time,json
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
import cinema2_cover as C
import props2 as P2
from cinema2 import CinemaFrame
import sys as _sys; _sys.path.insert(0,str(Path(__file__).resolve().parent))
import config as _config
ROOT=_config.art_dir().parent; FPS=24; N=72

def sm(a,b,t):
    u=max(0,min(1,(t-a)/(b-a)));return u*u*(3.-2*u)
def bounce(t,t0,d=.26):
    if not t0<=t<=t0+d:return 0.
    return math.sin(math.pi*(t-t0)/d)*(1-sm(t0,t0+d,t)*.46)
def vec(svg,bounds,scale=2.7):
    x0,y0,w,h=bounds;ow,oh=round(w*scale),round(h*scale)
    txt=f'<svg xmlns="http://www.w3.org/2000/svg" width="{ow}" height="{oh}" viewBox="{x0} {y0} {w} {h}">'+C.title_art()+svg+'</svg>'
    return P2._convert(txt.encode('utf-8'),ow,oh)
@lru_cache(maxsize=1)
def torso():
    a=C.hassan().split('<g transform="rotate(8)">')[0]
    # Split the arm that meets the actual water. The right-hand raised cuff
    # sprite is an articulated replacement, not a duplicated third hand.
    z=a.index(C.limb('M-49 119Q-72 137 -96 144Q-111 141 -129 129',9))
    return vec(a[:z],(-90,82,198,172))
@lru_cache(maxsize=160)
def head(look,raise_l,closed,mouth):
    # Motion units are quantized below the visible pixel change at final size.
    eye1=C.P('M-71 -15Q-58 16 -30 12 -14 10 -12 -4L-13 -16Q-43 -12 -71 -15Z',C.g('eye'),C.INKD,2.9)
    eye2=C.P('M12 -15Q14 7 33 6 57 4 64 -22 37 -16 12 -15Z',C.g('eye'),C.INKD,2.8)
    lx=look*.55;by=raise_l*.45
    e1p=f'M-71 {-15-by*.90:.1f}Q-58 16 -30 12 -14 10 -12 -4L-13 {-16-by*.26:.1f}Q-43 {-12-by*.62:.1f} -71 {-15-by*.90:.1f}Z'
    eye1=C.P(e1p,C.g('eye'),C.INKD,2.9)
    masks=f'<defs><clipPath id="eye1">{C.P(e1p,"white")}</clipPath><clipPath id="eye2">{C.P("M12 -15Q14 7 33 6 57 4 64 -22 37 -16 12 -15Z","white")}</clipPath></defs>'
    q=C.painted_face(3408)+C.cap(False)+masks
    q+=C.P(f'M-79 {-30-by:.1f}Q-60 {-38-by:.1f} -33 {-46-by*.55:.1f}L-12 {-50-by*.26:.1f} -20 {-34-by*.26:.1f}Q-52 {-27-by*.72:.1f} -76 {-20-by:.1f}Z','#392823')
    q+=C.P('M7 -33L22 -42Q50 -61 71 -65L76 -53Q49 -48 21 -30Z','#422b24')
    q+=C.P(f'M-69 {-29-by:.1f}L-32 {-39-by*.60:.1f}M29 -41Q50 -54 65 -58','none','#985d34',1.7,.83)
    if closed<8:
        squ=1.-.087*closed
        q+=f'<g transform="translate(0,{4*closed/8}) scale(1,{squ})">'+eye1+eye2
        for key,x,y in [('eye1',-48+lx,-3+look*.22),('eye2',31+lx,-11+look*.22)]:
            q+=f'<g clip-path="url(#{key})">'+C.E(x,y,6.8,10.5,'#322927',rotate=5)+C.E(x-2,y-4,2.0,3.0,'#fff5d5')+'</g>'
        q+='</g>'
    else:q+=C.P('M-71 -3Q-41 12 -14 -7M13 -9Q37 5 65 -16','none',C.INKD,4)
    q+=C.P('M-14 25Q-1 14 8 17 17 12 29 17L18 27 8 26 2 31 -13 32Z','#492f24',C.INKD,1.6)
    if mouth==0:q+=C.P('M-9 45Q16 37 36 49 19 43 11 48 -2 49 -9 45Z','#4a3025')+C.P('M-8 52Q8 54 18 51','none','#c27e4c',1.2)
    else:
        h=3.5+1.85*mouth
        q+=C.P(f'M-9 45Q8 {39-mouth*.35:.1f} 24 41 34 43 37 48 26 47 18 {46+h:.1f} 6 {48+h:.1f} -8 54 -9 45Z',C.g('mouth'),C.INKD,2)
        if mouth>3:q+=C.P(f'M5 {47+h:.1f}Q11 {44+h:.1f} 17 {46+h:.1f}L11 {48+h:.1f}Z','#b7604e')
    q+=C.P('M-77 7q5 8 10 8m-9 0q5 6 11 7','none','#ce8b58',1.3)
    return vec(q,(-112,-144,226,252))
@lru_cache(maxsize=32)
def arm(recoil,portrait=False):
    r=recoil*.13
    # from shoulder through rising forearm into wrist; sleeve holds its seam.
    gx,gy=(-114 if portrait else -134)+r*.70,(120 if portrait else 126)-r*.58
    q=C.limb(f'M-49 119Q-72 137 -96 {144-r*.25:.2f}Q-111 {141-r*.55:.2f} {gx+4:.2f} {gy+3:.2f}',9)
    q+=C.P('M-60 117Q-56 128 -64 137L-76 132 -71 119Z',C.g('orange'),C.INKD,2.5)
    q+=C.fist(gx,gy,.95,-64-2*r)
    # Actual amber stocking cuff between mitten and arm. The falling bead is
    # registered to its top seam rather than passing through the mitten center.
    cuff=C.P('M3 -7 Q11 -9 18 -6L22 4Q17 9 8 10L2 4Z',C.g('orange'),C.INKD,1.9)
    cuff+=C.P('M6 -5Q11 -2 11 6M11 -6Q16 -1 16 6M16 -5l4 7','none','#a65833',1.1)
    cuff+=C.P('M5 -7q7 -2 11 0','none','#ffd58c',1.2,.9)
    q+=C.gr(cuff,gx,gy,1.,15-2*r)
    return vec(q,(-161,104,122,59)),(gx,gy)
def paint(im,pos,scale,pivot,rot=0):
    q=im;ds=scale/2.7
    if abs(ds-1)>.001:q=q.resize((max(1,round(q.width*ds)),max(1,round(q.height*ds))),Image.Resampling.BICUBIC)
    ox,oy=pivot;px=ox*scale;py=oy*scale
    if abs(rot)>.03:
        # Output origin is transformed about the registration point, no limb
        # drift under the head/neck while brows and gaze animate independently.
        th=math.radians(rot);co,si=math.cos(th),math.sin(th)
        corners=[(co*(x-px)-si*(y-py),si*(x-px)+co*(y-py)) for x in (0,q.width) for y in (0,q.height)]
        lx,ly=math.floor(min(x for x,y in corners))-1,math.floor(min(y for x,y in corners))-1
        hx,hy=math.ceil(max(x for x,y in corners))+1,math.ceil(max(y for x,y in corners))+1
        q=q.transform((hx-lx,hy-ly),Image.Transform.AFFINE,(co,si,co*lx+si*ly+px,-si,co,-si*lx+co*ly+py),Image.Resampling.BICUBIC)
        return q,(round(pos[0]+lx),round(pos[1]+ly))
    return q,(round(pos[0]-px),round(pos[1]-py))
def bead(im,x,y,r,tail=0):
    a=Image.new('RGBA',(round(4*r+8),round(6*r+8)));d=ImageDraw.Draw(a);cx=2*r+3;cy=3*r+3
    if tail:d.line([(cx,cy-2*r-tail),(cx,cy-1.3*r)],fill=(186,223,216,151),width=max(1,round(r*.21)))
    d.polygon([(cx-.08*r,cy-1.8*r),(cx+1.02*r,cy-.05*r),(cx+.82*r,cy+.5*r),(cx-.59*r,cy+.65*r),(cx-r,cy)],fill=(93,170,178,245))
    d.ellipse((cx-r,cy-r*.12,cx+r,cy+r*1.1),fill=(95,163,172,248),outline=(82,115,122,210),width=max(1,round(r*.1)))
    d.ellipse((cx-r*.47,cy-r*.05,cx-r*.15,cy+r*.55),fill=(237,247,216,238))
    im.alpha_composite(a,(round(x-cx),round(y-cy)))
def run(plate,out,orientation='H'):
    V=orientation=='V';W,H=(1080,1920) if V else (1920,1080)
    pic=Image.open(plate).convert('RGB')
    if abs((pic.width/pic.height)/(W/H)-1.)>.025:raise ValueError('Use the native camera plate for this orientation, not a landscape crop or squeeze.')
    pic=pic.resize((W,H),Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(3))
    c=CinemaFrame(pic,preset='cafe',grain=.6,vignette=.11)
    home=(.68*W,.40*H) if not V else (.645*W,.497*H)
    scale=H*(.0032 if not V else .00203)
    # Reblocked portrait: shorten and raise the extended forearm to keep the
    # left-side cistern of negative space and the far eye inside the trim.
    hand_x=(-114 if V else -134);hand_y=(120 if V else 126)
    anch=(home[0]+(hand_x+12)*scale,home[1]+(hand_y-5)*scale)
    rim_y=(.252 if V else .18)*H
    # Umbrella corner ends at the same X as the sleeve.
    ww=.74*W if not V else 1.08*W; ba=(0,.82*H if V else .72*H)
    gr=P2.anchors('umbrella',ba,ww,tilt=-7);rx,ry=gr['right_rim']
    # Retain the canopy at the upper left, anchoring runoff over extended sleeve.
    ba=(ba[0]+anch[0]-rx+2,ba[1]+rim_y-ry)
    back=c.start();P2.draw_prop(back,'umbrella',ba,ww,tilt=-7)
    foreground=None
    if V:
        # A near camera view from across the café table. Wooden table edge
        # hides the unseen lower body; no floating chopped leg tips or stretch.
        q=C.P('M-12 1750Q520 1690 1092 1652L1092 1945 -12 1945Z',C.g('wood'),'#65412d',4)
        q+=C.P('M-12 1755Q481 1699 1092 1659','none','#e6ba85',6,.86)
        q+=C.P('M-12 1760Q545 1701 1087 1667','none','#6c4531',3,.83)
        import random
        rr=random.Random(1942)
        for j in range(74):
            ux=rr.randint(-60,1020); uy=rr.uniform(1748,1952)
            q+=C.P(f'M{ux} {uy:.1f}q51 -11 118 -14t78 -10','none',rr.choice(['#cf8d56','#5a3b30','#d8a472']),rr.uniform(.9,2.1),rr.uniform(.09,.32))
        svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="292" viewBox="0 1628 1080 292">'+C.title_art()+q+'</svg>'
        foreground=P2._convert(svg.encode(),1080,292).filter(ImageFilter.GaussianBlur(2.3))
    render=out/f'cinema2_cuff-insert-{orientation}.mp4' 
    proc=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','24','-i','-','-an','-threads','2','-c:v','libx264','-preset','fast','-crf','18','-pix_fmt','yuv420p',str(render)],stdin=subprocess.PIPE)
    t0=time.perf_counter();proofs=[]
    for i in range(N):
        t=i/FPS;f=back.copy();start_y=rim_y
        s1=sm(.34,1.04,t);s2=sm(1.49,2.05,t)
        sag=(s1*(1-s2))*.65
        # Eyes lead the head, which leads the torso shift; no idle auto-bob.
        recoil=bounce(t,.81,.43)+.52*bounce(t,1.75,.39)
        rest=sm(1.87,2.44,t)
        home2=(home[0]+3.3*scale*recoil,home[1]+2.*scale*sag)
        p,xy=paint(torso(),home2,scale,(90,-82));f.alpha_composite(p,xy)
        ar,(gx,gy)=arm(round(22*recoil),V);p,xy=paint(ar,home2,scale,(161,-104));f.alpha_composite(p,xy)
        # Clockwise head move (tilts *down* toward sleeve at screen left).
        rot=3.5-9.0*sm(.53,1.18,t)+4.0*rest+1.6*recoil
        lk=round(19*(-sm(.35,.85,t)+rest));eyeb=round(18*sm(.7,1.2,t)-7*rest)
        blink=round(8*bounce(t,.82,.18))+round(8*bounce(t,1.72,.15))
        mouth=round(5*sm(2.06,2.27,t)*(1-sm(2.65,2.88,t)))
        h=head(lk,eyeb,blink,mouth);p,xy=paint(h,home2,scale,(112,144),rot);f.alpha_composite(p,xy)
        # First and last heavy bead + color arc splash at registered hand.
        for drop in (.13,1.06):
            u=(t-drop)/.7;x=anch[0]+2;y0=start_y
            if -0.10<u<0:bead(f,x,y0+5,4+(10 if V else 7)*(u+.1)/.1)
            elif 0<=u<1:bead(f,x,y0+(anch[1]-y0)*u*u,(11.5 if V else 8.5)+2.5*u,2*u)
            elif 1<=u<1.47:
                v=(u-1)/.47; fade=1-v; d=ImageDraw.Draw(f)
                for k,(dx,dy) in enumerate(((-34,-56),(20,-46),(42,-32),(-50,-23))):
                    xx=x+dx*v;yy=anch[1]+dy*v+38*v*v
                    rad=max(1,round((3.8 if k<2 else 2.6)*fade)); d.ellipse((xx-rad,yy-rad,xx+rad,yy+rad),fill=(163,213,204,255))
        if foreground is not None:f.alpha_composite(foreground,(0,1628))
        if i in [2,16,22,34,51,66]:proofs.append(f.convert('RGB').resize((320,180) if not V else (101,180),Image.Resampling.LANCZOS))
        proc.stdin.write(f.convert('RGB').tobytes())
    proc.stdin.close()
    if proc.wait():raise RuntimeError('encode failed')
    if subprocess.run(['ffmpeg','-v','error','-i',str(render),'-f','null','-']).returncode:raise RuntimeError('decode failed')
    ww=proofs[0].width;strip=Image.new('RGB',(ww*3,360))
    for k,im in enumerate(proofs):strip.paste(im,(k%3*ww,k//3*180))
    strip.save(out/f'cinema2_cuff-insert-{orientation}.jpg',quality=95)
    print(f'{render.name} 72/72 at 24fps; full decode passed; wall {time.perf_counter()-t0:.1f}s')
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--plate',type=Path,default=None);ap.add_argument('--out',type=Path,default=ROOT/'art');ap.add_argument('--format',choices=['H','V'],default='H');a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=True);run(a.plate or ROOT/('art/cafe_portrait.png' if a.format=='V' else 'art/cafe_wide.png'),a.out,a.format)
