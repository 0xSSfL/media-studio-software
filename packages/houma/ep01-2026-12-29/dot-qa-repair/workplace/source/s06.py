"""End of work: last unlabeled order, private phone call, cooperative finish and farewell D075–D085."""
from work_common import *
from action_library import finite_depth_walk,ownership
from PIL import ImageEnhance
T=Timeline(6);set_light(P,'amber');SIDI='سيدي مومن';
# Existing approved exterior plate repurposed as warehouse outside, with actual
# V54 closed wooden door texture registered into its visible entry opening.
ext=Image.open(ART/'work-exterior.png').convert('RGBA');panel=Image.open(ART/'door-closed.png').convert('RGBA').crop((145,0,705,720)).resize((189,438),Image.Resampling.LANCZOS);ext.alpha_composite(panel,(567,0));extcin=CinemaFrame(ext,preset='street',light=(-.7,-1),grain=.20)
DOORFILES=sorted((ROOT/'recovery/door/production/door-frames').glob('*.png'));print('door frames preserved',len(DOORFILES),flush=True)
# Same scene, late warm shade kept coherent across plates and foreground.
def warm(frame):
 im=frame.convert('RGB');im=ImageEnhance.Brightness(im).enhance(.875);r,g,b=im.split();r=r.point(lambda v:min(255,round(v*1.07)));b=b.point(lambda v:round(v*.86));return Image.merge('RGB',(r,g,b))
