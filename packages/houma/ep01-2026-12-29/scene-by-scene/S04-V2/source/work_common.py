"""Original V54 workshop geometry, layered foreground and concrete new original order props."""
from day_common import *
from PIL import ImageChops
set_light(P,'cafe');work=make_cinema('work-source.png','cafe',(-.7,-1));dark=make_cinema('work-source.png','cafe',(-.7,-1));street=make_cinema('NEIGHBORHOOD-V54-LIVING-PLATE.png');raw=Image.open(ART/'work-source.png').convert('RGBA').resize((W,H));fm=Image.open(ROOT/'physical-table-mask.png').convert('L').resize((W,H),Image.Resampling.NEAREST);front=raw.copy();front.putalpha(fm.filter(ImageFilter.GaussianBlur(.40)))
parcel=Image.open(ART/'parcel.png').convert('RGBA');bag=Image.open(P.CAST/'assets-v2/props/bag.png').convert('RGBA')
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
@functools.lru_cache(maxsize=24)
def labelpic(text,w=96,h=30,check=False):
 im=Image.new('RGBA',(w,h));d=ImageDraw.Draw(im);d.rounded_rectangle((1,1,w-2,h-2),radius=3,fill=(237,226,189),outline=(123,96,69),width=1);d.text((w/2,h/2),text,font=ImageFont.truetype(FONT,max(9,round(h*.49))),anchor='mm',fill=(63,52,37),direction='rtl',language='ar')
 if check:d.line((w-15,h-10,w-10,h-5,w-3,h-14),fill=(49,117,72),width=2)
 return im

def label(frame,text,x,y,w=92,h=27,tilt=0,check=False):
 sc=factor(frame);im=labelpic(text,int(w*sc),int(h*sc),check).rotate(tilt,Image.Resampling.BICUBIC,expand=True);frame.alpha_composite(im,(round(x*sc-im.width/2),round(y*sc-im.height/2)))

def box(frame,x,y,w=130,text=None,check=False):
 sc=factor(frame);ih=parcel.height*w/parcel.width;im=parcel.resize((round(w*sc),round(ih*sc)),Image.Resampling.LANCZOS);frame.alpha_composite(im,(round(x*sc-im.width/2),round(y*sc-im.height/2)))
 if text:label(frame,text,x-4,y+ih*.19,round(w*.82),round(w*.21),check=check)
 return {'left':(x-w*.47,y+ih*.29),'right':(x+w*.47,y+ih*.29),'top':(x,y-ih*.38),'center':(x,y)}

def box_anchors(x,y,w):h=parcel.height*w/parcel.width;return {'left':(x-w*.47,y+h*.29),'right':(x+w*.47,y+h*.29),'top':(x,y-h*.38)}

def tape(frame,x,y):
 sc=factor(frame);d=ImageDraw.Draw(frame);d.ellipse(rect((x-19,y-12,x+19,y+12),sc),fill=(197,163,101),outline=(99,72,42),width=3*sc);d.ellipse(rect((x-10,y-6,x+10,y+6),sc),fill=(100,78,51),outline=(227,198,132),width=2*sc);d.rectangle(rect((x+13,y-4,x+32,y+4),sc),fill=(212,183,128))

def loaf(frame,x,y,w=93):
 im=Image.new('RGBA',(int(w)+4,int(w*.52)+4));d=ImageDraw.Draw(im);h=im.height;d.ellipse((2,3,w,h-2),fill=(190,130,61),outline=(91,54,26),width=2);d.ellipse((7,6,w-5,h-8),fill=(226,177,100));d.line((w*.26,h*.25,w*.35,h*.61),fill=(173,109,50),width=3);d.line((w*.53,h*.18,w*.63,h*.57),fill=(174,109,48),width=3);frame.alpha_composite(im,(round(x-im.width/2),round(y-im.height/2)))

def bottle(frame,x,y,h=93,open=False):
 w=int(h*.33);im=Image.new('RGBA',(w+6,h+6));d=ImageDraw.Draw(im);d.rounded_rectangle((2,14,w+3,h),radius=7,fill=(122,168,181,220),outline=(65,100,117),width=2);d.rectangle((w*.34,4,w*.70,17),fill=(121,165,173));d.rounded_rectangle((5,h*.38,w,h*.66),radius=2,fill=(231,227,209));d.line((7,h*.12,7,h*.32),fill=(211,233,236),width=2)
 if not open:d.rectangle((w*.26,2,w*.79,10),fill=(67,131,154))
 frame.alpha_composite(im,(round(x-im.width/2),round(y-im.height/2)))

def worker_bg(frame,t,cin=work):
 # Deep frame, genuine worker walks in courtyard behind the foreground bench.
 L.walk(frame,cin,C,'hassan',t%6.2,700,10,370,120,cycle=.92,tint=(100,114,144))

def supplier(frame,t,cin=work):
 L.chat(frame,cin,C,'souad',t,736,367,136,flip=True,phase=1.0,tint=(115,91,136))

@functools.lru_cache(2)
def table_layer(sc):return front.resize((W*sc,H*sc),Image.Resampling.LANCZOS)
def tablemask(frame):frame.alpha_composite(table_layer(factor(frame)))

@functools.lru_cache(2)
def jamb_layer(sc):
 # Exact existing open blue door and right doorway masonry. Leaves actual
 # open courtyard aperture readable, and occludes the outgoing courier.
 m=Image.new('L',(W,H));d=ImageDraw.Draw(m);d.polygon([(780,107),(843,68),(852,70),(852,351),(777,353),(778,193)],fill=255)
 v=raw.copy();v.putalpha(m.filter(ImageFilter.GaussianBlur(.4)));return v.resize((W*sc,H*sc),Image.Resampling.LANCZOS)
def door_jamb(frame):frame.alpha_composite(jamb_layer(factor(frame)))

@functools.lru_cache(2)
def glass_layer(sc):
 # Exact real glass is on the closer tabletop plane, never moved. During
 # cabinet->table transfer the carton passes behind it, not through it.
 m=Image.new('L',(W,H));d=ImageDraw.Draw(m);d.polygon([(1069,303),(1102,303),(1100,348),(1097,356),(1074,358),(1071,352)],fill=255)
 layer=raw.copy();layer.putalpha(m.filter(ImageFilter.GaussianBlur(.45)));return layer.resize((W*sc,H*sc),Image.Resampling.LANCZOS)
def glass_front(frame):frame.alpha_composite(glass_layer(factor(frame)))
