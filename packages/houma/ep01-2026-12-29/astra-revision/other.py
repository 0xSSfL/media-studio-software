# Full cloth and bedside props are established in the very first drawing.
s=s.replace("im=bed.copy();item(im,'backpack',(1120,591),79);item(im,'keys',(990,565),27);cap_stamp(im,(1160,451),65,-8)","im=bed_dressed.copy();folded(im);floorprops(im,t)")
s=s.replace("def table_phone(im,on):","def table_phone(im,on,pick=0,grip=None):")
s=s.replace("src=np.array([[0,0],[149", """if grip is not None:
  # Rotate continuously off the tabletop about the edge held by the left thumb.
  final=np.array([[-18,-35],[10,-31],[3,13],[-24,9]],float)
  dst=(dst-[204,469])*(1-pick)+final*pick+np.array(grip)
 src=np.array([[0,0],[149""")
s=s.replace("s=.36\n # Sleep","""s=.36
 picklean=e(t,10.55,11.34)*(1-e(t,11.48,12.33))
 neck=pair(neck,(262,405),picklean);head_ang-=14*picklean;body_ang-=9*picklean
 # Sleep""")
s=s.replace("picked=e(t,11.4,12.02);phone_held=t>=11.4","""# Throw rolls away across the lap. Texture is sampled from this same bedding.
 lift=e(t,1.44,2.1)*(1-e(t,2.2,2.76))
 fx=round(300-11*lift-63*rise);fy=round(408+20*rise-10*lift)
 quilt=bed.crop((549,419,765,512)).resize((280,78),Image.Resampling.LANCZOS)
 clip=Image.new('L',quilt.size);d=ImageDraw.Draw(clip)
 d.polygon([(0,12),(17,3),(58,0),(123,10),(195,9),(274,16),(277,64),(175,70),(103,75),(46,76),(11,57)],fill=255)
 quilt.putalpha(clip.filter(ImageFilter.GaussianBlur(2)));im.alpha_composite(quilt,(fx,fy))
 picked=e(t,11.42,12.17);phone_held=t>=11.42""")
