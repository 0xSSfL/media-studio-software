"""Accessory-only repair of the existing approved Amin art, not a redesign."""
from PIL import Image,ImageDraw,ImageFilter
import numpy as np
from scipy.ndimage import label
from functools import lru_cache
# The exact source head-no-accessory is invalid: outer cap outline/eyebrow
# fragments persist. Rebuild only its missing upper scalp while preserving
# all expression pixels below the old cap boundary.
@lru_cache(maxsize=12)
def upper(w,h):
 im=Image.new('RGBA',(w,h));d=ImageDraw.Draw(im)
 sx=w/508;sy=h/545
 def xy(pts):return [(round(x*sx),round(y*sy)) for x,y in pts]
 # Original round head color and outline, source lower oval matched exactly.
 d.ellipse((round(37*sx),round(93*sy),round(501*sx),round(538*sy)),fill=(68,38,24,255))
 d.ellipse((round(50*sx),round(106*sy),round(488*sx),round(524*sy)),fill=(249,174,88,255))
 d.ellipse((round(78*sx),round(108*sy),round(483*sx),round(496*sy)),fill=(255,188,102,255))
 # Short tidy dark hair, not elaborate new character. Hairline follows existing
 # original source palette, no changes to old eyebrows, eyes or face contour.
 p=xy([(63,202),(71,169),(90,143),(116,121),(151,103),(190,90),(233,88),(267,93),(305,103),(336,117),(365,134),(387,155),(395,169),(364,157),(341,149),(309,145),(288,151),(266,143),(240,157),(218,147),(189,164),(169,156),(147,170),(126,167),(109,186),(91,188),(78,211)])
 d.polygon(p,fill=(62,37,25,255))
 d.line(xy([(94,154),(143,117),(203,101),(248,100),(288,106)]),fill=(97,57,34,220),width=max(2,round(6*sx)))
 d.line(xy([(129,149),(168,126),(221,112),(268,116)]),fill=(107,65,38,170),width=max(2,round(4*sx)))
 return im
def capless(im):
 w,h=im.size;a=np.array(im.convert('RGBA'));bg=upper(w,h).copy()
 # Keep lower original face untouched; clear original brim and diagonal band.
 Y,X=np.mgrid[0:h,0:w];xx=X*508/w;yy=Y*545/h
 boundary=205-.28*(xx-60)
 # right part of face around cap has its real outline; preserve all original
 # pixels below the original cap line plus a small margin.
 keep=(yy>=np.maximum(145,boundary+11))
 keep&=((xx>=35)|(yy>=220))
 alpha=(a[:,:,3]*keep).astype(np.uint8);a[:,:,3]=alpha
 bg.alpha_composite(Image.fromarray(a));return bg
def cap_art(P,full=False):
 im=P.R.part_img('amin','accessory-cap-red').convert('RGBA');a=np.array(im);lab,n=label(a[:,:,3]>25)
 counts=np.bincount(lab.ravel());counts[0]=0;top=np.argsort(counts)[-2:]
 # Keep only hat/brim groups above y220; remove small residual eyebrow fragments.
 y,x=np.mgrid[0:a.shape[0],0:a.shape[1]];a[:,:,3]*=((y<220)&np.isin(lab,top)).astype(np.uint8)
 q=Image.fromarray(a);return q if full else q.crop(q.getbbox())
