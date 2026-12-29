from pathlib import Path
src=Path('../astra-revision/day/source')
s=Path('lane.py').read_text()
s=s.replace('if f<787:', 'if f<783:').replace('(640,1030,','(640,1028,').replace('(1005,1285,','(1028,1292,').replace('(1383,1770,','(1385,1714,').replace('(1773,2098,','(1714,2098,')
s=s.replace('712,153,400','712,126,385').replace('734,144,422','734,123,414').replace('980,161,419','980,137,409').replace('1318,171,418','1318,146,412').replace('1357,179,497','1357,156,491').replace('1768,161,388','1768,125,378').replace('1790,150,364','1790,122,352')
s=s.replace('ap.turn=.81','ap.turn=.81').replace('squat=down,feet=af','squat=down*.66,feet=af').replace("ap.kinds={'right':'open','left':'grip'}","ap.kinds={'right':'open','left':'grip'};ap.elbows={'left':(-.32,.86),'right':(.4,.94)}")
s=s.replace("if 689<=f<763 or 889<=f<929 or 1754<=f<1817 or 1989<f<2016:ex='happy'","if 689<=f<713 or 889<=f<910 or 1754<=f<1776 or 1989<f<2006:ex='happy'\n elif 713<=f<776 or 910<=f<930 or 1776<=f<1830:ex='sheepish'")
s=s.replace('if f>=693:plant(tp,\'taher\',835,650,455,True,0)',"""if f>=693:
   # Plant at actual arrival. Reach remains inside the arm's available radius.
   tp.hip_roll=0
   for key in ('left','right'): tp.feet[key]=anchor('taher',835,650,455,key,True)""")
s=s.replace('if 696<=f<1993:plant','if 696<=f<1993:plant')
s=s.replace('if f<642:ex=', 'if f<642:ex=')
Path('s02.py').write_text(s)
# Use the original open-mouth drawing on the newer listening expressions too.
a=(src/'character_faces.py').read_text()
i=a.index('        if mouth>2:');j=a.index('        return out',i)
a=a[:i]+"""        if mouth>=2:
            lip=P._speech_shape(n)
            w=round(W*(.068+.0058*mouth));h=max(3,round(H*.010*mouth))
            lip=lip.resize((w,h),Image.Resampling.LANCZOS)
            out.alpha_composite(lip,(int(mx-w/2),int(my-.4*h)))
"""+a[j:]
a=a.replace("gxd=-.18;gyd=.065","gxd=-.02;gyd=.02")
Path('character_faces.py').write_text(a)
if Path('ride.py').exists():
 s=(src/'s03.py').read_text()
 s=s[:s.index('def render(f):')]+Path('ride.py').read_text()+'\n'+s[s.index('def render(f):'):]
 s=s[:s.index(' frame=bus.start();u=')]+' frame=ride(f)\n'+s[s.index(' # The same passenger'):]
 Path('s03.py').write_text(s)

s=Path('s03.py').read_text().replace('gaze=(.7,.45)','gaze=(-.93,.74)').replace("left':(1181,525)","left':(1181,445+87*e(t,a,a+.74))")
s=s.replace("  if t>a+3.5:", """  if t<a+.84:
   panel=Image.new('RGBA',(W,H));phone(panel,(ar['grips']['left'][0]+1,ar['grips']['left'][1]-13),47,tilt=-7)
   line=round(ar['shoulders']['left'][1]+.070*h)
   panel.paste((0,0,0,0),(0,line,W,H));frame.alpha_composite(panel);ar['restamp'](frame,'left')
  if t>a+3.5:""")
s=s.replace('tilt=1.3*math.sin(t*1.4)','tilt=1.55*math.sin(t*1.38)+.8*math.sin(3.2*t)').replace('gp=(x+72,g-251)','gp=(x+72,g-251+38*e(t,T.b("D043")-.38,T.b("D043")))')
s=s.replace('head=5*hold,lean=3*hold','head=5*hold-2.4*math.sin(t*1.21),lean=3*hold-.84*math.sin(t*1.38)')
Path('s03.py').write_text(s)
