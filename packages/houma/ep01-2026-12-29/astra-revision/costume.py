# Continuity in original 1280 x 720 world, 12 exposed drawings per second.
RIGHT=(950,597);LEFT=(864,597); KEY=(989,594);HANDLE=(1021,530)
BED_FOLD=(752,425,832,431)
def drop(im,xy,rx,ry,alpha=99):
 x,y=xy
 pad=12;layer=Image.new("RGBA",(rx*2+2*pad,ry*2+2*pad))
 ImageDraw.Draw(layer).ellipse((pad,pad,2*rx+pad,2*ry+pad),fill=(30,16,11,alpha))
 im.alpha_composite(layer.filter(ImageFilter.GaussianBlur(3)),(round(x-rx-pad),round(y-ry-pad)))
@lru_cache(None)
def slipper(side):
 # Open leather heel, canvas top and stitched sole, same pivot as the foot rig.
 q=Image.new('RGBA',(148,78));d=ImageDraw.Draw(q)
 d.rounded_rectangle((4,42,141,73),14,fill='#ac7445',outline='#341d18',width=5)
 d.rounded_rectangle((4,24,141,61),17,fill='#713c25',outline='#351f19',width=5)
 d.ellipse((66,8,138,40),fill='#301b19',outline='#351e17',width=4)
 d.arc((66,9,137,40),0,180,fill='#bf8051',width=6)
 d.polygon([(8,43),(24,21),(66,9),(81,33),(100,47),(58,52)],fill='#8b5131')
 for x in (43,57,71):d.line((x,20,x+10,33),fill='#efd59a',width=5)
 d.line((14,56,127,56),fill='#d59d62',width=3)
 if side=='right':q=ImageOps.mirror(q)
 return q
def loafer(im,side,ankle,k=1,angle=0):
 q=slipper(side);P._place(im,P._warp(q,[103 if side=='left' else 45,34],.228*k,angle,False),ankle)
def bag(im,grip,width=65,angle=0):
 art=prop('backpack');P._place(im,P._warp(art,[107,10],width/art.width,angle,False),grip)
def ring(im,pt,a=0):
 art=prop('keys');P._place(im,P._warp(art,[98,52],.156,a,False),pt)
def floorprops(im,t):
 for side,q in [('left',LEFT),('right',RIGHT)]:
  if (side=='left' and t<31.45) or (side=='right' and t<32.65):
   drop(im,(q[0]+(-6 if side=='left' else 6),605),19,4)
   loafer(im,side,q)
 if t<33.13:drop(im,(990,603),16,4);ring(im,KEY,8)
 if t<34.75:drop(im,(1021,609),35,6);bag(im,HANDLE)
