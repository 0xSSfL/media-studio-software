s=s.replace('if t<21.08:folded(im)','cover(im,8.5,(461,400))\n if t<21.08:chairshirt(im)').replace('19.04,19.64','19.75,20.27')
s=s.replace('19.05,19.53,19.93,20.43','19.82,20.12,20.19,20.55').replace('-.026*reach','+.035*reach').replace('-9*reach','+11*reach')
s=s.replace('21.97,22.58,22.94,23.66','22.02,22.48,22.59,23.03')
s=s.replace("p.grips={'left':left,'right':right}", """if t<24.56:
  left=hold(t,[(19.75,838,475),(20.23,876,502),(20.41,870,498),(20.79,881,493),(21.18,907,467),(21.57,900,449),(21.91,865,441),(22.17,848,426),(22.49,838,405),(22.66,841,412),(22.93,858,443),(23.4,857,470),(23.98,866,506),(24.22,864,508),(24.56,845,485)])
  right=hold(t,[(19.75,963,501),(20.13,987,445),(20.43,973,476),(20.98,1021,437),(21.12,1021,437),(21.33,977,409),(21.55,901,449),(21.91,951,440),(22.17,968,430),(22.49,985,409),(22.66,979,417),(22.98,958,444),(23.28,962,478),(23.83,952,495),(24.22,951,505),(24.56,979,486)])
  if 21.31<=t<21.91:right=hold(t,[(21.31,979,410),(21.54,967,433),(21.91,951,440)])
  p.gaze=hold(t,[(19.75,.9,.94),(20.18,.7,.94),(20.4,1,.28),(21.11,.98,.36),(21.67,.09,.98),(22.66,0,.96),(23.12,.7,.4),(23.95,0,1),(24.55,1,-.2)])
 p.grips={'left':left,'right':right}""")
s=s.replace('t<19.6 or 20.9<t','t<20.29 or 21.48<t').replace('21.43<t<24.35','20.9<t<24.35').replace('-60*reach+145*tuck','-36*reach+145*tuck+51*(1-e(t,19.75,20.22))').replace('-148*tuck-38*pack','-148*tuck-38*pack-63*reach')
s=s.replace("if t<19.59:","if t<20.29:").replace("stamp(im,phone_art(False,round(8+22*phone),.17,True),(L[0],L[1]-12+14*phone));restamp(im,r,'left')","""tile=phone_art(False,round(-8-12*phone),.186,True)
  cy=L[1]-16+23*phone
  # Lower handset disappears behind the sewn left pocket at the body edge.
  rim=N[1]+51
  clip=round(min(tile.height,max(0,rim-cy+.5*tile.height))) if t>=20.04 else tile.height
  tile.paste((0,0,0,0),(0,clip,tile.width,tile.height))
  stamp(im,tile,(L[0],cy));restamp(im,r,'left')""")
s=s.replace('CAP_ON=t>=83.42;NIGHT=t<23.58;', 'global DRAW_T\n DRAW_T=t\n CAP_ON=t>=83.42;NIGHT=t<24.06;')
s=s.replace("def dressed_foot(n,k,sc,ang,flip):","""def dressed_foot(n,k,sc,ang,flip):
 if n=='amin' and k=='torso' and 22.52<DRAW_T<24.06:
  cutoff=round(115+235*globals()['e'](DRAW_T,22.52,24.06))
  day=P._part('amin','torso')[0].convert('RGBA');panel=SLEEP.copy()
  panel.paste(day.crop((0,0,day.width,cutoff)),(0,0))
  return P._warp(panel,P.R.PARTS[n,k]['pivot_px'],sc,ang,flip)""")
s=s.replace(' return bare_stamp(e,gx,gy,b,m,sc,ang,flip) if',""" if n=='amin' and 22.19<DRAW_T<22.98:
  # Short squash into the open collar followed by a spring back.
  dip=globals()['e'](DRAW_T,22.19,22.51)*(1-globals()['e'](DRAW_T,22.55,22.92));pop=globals()['e'](DRAW_T,22.59,22.81)*(1-globals()['e'](DRAW_T,22.81,22.98))
  tile,piv=bare_stamp(e,gx,gy,b,m,round(sc*(1-.28*dip+.036*pop),4),ang,flip)
  if 22.38<DRAW_T<22.71:
   tile=tile.copy();tile.paste((0,0,0,0),(0,round(-piv[1]-21*dip),tile.width,tile.height))
  return tile,piv
 return bare_stamp(e,gx,gy,b,m,sc,ang,flip) if""")
