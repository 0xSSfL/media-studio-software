def chairshirt(im):
 # Backrest runs from (1032,440) to (1095,486). The back panel folds over it.
 drop(im,(1060,505),40,11,99)
 curvecloth(im,(1021,437),(1086,466),58,fold=.65)
def cover(im,t,edge):
 # Re-drape the painted throw in bed space. Knees rise before the hem is pushed aside.
 x,y=edge; lift=e(t,1.32,1.95)*(1-e(t,2.06,2.97))+e(t,4.37,5.19)*(1-e(t,5.68,6.54))
 v=e(t,6.08,7.84)
 lo=round(x)-16;w=592-lo;xx=np.arange(w)+lo
 u=np.clip((xx-x)/(583-x),0,1)
 def bump(center,r):return np.exp(-((xx-center)/r)**2)
 top=y+12*u+5*np.sin(14*u)-(16+27*lift)*(1-v)*bump(390,30)-18*(1-v)*bump(436,17)-18*v*bump(475,24)
 bottom=503+14*np.sin(u*3.2)-7*u+8*v
 yy=np.arange(315,539)[:,None];f=(yy-top)/(bottom-top)
 a=xx-x-13*f**2+6*np.sin(6*f)-np.clip((f-.85)*7,0,1)**2*11
 uv=np.clip(f,0,1)
 tex=QUILT[(uv*104).astype(int),np.clip((u*214+3*np.sin(uv*5)).astype(int),0,214)]
 shade=.95+.23*np.exp(-((f-.065)/.07)**2)-.21*uv+.17*np.sin(18*u+2*f)+.13*np.cos(36*u+3*f)
 shade+=.28*np.exp(-((a-5)/3)**2)-.25*np.exp(-((a-13)/4)**2)
 rgb=np.clip(tex*shade[:,:,None],0,255).astype('uint8')
 rgb[((f>.78)&(f<.81))|((f>.844)&(f<.855))]=[164,110,61]
 m=np.clip(np.minimum.reduce([a,f*98,(1-f)*98])+.5,0,1)*np.clip((581-xx)/61,0,1)
 layer=Image.fromarray(np.dstack([rgb,(255*m).astype('uint8')]))
 im.alpha_composite(layer,(lo,315))
QUILT=np.array(bed.crop((550,404,765,509)).convert('RGB'))
def hip_leg(im,side,a,b,c,seat,angle):
 at=P.R.attach('amin');A=np.array(a);B=np.array(b);C=np.array(c)
 pen=ImageDraw.Draw(im)
 pen.line([tuple(seat),tuple(A),tuple(B),tuple(C)],fill='#412415',width=4,joint='curve')
 for k,one,two,start,end in [('upper','hip','knee',A,B),('lower','knee','ankle',B,C)]:
  v=np.array(at[two+'_'+side])-at[one+'_'+side];d=end-start
  P._p(im,'amin','leg-'+side+'-'+k,start,round(np.linalg.norm(d)/np.linalg.norm(v),4),P._diff(v,d),False)
 P._p(im,'amin','foot-'+side,C,.334,angle,False)
def stride(t):
 # Ten alternating steps, each foot stays in world space through stance.
 p=clamp((t-16.58)/3.17)*10
 def station(i):
  q=i/10
  return 317+591*(q-math.sin(2*math.pi*q)*.044)
 def hit(i,j):
  if i<=0:return (293+48*j,597)
  if i>=9:return (891+34*j,597)
  return station(i+.51)+4*(2*j-1),597+19*math.sin(i*.31)**2+13*e(i,6,8)
 feet=[]
 for j in range(2):
  i=math.floor((p-j)/2)*2+j;u=clamp(p-i)
  a,b=hit(i,j),hit(i+2,j)
  if i<0:a=b=hit(0,j)
  # Land left on odd strikes, right on even ones.
  if i>=0:a=hit(i-1,j) if i else hit(0,j);b=hit(i+1,j)
  x,y=pair(a,b,u*u*(3-2*u));lift=math.sin(math.pi*u)
  feet.append((x,y-lift*31,lift))
 sx=station(p)
 turn=e(p,0,1.05)*(1-e(p,8.68,10))
 height=max(y-math.sqrt(max(40,85**2-(x-sx-(2*j-1)*(28-23*turn))**2)) for j,(x,y,_) in enumerate(feet))
 return sx,max(515,height+1.5+4*math.sin(p*math.pi)**2),feet,turn,p