def curvecloth(im,l,r,depth,roll=0,fold=0,neck=0,thread=0,fade=1):
 # Piecewise curved bands around a hollow neckline. Thumb anchors are the
 # ends of the gathered shoulder seams. The hem follows with a short delay.
 x0,y0=l;x1,y1=r
 if x1<x0+9:return
 w=x1-x0;top=min(y0,y1)-72;left=x0-45
 q=Image.new('RGBA',(round((w+116)*3),round((abs(y1-y0)+depth+177)*3)));d=ImageDraw.Draw(q)
 def xy(u,v):
  s=(u-.5)*2;f=(1-s*s)
  x=x0+w*u+neck*(s*(10*math.sin(4.5*v)-10*v)+5*math.sin(2*v+1))+(s*(6*math.sin(v*3.14)-v*roll*6-20*neck*v+2*math.sin(5*v+u*3))+v*(8*fold+1.5*math.sin(u*12.6)))
  y=y0+(y1-y0)*u+v*depth+neck*(s*5*math.cos(v*6)+2.3*math.sin(u*10+v*3))+f*(4+roll*9+4*v+neck*(8*math.sin(v*4.4)+5))+fold*(2*math.sin(7*u+v*3)+v*7)-roll*47*(1-v)
  return (round(3*(x-left)),round(3*(y-top)))
 def band(a,b,col):
  edges=[xy(i/36,a)for i in range(37)]
  if neck>0:edges+=[xy(1,lp(a,b,i/32)) for i in range(1,32)]
  edges+=[xy(i/36,b)for i in range(36,-1,-1)]
  if neck>0:edges+=[xy(0,lp(b,a,i/32)) for i in range(1,32)]
  d.polygon(edges,fill=col)
 def seam(v,col,width):
  d.line([xy(i/36,v) for i in range(37)],fill=col,width=width)
 dark='#08473f';teal='#109587';ivory='#fbeaca'
 for s in (0,1):
  a,b=xy(s,.47*neck);t=2*s-1;lenx=(18+8*neck-15*thread)*3
  d.polygon([(a-48*t,b-7),(a+lenx*t,b+31),(a+(lenx-23)*t,b+90),(a-55*t,b+65)],fill='#077366',outline=dark,width=3)
  d.line([(a+(lenx-9)*t,b+27),(a+(lenx-30)*t,b+84)],fill=ivory,width=5)
 band(0,1,teal)
 for st in (.117,.424,.735):band(st,st+.14,ivory)
 seam(0,dark,5);seam(.965,'#096a60',4);seam(1,dark,4)
 for sg in (0,1):
  d.line([xy(sg,v/30)for v in range(31)],fill=dark,width=4)
  side=[xy(sg,v/30)for v in range(31)]+[xy(.08+.84*sg,v/30) for v in range(30,-1,-1)]
  if neck>0:
   glaze=Image.new('RGBA',q.size);ImageDraw.Draw(glaze).polygon(side,fill=(7,60,56,round(75*neck)));q.alpha_composite(glaze)
  else:d.polygon(side,fill=None)
 for a in (.03,.20,.81,.925):
  d.line([xy(a,.7),xy(a+.012,.86),xy(a,.99)],fill='#176e68',width=2)
 # Foreshortened rib collar, changing depth as he pokes through.
 cx,cy=xy(.5,0);rx=(.18+.265*neck)*w*3;ry=(5+7*neck)*3
 d.ellipse((cx-rx,cy-ry,cx+rx,cy+ry),fill='#153738',outline=dark,width=5)
 d.arc((cx-rx,cy-ry,cx+rx,cy+ry),0,180,fill='#21b6a2',width=6)
 if fold>.4:
  d.line([xy(.61,.04),xy(.6,.7),xy(.63,.99)],fill='#14796c',width=4)
 if fade<1:q.putalpha(q.getchannel('A').point(lambda x:round(x*fade)))
 im.alpha_composite(q.resize((round(q.width/3),round(q.height/3)),Image.Resampling.LANCZOS),(round(left),round(top)))
def folded(im):
 drop(im,(795,464),44,8,128);curvecloth(im,BED_FOLD[:2],BED_FOLD[2:],34,fold=1)
def dressed_foot(n,k,sc,ang,flip):
 if n=='amin' and k.startswith('foot-'):
  left=k.endswith('left')
  if (SHOE_LEFT if left else SHOE_RIGHT):
   return P._warp(slipper('left' if left else 'right'),[103 if left else 45,34],.228*sc*1030/344,ang,flip)
  a=Image.new('RGBA',(85,45));d=ImageDraw.Draw(a)
  d.rounded_rectangle((23,11,78,40),radius=14,fill='#e5d7b9',outline='#563e35',width=3)
  d.line((55,19,75,19),fill='#a1967c',width=4)
  if not left:a=ImageOps.mirror(a)
  return P._warp(a,[68 if left else 17,16],sc,ang,flip)
 return wardrobe_part(n,k,sc,ang,flip)
P._xpart=dressed_foot
@lru_cache(maxsize=20)
def field(expr,flip):
 base=capless(P._head('amin',expr,0,0,0,0))
 return CL._field(base,'amin','head-'+expr,flip,'terrace')
def bridge(im,r,side,target,kind='grip',wrist=0,s=.334):
 # Camera-side forearm goes back in front of the fabric from its joint.
 a=np.array(r['shoulders'][side]);at=P.R.attach('amin')
 u=np.array(at['elbow_'+side])-at['shoulder_'+side];v=np.array(at['wrist_'+side])-at['elbow_'+side]
 b,c=P.R.ik(a,np.array(r['wrists'][side]),np.linalg.norm(u)*s,np.linalg.norm(v)*s,pole=(-.8,.6) if side=='left' else (.8,.65))
 P._p(im,'amin','arm-'+side+'-lower',b,s,P._diff(v,c-b),False)
 restamp(im,r,side)
