from PIL import ImageDraw
from direction import *
def foreground(r,p,f,M):
 old=r['restamp']
 def draw(im,k):
  sc=M.factor(im)
  a=p.grips[k] if not 1380<=f<1383 else [(980,338),(1000,308),(1020,280)][f-1380]
  if 1383<=f<1407:
   u=ease(f,1383,1406);a=(1033-123*u,264+61*u)
  # Redraw the visible forearm over the parcel, looping back towards the real shoulder.
  x,y=a
  left=k=='left'
  sh=r['shoulders'][k]
  elbow=(sh[0]+(-26 if left else 32),sh[1]+30)
  if left:
   elbow=(min(x+13,sh[0]-18),sh[1]+27)
   if 1380<=f<1407:elbow=(922,293)
  d=ImageDraw.Draw(im)
  wrist=(x,y-7)
  path=[sh,elbow,wrist]
  for width,colour in [(7,'#341b11'),(4,'#68391b')]:
   d.line([M.xy(v,sc) for v in path],fill=colour,width=width*sc,joint='curve')
  # Keep the original native palm, registered to the same graphic slip.
  hand=M.P._xpart('amin','hand-'+k+'-grip',round(425*sc/1030,4),0,False)
  off=r['wrists'][k];gp=r['grips'][k]
  M.P._place(im,hand,M.xy((x+off[0]-gp[0],y+off[1]-gp[1]),sc))
 r['restamp']=draw
