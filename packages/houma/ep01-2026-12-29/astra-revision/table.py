 if t>=59.8:
  item(im,'bread',(496,541),66);item(im,'oil',(610,540),65)
  if 61.0<t<61.95:
   k=ar['grips']['right'];item(im,'bread',(k[0]-3,k[1]-9),20);bridge(im,ar,'right',None,s=ah/1030)
 if 59.0<=t<60.7:
  k=sr['grips']['right'];item(im,'teapot',(k[0]-11,k[1]-13),74);restamp(im,sr,'right')
 elif t>=60.7:item(im,'teapot',(750,505),75)
 if t>=60.7:
  k=ar['grips']['right'] if 62.72<=t<65.25 else (482,509)
  item(im,'tea',(k[0]-6,k[1]-6),33,19*tea_u);steam(im,k[0]-6,k[1]-29,t,.66)
  if 62.45<t<65.67:bridge(im,ar,'right',None,s=ah/1030)
 if 75.5<t<77.38:
  k=sr['grips']['right'];item(im,'foodbag',(k[0]-12,k[1]+9),52);restamp(im,sr,'right')
 elif 77.38<=t<79.08:
  u=clamp((t-77.38)/1.65);item(im,'foodbag',(lp(749,491,1-(1-u)**2),521),52,-4*math.sin(math.pi*u))
  if t>78.76:bridge(im,ar,'right',None,s=ah/1030)
 elif 79.08<=t<80.56:
  side='left' if t>=79.84 else 'right';k=ar['grips'][side]
  item(im,'foodbag',(k[0],k[1]+6),52-16*e(t,80.19,80.55));bridge(im,ar,side,None,s=ah/1030)
 if t<39.8:handle=ar['grips']['right']
 elif t<83.5:handle=(305,567)
 else:handle=ar['grips']['left']
 bag(im,handle,65*ah/348)
 if t<39.8:restamp(im,ar,'right')
 elif t>=83.4 or 80.05<t<81.33:restamp(im,ar,'left')
 # One cap sits on the chair back. Its only free interval is an intentional
 # short ballistic toss, launched from the thumb and settled on a bowed head.
 if t<81.66:cap_stamp(im,(302,503),81,-10)
 elif t<82.67:
  k=ar['grips']['left'];cap_stamp(im,(k[0]-8,k[1]-11),82+12*e(t,82,82.67),-10+39*e(t,82.24,82.67));restamp(im,ar,'left')
 elif t<83.42:
  u=clamp((t-82.67)/.64);angle=-14*bow
  dest=np.array(ar['neck'])+P._rot(np.array([-77,-414])*ah/1030,angle)
  pos=np.array(pair((262,430),dest,u));pos[1]-=4*91*u*(1-u)
  layer=P._warp(CAP_ART,[166,97],lp(94/332,ah/1030,u),lp(-29,angle,u),False)
  P._place(im,layer,pos)
 if t>=91.8:im.alpha_composite(DOOR)
