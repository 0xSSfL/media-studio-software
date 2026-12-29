"""Shared S03–S04 exact stage, extracted approved kitchen chair (no new art)."""
from PIL import Image,ImageDraw,ImageFilter
import functools
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
HX,HG,HH=407,536,340
CHAIR_X,CHAIR_G=407,540
@functools.lru_cache(maxsize=1)
def chair_art():
 return Image.open(ROOT/'workshop-chair.png').convert('RGBA').resize((122,134),Image.Resampling.LANCZOS)
def draw_chair(frame,x=CHAIR_X,g=CHAIR_G):
 p=chair_art();sh=Image.new('RGBA',frame.size);ImageDraw.Draw(sh).ellipse((x-52,g-12,x+54,g+9),fill=(55,35,22,92));frame.alpha_composite(sh.filter(ImageFilter.GaussianBlur(5)));frame.alpha_composite(p,(x-p.width//2,g-p.height))
def seated_pose(pose,T,f,stand=0):
 # Seat surface around y475; hip at ~475 during sitting. Knees bend
 # with both feet on the floor. Exact same pose used in S03 and S04.
 return pose(T,'hamza',f,'happy',gaze=(.66,.02),head=2,lean=2*(1-stand),squat=.10*(1-stand),hands={'left':(HX-29,HG-55+10*stand),'right':(HX+28,HG-55+10*stand)},kinds={'left':'open','right':'open'},feet={'left':(HX-28,HG-8),'right':(HX+30,HG-8)},knees={'left':(-.9,.4),'right':(.9,.4)})
