# Two depths of exterior scenery from the original painted route. Exclude the
# bus itself. Distinct projected rates for the stucco fronts and near posts.
from PIL import ImageOps,ImageEnhance
def route():
 shop=Image.open(ART/'NEIGHBORHOOD-V54-LIVING-PLATE.png').convert('RGB').resize((1280,720))
 block=stopbase.convert('RGB').resize((1280,720))
 wall=base.convert('RGB')
 seq=[(wall,(253,117,765,331)),(block,(0,104,402,496)),(shop,(539,24,1036,334)),(block,(339,177,787,435)),(shop,(0,68,319,520)),(wall,(259,114,731,328)),(block,(0,47,535,452)),(shop,(521,0,1193,336)),(block,(12,101,523,491))]
 route=Image.new('RGB',(9400,480),(144,96,62));pos=0
 for i,(src,b) in enumerate(seq):
  part=src.crop(b);w=round(480*part.width/part.height);part=part.resize((w,480),Image.Resampling.LANCZOS)
  if i>4:part=ImageOps.mirror(part)
  route.paste(part,(pos,0))
  if pos:
   d=ImageDraw.Draw(route);d.rectangle((pos-17,0,pos+21,480),fill='#b87958');d.rectangle((pos-14,0,pos-4,480),fill='#e7a873');d.rectangle((pos+16,0,pos+24,480),fill='#724535')
  pos+=w
 assert pos>5800
 return ImageEnhance.Color(route).enhance(.87).filter(ImageFilter.GaussianBlur(2.0))
STRIP=route()
GLASS=Image.new('L',(W,H));pen=ImageDraw.Draw(GLASS)
for pts in [[(103,39),(820,149),(819,265),(801,281),(784,339),(130,407),(102,402),(87,374),(87,67)],[(602,3),(716,43),(716,99),(597,77)],[(747,55),(813,78),(818,127),(747,112)],[(539,1),(577,4),(577,74),(378,44),(381,1)],[(883,93),(944,122),(944,163),(881,147)],[(882,165),(945,181),(945,266),(881,268)]]:
 pen.polygon(pts,fill=253)
GLASS=GLASS.filter(ImageFilter.GaussianBlur(.95))
def ride(f):
 t=(f-102)/24;dt=t
 if t<2:dt=.50*t+.125*t*t
 else:dt=t-.5
 dx=round(168*dt+9*math.sin(.9*t))
 frame=bus.start()
 w=STRIP.crop((dx,0,dx+1350,480));d=ImageDraw.Draw(w)
 for at in (1384,3410,6092,8840):
  x=at-dx*2.53
  if -80<x<1410:
   d.rectangle((x-25,0,x+25,480),fill='#86644d');d.rectangle((x-6,0,x+20,480),fill='#513831')
   d.rectangle((x-18,0,x-12,480),fill='#bb9970');d.rectangle((x-28,281,x+28,300),fill='#352c27')
 # Perspective shrinks the far end of each passing frontage. Keep all window
 # frames and vertical bars fixed in coach space.
 p=w.transform((980,425),Image.Transform.PERSPECTIVE,(.76,0,0,-.042,.795,45+2*math.sin(6*t),-.00042,0),Image.Resampling.BILINEAR)
 frame.paste(p,(0,0),GLASS.crop((0,0,980,425)))
 return frame