def render(f):
 t=f/24;q=T.preceding(f);id=q['id'];sp=SP.get(q['speaker']);act=T.action(f);aid=act['action'] if act else ''
 if id=='D079' and aid!='reaction':
  frame=street.start();gp=(795,350);bike=(966,371);p=pose(T,'taher',f,'sheepish',gaze=(.26,.15),head=3,grips={'right':gp,'left':bike},wrist={'right':0,'left':-90},kinds={'right':'grip','left':'grip'});rr=actor(frame,street,'taher',866,650,455,p,True);phone(frame,(rr['grips']['right'][0],rr['grips']['right'][1]-13),47);rr['restamp'](frame,'right');return warm(camera(frame,900,329,2.06)),{'shot':'Taher reassures on phone','cue':id,'bikegrip_error':math.dist(rr['grips']['left'],bike)}
 if aid=='phone-rings' and f-act['start_f']<26:return warm(Image.open(ART/'phone-source.png').resize((W,H))),{'shot':'Si Taher calling','cue':id}
 # Actual preserved door motion occupies late action window, not duplicated.
 if aid=='finish-label-carry-close' and DOORFILES and f>=act['end_f']-36:
  k=min(len(DOORFILES)-1,max(0,f-(act['end_f']-36)));return warm(photo(DOORFILES[k])),{'shot':'actual door closes','cue':id,'door_frame':k}
 if id in ('D084','D085'):
  frame=extcin.start();ax,ag,ah=685,632,390;hx,hg,hh=405,632,407;v=T.q('D084',t)+T.q('D085',t)
  ap=pose(T,'amin',f,'happy',gaze=(-.65,.02),head=3*v,hands={'left':(ax-65,ag-160-40*v)},kinds={'left':'open'});hp=pose(T,'hamza',f,'happy',gaze=(.7,.02),head=-3*v,hands={'right':(hx+65,hg-150-45*v)},kinds={'right':'open'})
  if aid=='farewell':
   ax,af=walk('amin',685,875,ag,ah,t,act['start_f']/24,act['end_f']/24,False,.85);ap.feet=af;ap.gaze=(.68,.02);ap.hands={};ap.kinds={}
  actor(frame,extcin,'hamza',hx,hg,hh,hp);actor(frame,extcin,'amin',ax,ag,ah,ap);
  return warm(camera(frame,640,354,1.02 if aid=='farewell' else 1.18)),{'shot':'outside after door closed, Amin walks away','cue':id}
 frame=work.start();worker_bg(frame,t);ax,ag,ah=948,491,425;hx,hg,hh=680,510,427
 ae='tracking' if id in ('D075','D077','D078','D080') else 'sheepish' if id in ('D081','D082') else 'happy';he='tracking' if id in ('D076','D077','D078','D080','D083') else 'happy'
 aq=T.q('D075',t)+T.q('D077',t)+T.q('D082',t);hq=T.q('D076',t)+T.q('D081',t)+T.q('D083',t)
 ap=pose(T,'amin',f,ae,gaze=(-.64,.40 if id in ('D075','D077','D083') else .04),head=3*aq,lean=-2*aq,hands={'left':(ax-67-30*aq,ag-136-49*aq)},kinds={'left':'open'})
 hp=pose(T,'hamza',f,he,gaze=(.65,.45 if id in ('D076','D078','D080') else .04),head=-3*hq,lean=2*hq,hands={'right':(hx+65+35*hq,hg-138-50*hq)},kinds={'right':'open'})
 oncall=id in ('D078','D079','D080');ph=(ax-104,ag-251)
 if oncall:ap.grips={'left':ph};ap.wrist={'left':0};ap.kinds={'left':'grip'}
 # Last job: label actually attached before the two actors lift the order
 # together; consistent box contact throughout carry/action.
 lift=id=='D083' or aid=='finish-label-carry-close';cx,cy,cw=833,326,165;released=False;checked=f>=842
 # Time-cut: late amber window/clockless environment; then one final parcel
 # enters on Hamza's hand from shelving, while Amin returns to bench.
 if f<18:return warm(camera(frame,250,310,1.92)),{'shot':'later afternoon sunlight insert','cue':id}
 if f<60:
  u=e(t,18/24,59/24);cx,cy=mix(572,833,u),mix(368,326,u);hp.grips={'right':box_anchors(cx,cy,cw)['left']};hp.wrist={'right':0};hp.kinds={'right':'grip'}
 if 811<=f<842:
  lp=ownership(t,811/24,842/24,(1024,350),(cx-4,cy+parcel.height*cw/parcel.width*.19))[0];ap.grips={'left':lp};ap.wrist={'left':0};ap.kinds={'left':'grip'}
 if lift and checked:
  u=e(t,842/24,T.b('D083'));cy-=26*u
  if aid=='finish-label-carry-close':
   # Two people first carry the parcel across the foreground, then crouch
   # with BOTH palms maintaining ownership until its bottom meets the SAME
   # visible floor plane as their planted feet. The final floor shadow is
   # not a substitute for contact: box bottom is tied to ground geometry.
   a=act['start_f']/24;walkend=934/24;lowerstart=934/24;lowerend=950/24;release=952/24
   v=e(t,a,walkend);low=e(t,lowerstart,lowerend);cx=mix(833,455,v);cw=mix(165,110,v)
   floor_y=532.;finalcy=floor_y-(parcel.height*cw/parcel.width)*.5
   cy=mix(mix(300,400,v),finalcy,low)
   ax,ag,ah,af=finite_depth_walk(anchor,'amin',(948,491,425),(565,532,425),t,a,walkend,False,.85)
   hx,hg,hh,hf=finite_depth_walk(anchor,'hamza',(680,510,427),(345,532,427),t,a,walkend,False,.85)
   ap.feet=af;hp.feet=hf
   # Coherent descent and remaining crouch as hands release. Stand-up is
   # subsequently ellipsed by established closing-door shot.
   crouch=.22*low
   ap.squat+=crouch;hp.squat+=crouch;ap.lean-=3*low;hp.lean+=3*low
   released=t>=release

  ba=box_anchors(cx,cy,cw);ap.grips={'left':ba['right']};ap.wrist={'left':0};ap.kinds={'left':'grip'};hp.grips={'right':ba['left']};hp.wrist={'right':0};hp.kinds={'right':'grip'}
  if released:
   # Palms visibly rise away from a stationary grounded parcel.
   r=e(t,release,957/24);ap.grips={};ap.hands={'left':(ba['right'][0]+10*r,ba['right'][1]-32*r)};hp.grips={};hp.hands={'right':(ba['left'][0]-10*r,ba['left'][1]-32*r)}
 hr=actor(frame,work,'hamza',hx,hg,hh,hp);ar=actor(frame,work,'amin',ax,ag,ah,ap);tablemask(frame)
 if aid=='finish-label-carry-close' and cy>443:
  yy=532;shadow=Image.new('RGBA',(W,H));ImageDraw.Draw(shadow).ellipse((cx-cw*.56,yy-9,cx+cw*.56,yy+9),fill=(53,37,25,105));frame.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(4)))
 box(frame,cx,cy,cw,SIDI if checked else None,checked)
 if f<842 and (f<811):label(frame,SIDI,1024,350,105,28)
 if 811<=f<842:
  gp=ar['grips']['left'];label(frame,SIDI,*gp,94,25);ar['restamp'](frame,'left')
 if 18<=f<60:hr['restamp'](frame,'right')
 if oncall:phone(frame,(ar['grips']['left'][0]+3,ar['grips']['left'][1]-12),47,tilt=8);ar['restamp'](frame,'left')
 if lift and checked and not released:ar['restamp'](frame,'left');hr['restamp'](frame,'right')
 if aid in ('establish','finish-label-carry-close') or id in ('D075','D076','D077','D083'):x,y,z,l=(746,352,1.10,'last order and responsibility')
 elif id in ('D078','D080'):x,y,z,l=(948,289,1.92,'Amin phone reply')
 elif sp=='hamza':x,y,z,l=(680,310,1.85,'Hamza jokes about tea')
 else:x,y,z,l=(949,300,1.85,'Amin uncertain')
 return warm(camera(frame,x,y,z)),{'shot':l,'cue':id,'checked':checked,'box_bottom':cy+parcel.height*cw/parcel.width*.5,'support':'floor' if released else 'hands' if lift and checked else 'bench','box_a_error':math.dist(ar['grips']['left'],ba['right']) if lift and checked and not released else None,'box_h_error':math.dist(hr['grips']['right'],ba['left']) if lift and checked and not released else None}
