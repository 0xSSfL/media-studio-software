"""Local edits to remove only painted humans from original location plates.
All foreground props, architecture, original actor artwork and depth are retained."""
from day_common import *
from scipy import ndimage as nd
def clean_plate(name, polys):
    base=photo(ART/name).resize((W,H),Image.Resampling.LANCZOS)
    mask=Image.new('L',base.size);d=ImageDraw.Draw(mask)
    for poly in polys:d.polygon(poly,fill=255)
    a=np.array(base.convert('RGB'));m=np.array(mask)
    sel=m>0
    iy,ix=np.where(sel); y0,y1=max(0,iy.min()-6),min(H,iy.max()+7); x0,x1=max(0,ix.min()-6),min(W,ix.max()+7)
    crop=a[y0:y1,x0:x1].astype(float); mm=sel[y0:y1,x0:x1]
    inds=nd.distance_transform_edt(mm,return_distances=False,return_indices=True)
    work=crop[inds[0],inds[1]].copy()
    for _ in range(60):
      sm=nd.gaussian_filter(work,(1.2,1.2,0));work[mm]=sm[mm]
    a[y0:y1,x0:x1]=np.uint8(work)
    rep=Image.fromarray(a).convert('RGBA')
    return Image.composite(rep,base,mask.filter(ImageFilter.GaussianBlur(.55)))

def street_cinema():
    clean=clean_plate(ROOT/'plate-bike-removed.png',[
      [(462,228),(473,228),(478,233),(477,241),(480,247),(480,253),(453,258),(456,248),(462,241)],
    ])
    return CinemaFrame(clean.convert('RGB'),preset='street',light=(-.7,-1),grain=.2)

def street_vendor(frame,cin):
    layer=Image.new('RGBA',frame.size)
    scale=factor(frame);P.draw_actor(layer,'hamza',468*scale,279*scale,48*scale,scaled_pose(Pose(expr='side',head=2,gaze=(-.7,.2),hands={'right':(456,254)}),scale),True)
    layer.paste((0,0,0,0),rect((0,257,W,H),scale))
    frame.alpha_composite(layer)

def bus_cinema():
    clean=clean_plate('bus-clean.png',[
      [(1026,182),(1056,181),(1084,191),(1083,223),(1075,235),(1086,246),(1093,270),(1083,277),(989,267),(993,246),(1023,234),(1017,219),(1022,203)],
      [(1089,260),(1107,274),(1116,307),(1119,350),(1113,366),(1100,350),(1095,304)],
      [(1150,221),(1166,219),(1184,225),(1193,241),(1190,254),(1200,266),(1211,293),(1211,324),(1205,341),(1194,339),(1188,282),(1143,269),(1148,254),(1145,240)]
    ])
    # Existing thin rail across the rear passenger is restored in front.
    orig=photo(ART/'bus-clean.png'); mask=Image.new('L',(W,H)); d=ImageDraw.Draw(mask)
    d.polygon([(1080,171),(1090,171),(1090,345),(1081,345)],fill=255)
    d.polygon([(1128,169),(1138,169),(1138,367),(1127,367)],fill=255)
    clean=Image.composite(orig,clean,mask)
    from bus_trim import repaint
    clean=repaint(clean)
    return CinemaFrame(clean.convert('RGB'),preset='neutral',light=(-.7,-1),grain=.2)

def rear_passengers(frame,cin,t):
    scale=factor(frame); layer=Image.new('RGBA',frame.size)
    # One dark-cap back view, one muted blue scarf. Both are behind seat backs.
    for n,x,g,h,flip,dy in [('hassan',1048,322,162,True,264),('souad',1177,325,117,True,271)]:
      p=Pose(expr='side',gaze=(-.8,.03),head=.8*math.sin(t*.8+x),lean=.5*math.sin(t*1.6),hands={})
      l=Image.new('RGBA',frame.size);P.draw_actor(l,n,x*scale,g*scale,h*scale,scaled_pose(p,scale),flip)
      l.paste((0,0,0,0),rect((0,dy,W,H),scale))
      # Distinguish the background costumes from foreground parcel passenger
      # and Mother's recognizable pink/purple scarf; no cloned lead actor.
      bb=l.getbbox()
      if bb:
        a=np.array(l.crop(bb));r,g,b=[a[:,:,j].astype(float) for j in range(3)]
        if n=='hassan':m=((b>r*1.13)&(b>g*1.02)|((r>g*1.25)&(g>b*1.35)&(r>120)&((np.arange(a.shape[0])[:,None]+bb[1])>252*scale)))&(a[:,:,3]>20); tint=(89,101,81)
        else:m=(r>b*.8)&(b>g*1.13)&(r>g*1.17)&(a[:,:,3]>20); tint=(50,106,123)
        lum=.27*r+.58*g+.15*b
        for j,col in enumerate(tint):a[:,:,j]=np.where(m,np.clip(lum/103*col,0,255),a[:,:,j]).astype('uint8')
        l.paste(Image.fromarray(a),(bb[0],bb[1]))
      layer.alpha_composite(l)
    m=Image.new('L',(W,H));d=ImageDraw.Draw(m)
    d.polygon([(1080,170),(1090,170),(1090,350),(1080,350)],fill=255)
    d.polygon([(1128,169),(1138,169),(1138,368),(1127,368)],fill=255)
    layer.paste((0,0,0,0),(0,0,*frame.size),m.resize(frame.size,Image.Resampling.LANCZOS))
    frame.alpha_composite(layer)
