"""Editable local repaint of transit upholstery and lower wall band.
No new background generation; preserve original perspective, rails and lighting."""
from PIL import Image,ImageDraw,ImageFilter
import numpy as np
from scipy.ndimage import gaussian_filter
def repaint(im):
 im=im.convert('RGBA'); a=np.array(im).astype(float)
 rgb=a[:,:,:3]; lum=.299*rgb[:,:,0]+.587*rgb[:,:,1]+.114*rgb[:,:,2]
 smooth=gaussian_filter(lum,9); finer=gaussian_filter(lum,2.2)
 yy,xx=np.indices(lum.shape)
 def mask(polys):
  m=Image.new('L',im.size);d=ImageDraw.Draw(m)
  for poly in polys:d.polygon(poly,fill=255)
  return np.asarray(m.filter(ImageFilter.GaussianBlur(1.35))).astype(float)/255
 # Exact visible cloth surfaces, excluding frame rails and armrest metal.
 seat=mask([
 [(0,537),(50,532),(140,536),(217,542),(296,558),(348,580),(376,626),(392,720),(0,720)],
 [(778,468),(779,371),(781,344),(786,328),(793,315),(804,307),(822,303),(1014,303),(1026,311),(1034,324),(1036,344),(1035,428),(1026,439),(1001,470)],
 [(707,488),(726,477),(769,473),(801,473),(991,474),(1000,484),(997,511),(991,532),(979,545),(727,540),(711,531),(702,510)],
 [(715,446),(731,435),(769,428),(767,468),(744,476),(718,484)],
 [(1017,454),(1032,450),(1034,492),(1016,501)],
 [(1043,294),(1090,294),(1101,305),(1105,324),(1106,400),(1103,427),(1086,438),(1051,438),(1046,408)],
 [(1117,287),(1126,286),(1127,349),(1119,349)],[(1139,285),(1155,284),(1168,289),(1173,300),(1175,326),(1171,349),(1139,349)],[(1117,360),(1127,358),(1127,379),(1117,380)],[(1139,359),(1165,359),(1171,369),(1168,379),(1139,380)],
 [(1182,289),(1190,293),(1196,312),(1197,335),(1186,340)],[(1108,386),(1117,387),(1121,394),(1120,407),(1116,417),(1108,414)],[(1175,338),(1183,338),(1188,345),(1187,356),(1180,360),(1175,356)],
 [(1279,481),(1270,498),(1263,528),(1256,571),(1246,638),(1279,655)]
 ])
 # A subtle textile/visually quiet brushed fabric, no geometric motifs.
 # Low-frequency luminance preserves painted dappled light; deterministic fine
 # noise is a texture, not a pattern, and remains fixed in coach space.
 rng=np.random.default_rng(23);noise=rng.normal(0,1.8,lum.shape)
 pre=np.clip((smooth-78)*.53,-28,38)+noise
 base=np.stack([52+pre,104+pre,111+pre],axis=-1)
 rgb[:]=rgb*(1-seat[:,:,None])+base*seat[:,:,None]
 # Fixed brass uprights and their highlight/ink remain original, not painted cloth.
 rail=mask([[(1080,170),(1090,170),(1090,272),(1080,272)],[(1128,169),(1138,169),(1138,485),(1128,485)]])
 rgb[:]=rgb*(1-rail[:,:,None])+np.asarray(im)[:,:,:3]*rail[:,:,None]
 # Wall band is a plain molded/painted grey-beige trim strip. Retain its
 # slanted top/bottom seam and broad daylight highlights, not the zellige.
 wall=mask([
 [(385,497),(695,436),(695,499),(414,563),(408,544),(405,524),(396,510)],
 [(214,525),(285,508),(307,520),(325,539),(240,541)],[(312,519),(325,522),(328,535),(326,539),(314,539)],
 ])
 sl=np.clip((gaussian_filter(lum,23)-105)*.56,-25,37)+noise*.28
 panel=np.stack([139+sl,135+sl,124+sl],axis=-1)
 rgb[:]=rgb*(1-wall[:,:,None])+panel*wall[:,:,None]
 # The original painted coats extended around the replacement cartoon
 # passengers and remained beige blurred bulges. Remove only those narrow
 # rear gap shapes (respect front metal seat frames and poles).
 gap=mask([[(1096,256),(1107,266),(1116,280),(1123,307),(1122,355),(1118,381),(1108,377),(1108,321),(1105,302),(1097,289)],
 [(1195,266),(1204,271),(1212,289),(1214,313),(1212,335),(1205,341),(1200,332),(1199,307),(1195,288)]])
 gs=np.clip((gaussian_filter(lum,13)-100)*.27,-17,25)
 neutral=np.stack([55+gs,69+gs,65+gs],axis=-1)
 rgb[:]=rgb*(1-gap[:,:,None])+neutral*gap[:,:,None]
 # Restore exact originally painted upright sections again in front.
 rgb[:]=rgb*(1-rail[:,:,None])+np.asarray(im)[:,:,:3]*rail[:,:,None]
 return Image.fromarray(np.uint8(np.clip(a,0,255)))
