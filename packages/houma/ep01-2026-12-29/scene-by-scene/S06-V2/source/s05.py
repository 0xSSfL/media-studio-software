"""Lunch after completed order collection. Same approved workshop, bag and cartoon cast; physically supported sitting and food handoffs."""
from work_common import *
from action_library import ownership
from workshop_seat import draw_chair
T=Timeline(5);set_light(P,'cafe');STAND=0.
AX,AG,AH=950,478,420
HX,HG,HH=688,492,420
@functools.lru_cache(8)
def bag_tile(sc):return photo(ROOT/'carry.png').resize((round(.186*320*sc),round(.24*320*sc)),Image.Resampling.LANCZOS)
def draw_bag(frame):
 sc=factor(frame);p=bag_tile(sc);frame.alpha_composite(p,(round(407*sc-p.width/2),403*sc))
def paperbag(frame,x,y,w=70):
 sc=factor(frame);d=ImageDraw.Draw(frame);h=w*.64
 d.polygon([xy(p,sc) for p in [(x-w*.48,y-h*.49),(x+w*.42,y-h*.49),(x+w*.48,y+h*.45),(x-w*.38,y+h*.48)]],fill=(197,155,96),outline=(100,68,41))
 line(d,(x-w*.26,y-h*.36,x-w*.23,y+h*.40),sc,fill=(147,105,63),width=2);line(d,(x+w*.23,y-h*.33,x+w*.29,y+h*.40),sc,fill=(230,191,133),width=2)
def bread(frame,x,y,w=74,bite=0):
 sc=factor(frame);im=Image.new('RGBA',(round((w+6)*sc),round((w*.52+6)*sc)));d=ImageDraw.Draw(im);h=w*.52
 d.ellipse(rect((2,3,w,h),sc),fill=(190,130,61),outline=(91,54,26),width=2*sc)
 d.ellipse(rect((7,6,w-5,h-6),sc),fill=(226,177,100))
 for v in (.26,.53):line(d,(w*v,h*.25,w*(v+.09),h*.66),sc,fill=(173,109,50),width=3)
 if bite:
  d.ellipse(rect((w*.72,-h*.1,w*1.10,h*.39),sc),fill=(0,0,0,0))
 frame.alpha_composite(im,(round(x*sc-im.width/2),round(y*sc-im.height/2)))
def water(frame,x,y,h=80,open=False):
 sc=factor(frame);w=h*.33;im=Image.new('RGBA',(round((w+6)*sc),round((h+6)*sc)));d=ImageDraw.Draw(im)
 d.rounded_rectangle(rect((2,14,w+3,h),sc),radius=7*sc,fill=(122,168,181,220),outline=(65,100,117),width=2*sc)
 d.rectangle(rect((w*.34,4,w*.70,17),sc),fill=(121,165,173));d.rounded_rectangle(rect((5,h*.38,w,h*.66),sc),radius=2*sc,fill=(231,227,209));line(d,(7,h*.12,7,h*.32),sc,fill=(211,233,236),width=2)
 if not open:d.rectangle(rect((w*.26,2,w*.79,10),sc),fill=(67,131,154))
 frame.alpha_composite(im,(round(x*sc-im.width/2),round(y*sc-im.height/2)))
def seated(n,x,g,h,f,expr,gaze,head=0,lean=0,hands=None):
 return pose(T,n,f,expr,gaze=gaze,head=head,lean=lean,squat=.065*(1-STAND),feet={'left':(x-29,g-6),'right':(x+29,g-6)},knees={'left':(-.74,.5),'right':(.74,.5)},hands=hands or {})
def grip(p,hand,pt):
 p.grips[hand]=pt;p.kinds[hand]='grip';p.wrist[hand]=0