s=s.replace("(11.4,224,422),(12.02,240,369),(16.5,240,369),(18.0,248,430)","(10.55,218,427),(11.32,204,469),(11.46,204,469),(12.13,229,380),(12.56,248,349),(13.32,236,362),(13.95,253,350),(14.54,244,352),(15.62,244,352),(16.12,207,378),(17.51,239,414),(18.35,239,407),(18.95,265,431)")
s=s.replace("(15.2,362,411)","(11.38,333,429),(12.53,362,411),(13.1,338,333),(13.36,318,337),(13.78,362,411),(15.2,362,411)").replace("lt,-70*reach,'open'","lt,-70*reach+60*picked,'grip' if t>=11.28 else 'open'")
s=s.replace("ph=phone_art(False,round(lp(-75,-8,picked)),.16,True);stamp(im,ph,(c[0]-1,c[1]-13));im.alpha_composite(arm)","table_phone(im,False,picked,c);im.alpha_composite(arm)")
s=s.replace("elif t<11.5:box=(30,156,620,487.9)","elif t<12.3:box=(22,182,622,519.5)").replace("elif t<14.6:box=(85,175,535,428.1)","elif t<14.6:box=(64,171,562,451.125)")
s=s.replace("else:box=(80,122,690,465.1)","else:box=(39,151,635,486.25)")
s=s.replace("return crop(im,box),{'shot':'bedroom'","return crop(im,box),{'shot':'bedroom','pickup':picked")
s=s.replace("if reach>.9:im.alpha_composite(arm)","if reach>.9 or 12.65<t<13.75:im.alpha_composite(arm)")
# Preserve a single world space through chair, meal, bag and hat.
s=s.replace('CAP_ON=t>=84.0','CAP_ON=t>=83.42')
section(' elif 81.3<=t<83.7:', ' elif 83.7<=t<84.3:', ' # Remain beside the chair until the cut to the hall.')
s=s.replace("seated=.135*e(t,39.6,40.2)*(1-e(t,81.0,81.5))","seated=.135*e(t,39.62,40.22)*(1-e(t,81.96,82.44))")
section(' if 60.9<t<62.58:aa=',' # Place mother',""" # Tableware is within reach of the actual seated shoulder.
 if walkinfo:
  ph=walkinfo['arm_phase'];aa=(ax+ah*.15,ag-ah*.32+ah*.05*ph);ap=(ax-ah*.15,ag-ah*.34-ah*.05*ph)
 def window(a,b,c,d):return e(t,a,b)*(1-e(t,c,d))
 agp={};ak={};sw={};rh=None
 if 60.5<=t<66.1:
  rest=(439,568)
  rh=hold(t,[(60.5,*rest),(61,484,528),(61.55,400,492),(61.97,399,492),(62.35,458,517),(62.72,482,509),(63.49,403,494),(64.7,403,494),(65.25,482,509),(65.53,458,523),(66.1,*rest)])
  agp['right']=rh;ak['right']='grip';sw['right']=130*max(bite_u,tea_u)
 offer=e(t,75.65,77.38)
 bp=(sx-67-23*talk_s,sg-113-47*talk_s)
 if 58.8<t<60.7:bp=hold(t,[(58.8,820,530),(59.25,818,487),(60.24,755,513),(60.7,820,530)])
 if 75.35<t<78.45:bp=hold(t,[(75.35,820,530),(75.76,811,478),(76.32,792,493),(77.35,752,513),(78.45,827,541)])
 handover=window(78.32,78.99,79.33,79.75)
 if 78.32<=t<80.77:
  agp['right']=hold(t,[(78.32,440,566),(78.95,493,513),(79.21,493,513),(79.82,390,510),(80.42,446,547),(80.77,430,566)])
  ak['right']='grip';sw['right']=90*window(79.1,79.7,79.93,80.4)
 if t<39.8:
  agp['right']=pair((ax-76,ag-107),(305,567),e(t,39.22,39.78));ak['right']='grip'
 if 79.34<=t<83.7:
  agp['left']=hold(t,[(79.34,322,565),(79.84,390,510),(80.42,311,565),(81.05,303,579),(81.66,310,514),(82.01,277,501),(82.29,290,526),(82.63,269,441),(82.82,282,434),(83.32,300,550),(83.51,305,567),(83.69,293,537)])
  ak['left']='grip';sw['left']=150*window(82.28,82.61,82.83,83.3)
 if t>=83.7:
  agp['left']=(ax-ah*.209,ag-ah*.303);ak['left']='grip'
 bow=window(82.5,83.16,83.28,83.67)
 if 80.17<t<83.48:ae='tracking' if t<82.97 else 'wince'
 if t>=83.7 and sp!='amin':ae='tracking'
 if t>=84.0:se='tracking' if t<87.5 else 'happy'
 if t>=83.7:aa=(ax+55,ag-110-34*window(84.32,84.91,86.35,87))
""")
s=s.replace("gaze=(-.78,.2 if offer else -.05)","gaze=((.78 if t<83.7 else -.85),.18 if 75<t<80 else -.05)")
s=s.replace("gaze=(.65,.22 if tea_u else -.06),head=5*tea_u-4*talk_a,lean=walkinfo['lean'] if walkinfo else 4*talk_a-3*tea_u,shift=walkinfo['shift'] if walkinfo else .012*talk_a","gaze=((-1 if t>=83.7 or 79.7<t<83.4 else .65),.65 if tea_u or 78.65<t<82.33 else -.88 if 82.4<t<83.35 else -.06),head=5*tea_u-4*talk_a-10*bow,lean=walkinfo['lean'] if walkinfo else 4*talk_a-3*tea_u+9*handover-4*bow,shift=walkinfo['shift'] if walkinfo else .012*talk_a+.024*handover")
section("hands={'right':aa,'left':ap},kinds=", " # Table artwork","""hands={'right':aa,'left':ap},grips=agp,kinds=ak,wrist=sw,feet=af,elbows={'right':(.75,.7),'left':(-.8,.6)}),t<39.8)""")
section(" if t>=59.8:", " if t<39.5:box=",Path('table.py').read_text())
s=s.replace("else:box=(550,155,1280,565.625)","else:box=(484,205,1280,652.75)")
s=s.replace("elif t<83.7:box=(100,235,900,685);shot='checks bag'","elif t<83.7:box=(78,182,844,612.875);shot='chair, cap and departure'")
