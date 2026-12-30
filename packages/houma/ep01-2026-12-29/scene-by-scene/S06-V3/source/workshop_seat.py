"""Shared S03–S04 exact stage, extracted approved kitchen chair (no new art)."""
from PIL import Image,ImageDraw,ImageFilter
from stage_hd import factor,rect
import functools
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
HX,HG,HH=407,536,340
CHAIR_X,CHAIR_G=407,540
@functools.lru_cache(maxsize=2)
def chair_art(scale):
 return Image.open(ROOT/'workshop-chair.png').convert('RGBA').resize((122*scale,134*scale),Image.Resampling.LANCZOS)
def draw_chair(frame,x=CHAIR_X,g=CHAIR_G):
 sc=factor(frame);p=chair_art(sc);sh=Image.new('RGBA',frame.size);ImageDraw.Draw(sh).ellipse(rect((x-52,g-12,x+54,g+9),sc),fill=(55,35,22,92));frame.alpha_composite(sh.filter(ImageFilter.GaussianBlur(5*sc)));frame.alpha_composite(p,(round(x*sc-p.width/2),round(g*sc-p.height)))
def seated_pose(pose,T,f,stand=0):
 # Seat surface around y475; hip at ~475 during sitting. Knees bend
 # with both feet on the floor. Exact same pose used in S03 and S04.
 return pose(T,'hamza',f,'tracking' if f<86 else 'happy',gaze=(.66,.02),head=2,lean=2*(1-stand),squat=.10*(1-stand),hands={'left':(HX-29,HG-55+10*stand),'right':(HX+28,HG-55+10*stand)},kinds={'left':'open','right':'open'},feet={'left':(HX-28,HG-8),'right':(HX+30,HG-8)},knees={'left':(-.9,.4),'right':(.9,.4)})