def render(f):
 t=f/24;q=T.preceding(f);id=q['id'];sp=SP.get(q['speaker']);frame=stage(work)
 # Shared lunch is a motivated temporal cut after the completed courier work:
 # begin on two loaves and clean tabletop, then establish actual chairs.
 draw_chair(frame);draw_bag(frame);draw_chair(frame,HX,HG-21);draw_chair(frame,AX,AG-21)
 aq=sum(T.q(i,t) for i in ('D064','D066','D067','D069','D071','D073'));hq=sum(T.q(i,t) for i in ('D065','D068','D070','D072','D074'))
 ae='sheepish' if id in ('D064','D066','D073','D074') else 'tracking';he='sheepish' if id in ('D065','D066','D072','D074') else 'tracking'
 ap=seated('amin',AX,AG,AH,f,ae,(-.65,.10),2*aq,-1.6*aq,{'left':(AX-74-22*aq,AG-152-13*aq)})
 hp=seated('hamza',HX,HG,HH,f,he,(.65,.12),-2*hq,1.6*hq,{'right':(HX+65+24*hq,HG-153-13*hq)})
 # A single loaf moves from Amin's tabletop to Hamza's hand, then rests.
 # Second bread stays in front of Amin. No magical shrinking or third loaf.
 bx,by=906,344;bread_owner='table-amin'
 if 35<=f<48:
  u=e(t,35/24,48/24);ap.hands['left']=(mix(AX-74,923,u),mix(AG-152,340,u));ap.kinds['left']='open'
 if 48<=f<90:
  u=e(t,48/24,90/24);bx=mix(906,803,u);by=344-24*math.sin(math.pi*u);bread_owner='amin-left';grip(ap,'left',(bx+17,by-4))
 elif 90<=f<123:
  u=e(t,90/24,123/24);bx=mix(803,750,u);by=mix(344,352,u);bread_owner='hamza-right';grip(hp,'right',(bx-16,by-4))
 elif f>=123:bx,by=750,352;bread_owner='table-hamza'
 # Recipient visibly reaches and both palms share the loaf briefly at handoff.
 if 81<=f<90:
  u=e(t,81/24,90/24);hp.hands['right']=(mix(HX+65,bx-16,u),mix(HG-153,by-4,u));hp.kinds['right']='open'
 if 87<=f<93:
  grip(hp,'right',(bx-16,by-4));grip(ap,'left',(bx+17,by-4));bread_owner='shared'
 if 93<=f<103:
  u=e(t,93/24,103/24);ap.hands['left']=(mix(bx+17,AX-74,u),mix(by-4,AG-152,u));ap.kinds['left']='open'
 # Bottle already standing on the table; grasp, transfer, twist cap off,
 # return to receiver: same exact prop, fixed cap ownership and surface state.
 wx,wy=1040,316;opened=False;capxy=None;owner='table';cap_hand=False
 if 996<=f<1028:
  u=e(t,996/24,1028/24);wx=mix(1040,929,u);wy=mix(316,309,u);owner='amin-right';grip(ap,'right',(wx+7,wy+9))
 elif 1028<=f<1060:
  ap.lean=-4;u=e(t,1028/24,1060/24);wx=mix(929,790,u);wy=mix(309,317,u);owner='amin-left';grip(ap,'left',(wx+7,wy+9))
 elif 1060<=f<1086:
  u=e(t,1060/24,1086/24);wx=mix(790,686,u);wy=mix(317,327,u);owner='hamza-right';grip(hp,'right',(wx+7,wy+9))
 elif 1086<=f<1131:
  wx,wy=686,327;owner='hamza-right';grip(hp,'right',(wx+7,wy+9))
  opened=f>=1107;u=e(t,1107/24,1131/24);capxy=(wx-5+19*u,wy-36+75*u) if opened else None
  grip(hp,'left',(capxy[0]-5,capxy[1]) if opened else (wx,wy-36));cap_hand=opened
 elif 1131<=f<1182:
  u=e(t,1131/24,1182/24);wx=mix(686,851,u);wy=mix(327,317,u);opened=True;capxy=(700,366)
  if f<1164:owner='hamza-right';grip(hp,'right',(wx+7,wy+9))
  else:owner='amin-left';grip(ap,'left',(wx+7,wy+9))
 elif f>=1182:wx,wy=851,317;opened=True;capxy=(700,366)
 hr=actor(frame,work,'hamza',HX,HG,HH,hp);ar=actor(frame,work,'amin',AX,AG,AH,ap,bag_on=False);tablemask(frame)
 paperbag(frame,1002,356,58);bread(frame,965,351,73);bread(frame,bx,by,74);water(frame,wx,wy,80,opened)
 if capxy:
  sc=factor(frame);px,py=capxy;ImageDraw.Draw(frame).ellipse(rect((px-7,py-4,px+7,py+4),sc),fill=(66,125,150),outline=(34,76,97),width=sc)
 for k in ap.grips:ar['restamp'](frame,k)
 for k in hp.grips:hr['restamp'](frame,k)
 # First close insert makes the time ellipsis explicit (empty order bench,
 # lunch supplies), then shared seated two-shot. Closeups remain safe.
 if f<32:x,y,z,l=805,307,1.28,'lunch time cut, seated actors and food'
 elif f<140 or f>=992 or id in ('D069','D072'):x,y,z,l=765,360,1.08,'shared lunch two-shot'
 elif sp=='hamza':x,y,z,l=701,328,1.32,'Hamza response'
 else:x,y,z,l=925,330,1.32,'Amin curiosity'
 return camera(frame,x,y,z),{'shot':l,'cue':id,'bread_owner':bread_owner,'bottle_owner':owner,'opened':opened,'contact':{**{'amin_'+k:math.dist(ar['grips'][k],v) for k,v in ap.grips.items()},**{'hamza_'+k:math.dist(hr['grips'][k],v) for k,v in hp.grips.items()}}}
