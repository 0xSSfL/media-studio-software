def dressing(t):
 im=dress_cinema.start();x,g,h=908,605,344
 floorprops(im,t)
 if t<21.08:folded(im)
 if t<21.08:
  # Handset travels in with him. He slips it into the front pocket.
  phone=e(t,19.04,19.64)
 def pulse(a,b,c,d):return e(t,a,b)*(1-e(t,c,d))
 mistake=pulse(19.05,19.53,19.93,20.43)
 reach=pulse(20.29,21.03,21.21,21.96)
 tuck=pulse(21.97,22.58,22.94,23.66)
 search=pulse(25.48,26.67,28.85,29.8)
 stoop=pulse(32.69,33.1,33.32,34.03)
 pack=pulse(33.6,34.06,34.83,35.32)
 lstep=e(t,30.79,31.45);rstep=e(t,31.93,32.65)
 def foot(q,f,u,up):
  a=pair(q,f,u);return (a[0],a[1]-up*math.sin(math.pi*u))
 feet={'left':foot((891,597),LEFT,lstep,27),'right':foot((925,597),RIGHT,max(mistake*.91,rstep),21)}
 # Pass over the opening, then lower the sock into it with body weight on the other foot.
 lsin=math.sin(math.pi*lstep);rsin=math.sin(math.pi*rstep)
 load=lsin-rsin
 shift=-.047*mistake-.026*reach+.043*load+.023*stoop+.05*pack+.023*search
 squat=.009+.012*mistake+.018*reach+.047*tuck+.012*search+.008*(lsin+rsin)+.146*stoop+.046*pack
 lean=-5*mistake-9*reach+3*tuck+9*search+4*load+40*stoop+18*pack
 head=hold(t,[(19,7),(19.55,13),(19.9,3),(20.22,12),(20.7,-4),(21.1,-3),(21.9,2),(22.42,-6),(22.8,4),(23.38,8),(24.45,2),(25.1,12),(25.87,-5),(27.3,5),(28.05,-8),(29.25,2),(30.36,-5),(30.76,8),(31.52,-8),(32.46,10),(33.17,-23),(34,0),(35.3,1)])[0]
 ex='shocked' if t<19.4 else 'tracking' if t<19.82 else 'wince' if t<20.37 else 'tracking' if t<22.12 else 'wince' if t<23.22 else 'sheepish' if t<24.4 else 'tracking' if t<27.1 else 'sad' if t<29.28 else 'tracking' if t<30.76 else 'neutral' if t<32.76 else 'sheepish' if t<34.1 else 'tracking'
 gaze=hold(t,[(19,.8,.65),(19.73,.7,.9),(19.95,-.3,.97),(20.17,-1,.3),(21.4,-.95,.6),(22,0,.95),(23.83,0,.95),(24.45,1,-.2),(25.41,.97,-.3),(26.16,.9,.65),(27.1,-.85,.93),(27.92,.52,.55),(29,1,.12),(30.42,.9,-.2),(30.72,-.5,.9),(31.52,.86,.92),(33.86,.96,.8),(35.1,1,.1)])
 p=authored_pose(t,'amin',ex,gaze,head,lean,shift,squat,feet)
 p.hip_roll=0;p.blink=blink(t,[19.86,21.37,22.48,23.12,24.69,26.11,28.23,30.6,31.62,33.61,35.42,37.45])
 # Both wrists have actual local palm offsets. Only the first edge is held at lift.
 left=hold(t,[(19,844,468),(19.6,877,506),(19.84,854,503),(20.28,849,488),(21.0,832,431),(21.16,832,431),(21.59,853,434),(21.93,857,436),(22.12,850,425),(22.39,838,420),(22.7,833,412),(22.98,833,416),(23.37,850,456),(23.99,866,499),(24.26,864,506),(24.56,845,485),(25.25,844,502),(26.4,882,492),(27.16,861,506),(28,823,466),(29.25,820,447),(29.91,844,502),(30.65,845,497),(31.12,832,438),(31.57,844,498),(32.28,819,442),(32.65,854,504),(33.13,905,550),(33.4,901,545),(34.08,942,534),(34.65,939,531),(35.31,851,493)])
 right=hold(t,[(19,963,497),(19.5,987,444),(19.93,961,474),(20.33,947,487),(21.06,938,483),(21.6,903,449),(21.87,936,432),(22.1,967,428),(22.4,977,414),(22.74,986,414),(23.02,985,422),(23.42,967,467),(23.95,950,501),(24.24,951,506),(24.66,979,486),(25.41,963,484),(26.71,1042,460),(27.52,1026,475),(28.19,1011,451),(29.19,1018,427),(29.88,973,493),(30.64,969,484),(31.1,1016,452),(31.57,966,495),(32.28,994,437),(32.65,977,496),(33.11,*KEY),(33.26,*KEY),(33.61,1013,523),(34.04,1023,510),(34.36,1026,544),(34.6,*HANDLE),(34.85,*HANDLE),(35.3,998,502)])
 p.grips={'left':left,'right':right};p.kinds={'left':'grip' if t<19.6 or 20.9<t<24.35 else 'open','right':'grip' if 21.43<t<24.35 or t>32.9 else 'open'}
 p.wrist={'left':-60*reach+145*tuck,'right':-148*tuck-38*pack}
 receipt={'t':t,'shirt':'folded' if t<21.08 else 'held' if t<21.6 else 'spread' if t<22.3 else 'overhead' if t<23.44 else 'settling' if t<24.24 else 'worn','keys':'floor' if t<33.13 else 'hand' if t<34.36 else 'bag'}
 if t>=35.3:
  w=walking(t,35.3,38.1,((908,605,344),(1125,571,318)))
  x,g,h=w['x'],w['g'],w['h'];phase=w['arm_phase'];p.feet=w['feet']
  for j,side in enumerate(['left','right']):
   u=e(t,35.3+.35*j+.028,35.3+.35*j+.322)
   v=p.feet[side];p.feet[side]=(v[0]+(1-u)*(-18.28 if not j else 16.78),v[1]+.02*(1-u))
  p.lean=w['lean'];p.squat=w['squat']-.027;p.shift=w['shift']
  p.grips={'right':(x+h*.243,g-h*.31+phase*h*.017),'left':(x-h*.18,g-h*.345-phase*h*.06)};receipt['gait']=w
 r=composite_actor(im,'amin',x,g,h,p,False,dress_cinema)
 L,R=r['grips']['left'],r['grips']['right'];N=r['neck']
 receipt.update(grips=r['grips'],neck=N,ankles=r['ankles'],target=p.grips)
 if t<19.59:
  stamp(im,phone_art(False,round(8+22*phone),.17,True),(L[0],L[1]-12+14*phone));restamp(im,r,'left')
 if 21.08<=t<21.6:
  u=e(t,21.08,21.59);a=pair((L[0]-80,L[1]-6),L,u);b=pair(L,R,u)
  curvecloth(im,a,b,34+16*u,fold=1);restamp(im,r,'left')
 if 21.6<=t<24.24:
  thread=e(t,22.81,23.66);s=e(t,23.34,23.98)
  # The leading seam travels past the head, then the collar reveals
  # the eyes first and the chin last. Hands remain on the gathered sides.
  collar=hold(t,[(21.6,442),(22,429),(22.25,392),(22.5,344),(22.68,307),(22.92,371),(23.26,409),(23.51,438),(24.24,439)])[0]
  lower=hold(t,[(21.6,489),(22,501),(22.35,484),(22.6,486),(22.92,482),(23.38,496),(23.94,515),(24.24,514)])[0]
  B=e(t,22.22,22.55)*(1-e(t,23.09,23.42))
  width=max(31,R[0]-L[0]+18*B)
  mid=(L[0]+R[0])/2;slant=(R[1]-L[1])*.55
  a=(mid-width/2,collar-slant*.5);b=(mid+width/2,collar+slant*.5)
  curvecloth(im,a,b,lower-collar,fold=1-e(t,21.64,22.25),neck=B,thread=thread,fade=1-e(t,23.64,24.17))
  for side in ['right','left']:bridge(im,r,side,None)
 # Leather lip in front of the entering sock. This is part of the same
 # shoe and never translates before the heel has actually landed.
 for side,q,u in [('left',LEFT,lstep),('right',RIGHT,max(mistake*.91,rstep))]:
  if .78<u<1:
   cut=slipper(side).copy();cut.paste((0,0,0,0),(0,0,148,33))
   P._place(im,P._warp(cut,[103 if side=='left' else 45,34],.228,0,False),q)
 if 33.13<=t<34.36:
  ring(im,R,10+22*math.sin((t-33.13)*6));restamp(im,r,'right')
 if t>=34.75:
  bag(im,R,65*h/344,5*math.sin(8*(t-34.75)));restamp(im,r,'right')
 # Foreground chair passes in front of shins and satchel as he exits.
 if t>=35.3 and x>978:im.alpha_composite(CHAIR)
 if t<20.4:return cam(im,908,438,1.9),receipt
 if t<24.72:return cam(im,888,414,2.21),receipt
 if t<30.65:return cam(im,937,411,1.97),receipt
 if t<32.67:return cam(im,941,534,3.47),receipt
 if t<35.33:return cam(im,955,463,1.88),receipt
 return cam(im,957,415,1.32),receipt