s=s[:s.index(' if 21.08<=t<21.6:')]+"""
 if 21.08<=t<21.57:
  # Right thumb takes the near corner off the chair, the far end swings clear
  # before his other hand catches it. Shoulder seam turns over as he opens it.
  u=e(t,21.08,21.55)
  if t<21.33:
   other=pair((1086,466),(R[0]+16,R[1]+26),e(t,21.08,21.33))
   curvecloth(im,R,other,58-28*u,fold=.65);bridge(im,r,'right',None)
  else:
   v=e(t,21.33,21.57)
   # Fold tucked into the near fist before the free edge spreads left.
   a=pair((R[0]-15,R[1]+25),L,v)
   curvecloth(im,a,R,38+20*v,fold=.8);bridge(im,r,'right',None)
 if 21.57<=t<22.28:
  curvecloth(im,L,R,58-15*e(t,21.89,22.28),fold=.69*(1-e(t,21.57,22.12)),neck=.55*e(t,21.98,22.28))
  for side in ['right','left']:restamp(im,r,side)
 if 22.28<=t<23.99:
  # Open elliptical neck, rolled stripes gathered against the chin. The
  # *same* registered torso gradually unrolls below this seam to the waist.
  v=e(t,22.28,22.51);through=e(t,22.49,22.9);down=e(t,22.52,24.06)
  mid=(L[0]+R[0])*.5;wide=(R[0]-L[0])*.5
  top=(L[1]+R[1])*.5
  hem=lp(top+40,N[1]+74*down+6,through)
  lip=lp(top,hem-10,through)
  dark='#06473e';green='#119683';cream='#f6e5c3'
  layer=Image.new('RGBA',(660,390));d=ImageDraw.Draw(layer);xx=mid-110;yy=lip-40
  def coords(pt):return tuple(round(3*v) for v in (pt[0]-xx,pt[1]-yy))
  def box(a,b,rx,ry):return (*coords((a-rx,b-ry)),*coords((a+rx,b+ry)))
  if through<.98:
   for g0 in (L,R):
    d.line([coords(g0),coords((g0[0],lip+2))],fill=dark,width=14)
    d.line([coords(g0),coords((g0[0],lip+2))],fill=green,width=8)
   rx=wide*(.54+.37*v)*(1-.65*through);ry=(10+8*v)*(1-through)
   d.ellipse(box(mid,top+5,rx,ry),fill='#173a34',outline=green,width=8)
  def band(u,f):
   z=2*u-1
   return coords((mid+wide*z*(1-.10*f*(1-through)),lp(lip+(1-z*z)*(15-13*through),hem+4*(1-z*z),f)+(R[1]-L[1])*.5*z*(1-through)+2*math.sin(u*8+f)))
  for a,b,col in [(0,1,dark),(.07,.9,green),(.26,.47,cream),(.66,.81,cream)]:
   d.polygon([band(i/40,a) for i in range(41)]+[band(i/40,b) for i in range(40,-1,-1)],fill=col)
  if t>23.73:layer.putalpha(layer.getchannel('A').point(lambda a:round(a*(1-e(t,23.73,23.99)))))
  im.alpha_composite(layer.resize((220,130),Image.Resampling.LANCZOS),(round(xx),round(yy)))
  if 22.49<=t<22.91:
   # The nape passes behind the rear collar. Re-expose the emerging face in
   # front of the back seam, with the near rim still overlapping the chin.
   emerged=Image.new('RGBA',(W,H))
   P._place(emerged,P._xhead('amin',ex,round(p.gaze[0]*12),round(p.gaze[1]*9),round(p.blink*8),round(p.mouth*8),round(h/1030,4),round(p.lean+p.head,1),False),N)
   cut=round(lip+12-11*through)
   emerged.paste((0,0,0,0),(0,cut,W,H));im.alpha_composite(emerged)
  for side in ['right','left']:restamp(im,r,side)
"""+s[s.index(' # Leather lip'):]
s=s.replace('if t<20.4:return cam(im,908,438,1.9),receipt','if t<24.72:return cam(im,908,432,1.78),receipt').replace('if t<24.72:return cam(im,888,414,2.21),receipt','')
s=s.replace("'folded' if t<21.08","'chair' if t<21.08").replace("'overhead' if t<23.44","'collar' if t<22.92")


s=s.replace('SLEEP=sleep_torso()', '''SLEEP=sleep_torso()
# Pocket travels with the torso, also underneath the day shirt.
pocket=Image.new('RGBA',SLEEP.size);d=ImageDraw.Draw(pocket)
d.polygon([(38,265),(134,265),(131,309),(94,324),(57,307)],fill='#ab9582',outline='#725948',width=4)
d.line([(43,273),(132,273)],fill='#d8c2a8',width=5)
d.line([(38,265),(134,265)],fill='#503a2f',width=6)
pocket.putalpha(ImageChops.multiply(pocket.getchannel('A'),SLEEP.getchannel('A')))
SLEEP.alpha_composite(pocket)''')