def bedroom(t):
 im=bed_dressed.copy();chairshirt(im);floorprops(im,t)
 h=344;s=h/1030;rise=e(t,6.07,8.4);sweep=e(t,6.13,7.83)
 lean=e(t,10.52,11.32)*(1-e(t,11.56,12.33))
 kick=e(t,4.4,5.14)*(1-e(t,5.69,6.47));breath=math.sin(t*2.51)
 start=e(t,15.45,15.89);stand=e(t,16.12,16.58);run=t>=16.58
 x,y,rot,hd=hold(t,[(0,353,435,-78,-65),(1.61,353,435,-78,-65),(2.95,338,438,-78,-58),(3.28,338,438,-78,-58),(4.13,351,435,-79,-64),(5.3,351,431,-74,-55),(6.01,351,435,-75,-60),(6.67,349,444,-43,-34),(7.4,341,460,-10,-9),(8.16,317,491,6,7),(8.76,309,494,-4,0),(9.5,309,494,-7,-8),(10.4,309,494,0,2),(11.34,285,493,-16,-19),(11.52,285,493,-16,-19),(12.39,311,494,2,-4),(13.35,312,494,-4,-9),(14.48,313,493,1,3),(15.38,313,493,1,3),(15.66,309,482,-10,-12),(15.98,324,516,6,2),(16.17,329,541,19,13),(16.58,317,515,8,7)])
 phase=turn=0
 if run:
  x,y,feet,turn,p=stride(t);phase=math.sin((p-.5)*math.pi)*turn
  rot=8+4*turn-8*e(p,8.7,10);hd=7+3*turn+2*phase
 else:y+=1.6*breath*(1-e(t,14.3,15.5))
 hip=np.array([x,y]);neck=hip-P._rot((-.42,77.32),rot)
 edge=(284+4*breath*(1-sweep)+177*sweep,389-3*breath*(1-sweep)-15*math.sin(math.pi*sweep)+11*sweep)
 shadow(im,(150+147*rise,406+60*rise,454-63*rise,481+32*rise),round(78*(1-stand)))
 if t>7.4:drop(im,(x,605+(y-515)*.38 if run else 605),75,9,67)
 cel=Image.new('RGBA',(W,H));legs={}
 for j in [1,0]:
  side=['left','right'][j];sg=2*j-1
  a=hip+P._rot((sg*(28-23*turn),0),-72*(1-e(t,6.36,8.11)))
  seat=hip+P._rot((sg*18,-17),rot)
  if not run:
   u=t+(j-.5)*.37
   kx,ky,cx,cy,ang=hold(u,[(0,396,435-24*sg,437,435-26*sg,-69*sg),(5.4,396,420-24*sg,432,434-26*sg,-65*sg),(6.46,395,431-21*sg,437,439-26*sg,-57*sg),(7.15,380+sg*17,454-12*sg,422+sg*17,468-12*sg,-44*sg),(7.58,349+sg*32,488,378+sg*37,521,-23*sg),(8.28,321+sg*44,515,319+sg*44,556,6*sg),(8.84,308+sg*43,521,303+sg*44,563,2*sg)])
   k=np.array([kx,ky]);c=np.array([cx,cy])
   if u>=8.28:
    swing=(6+10*kick)*math.sin((t-8.1)*4+j*2)*math.exp(-(t-8.5)*.18)
    k=pair(k,(x+sg*43,y+25),e(u,8.28,8.85))
    c=pair(c,(x+sg*41+swing,y+68-.08*swing**2),e(u,8.28,8.85))
    plant=e(t,15.67+.13*j,15.96+.15*j)
    c=pair(c,(293+48*j,597),plant)
    k=pair(k,(317+sg*53,563),plant);k=pair(k,(317+sg*37,555),stand);ang*=1-plant
  else:
   cx,cy,lift=feet[j];c=(cx,cy);ang=(21*math.sin(math.pi*p))*lift
   d=np.array(c)-a;norm=np.linalg.norm(d);mid=(a+c)*.5
   k=mid+np.array([d[1],-d[0]])/norm*math.sqrt(max(0,42.6**2-(norm*.5)**2))*lp(sg,1,turn)
  if c[1]>575:drop(im,(c[0]+5*sg,c[1]+8),15,4,round(147*e(c[1],575,595)))
  hip_leg(cel,side,a,k,c,seat,ang);legs[side]=[tuple(map(float,a)),tuple(map(float,k)),tuple(map(float,c))]
 torso_stamp(cel,neck,s,rot,True)
 for sg in [-1,1]:
  ImageDraw.Draw(cel).line([tuple(neck+P._rot((i*sg,4),rot)) for i in (41,54)],fill='#412415',width=4)
 if run:cover(im,t,edge)
 im.alpha_composite(cel)
 if t<11.42:table_phone(im,t<3.2)
 lt=hold(t,[(0,255,510),(1.6,255,510),(2.79,212,457),(3.09,204,463),(3.27,204,463),(3.96,247,502),(4.45,247,502),(5.17,214,464),(5.72,214,464),(6.5,255,495),(7.42,286,484),(8.74,246,478),(9.75,221,401),(10.4,237,456),(11.29,204,469),(11.52,204,469),(12.38,234,386),(13.11,230,398),(13.94,244,374),(14.4,244,371),(15.45,244,371),(15.7,204,399),(16.19,239,471),(16.58,255,452)])
 rt=hold(t,[(0,298,391),(4.52,298,391),(5.1,352,347),(5.53,352,347),(6.1,285,390),(7.56,438,396),(7.9,426,457),(8.53,383,475),(9.68,425,422),(10.42,375,476),(11.45,360,472),(12.53,386,465),(13.21,347,371),(13.5,349,374),(14.2,384,467),(15.42,384,467),(15.77,414,397),(16.12,394,492),(16.34,394,492),(16.58,400,492)])
 if 6.11<t<7.86:rt=pair((edge[0]+4,edge[1]+2),(425,457),e(t,7.58,7.86))
 if run:
  lt=(x-62+23*phase,y-63+16*e(p,9,10)-12*phase)
  rt=(x+73-18*phase-18*e(p,9,10),y-23+8*phase)
 pick=e(t,11.42,12.17)
 arm=Image.new('RGBA',(W,H));arm2=Image.new('RGBA',(W,H))
 c=arm_draw(arm,neck,s,rot,'left',lt,-32+83*pick+97*e(t,2.25,3.05)*(1-e(t,3.25,3.82)),'grip' if t>=11.28 else 'open')
 cr=arm_draw(arm2,neck,s,rot,'right',rt,40*kick,'grip' if 5.96<t<7.64 else 'open')
 im.alpha_composite(arm2)
 if not run:cover(im,t,edge)
 ex='sad' if t<4.47 else 'neutral' if t<8.81 else 'tracking' if t<15.46 else 'shocked' if t<18.89 else 'tracking'
 b=8 if t<4.49 else round(8*blink(t,[5.68,7.46,8.82,10.52,13.8,15.18,16.14,17.88,19.37]))
 cue=active(t);m=round(energy(t)*8) if cue and cue['speaker']=='amin' else 0
 P._place(im,P._xhead('amin',ex,-8 if t<15.74 else 11,7 if t<15.49 or t>19 else 1,b,m,s,round(hd,1),False),neck)
 if 5.94<t<7.88 or 12.88<t<13.84:im.alpha_composite(arm2)
 if t>=11.42:table_phone(im,False,pick,c)
 im.alpha_composite(arm)
 if 14.05<t<15.83:
  # A brief graphic echo of the digits, keeping his feet on screen.
  f=e(t,14.05,14.3)*(1-e(t,15.49,15.83))
  if f>.12:
   tile=Image.new('RGBA',(184,84));d=ImageDraw.Draw(tile);d.rounded_rectangle((1,1,182,69),20,fill='#173639',outline='#ffe6b5',width=3);d.text((17,6),'08:15',font=ImageFont.truetype(FONT,50),fill='#fff2cc');d.polygon([(29,66),(13,83),(55,66)],fill='#173639')
   stamp(im,tile.resize((round(157*f),round(72*f)),Image.Resampling.LANCZOS),(510,282))
 cx,cy,z=hold(t,[(0,640,360,1),(1,640,360,1),(2.7,350,411,1.82),(5.7,350,411,1.82),(8.33,373,398,1.68),(13.28,371,391,1.72),(15.62,371,391,1.72),(16.9,477,395,1.35),(17.76,666,402,1.32),(19.74,908,432,1.78)])
 return cam(im,cx,cy,z),dict(shot='bed to chair',hip=tuple(map(float,hip)),legs=legs,neck=tuple(neck),phone_wrist=c,phone_held=t>=11.42,alarm=t<3.2,bracing_hand=cr)
