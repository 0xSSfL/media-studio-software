from PIL import Image, ImageDraw
import sys,importlib
sys.path.append('../astra-revision/day/source')
m=importlib.import_module(sys.argv[1])
fs=list(map(int,sys.argv[2:]));w=416;h=234
o=Image.new('RGB',(3*w,((len(fs)+2)//3)*(h+18)))
for i,f in enumerate(fs):
 im,r=m.render(f);print(f,r.get('bike_grip_error'),r.get('residual'));pt=(i%3*w,i//3*(h+18));o.paste(im.resize((w,h)),pt);ImageDraw.Draw(o).text((pt[0],pt[1]+h),str(f))
o.save(sys.argv[1]+'.jpg',quality=94)
