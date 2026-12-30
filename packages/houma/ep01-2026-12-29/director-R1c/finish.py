from PIL import Image,ImageDraw,ImageFilter
import numpy as np,subprocess as sp,sys,os
from direction import *
from pathlib import Path
from functools import lru_cache
from scipy.io import wavfile
import json
LEN=[0,2280,2098,728,2005,1237,1410]
PATCH={1:[],2:[(1010,1131),(1182,1292),(1379,1541),(1587,1691)],3:[(49,572)],4:[(870,1424),(1734,1802)],5:[(356,459),(577,1237)],6:[(0,24),(827,862),(928,957)]}
ff=['ffmpeg','-loglevel','error','-nostdin','-threads','2']
@lru_cache(4)
def read(n,f):
 return Image.frombytes('RGB',(1280,720),sp.check_output(ff+['-ss',str(f/24),'-i',f'in/{n}.mp4','-frames:v','1','-pix_fmt','rgb24','-f','rawvideo','-']))
def tea(f):
 # Use the approved wince earlier. Draw a pursed mouth on twos over the actual tea pose.
 im=read(1,1600+(f//2%3)*2).copy()
 b=f//2*2-1568
 strength=np.interp(b,[0,2,6,9,14,15,17,21,23,26,30],[0,.25,.8,.24,.07,.84,1,.75,.55,.13,0])
 if strength>.01:
  d=ImageDraw.Draw(im);x=561;y=459
  d.ellipse((x-19,y-6,x+19,y+7+16*strength),fill='#4a211c',outline='#371813',width=3)
  d.ellipse((x-10,y+3+6*strength,x+12,y+6+14*strength),fill='#a03c31')
 # Snap into the recoil, recover with a tiny overshoot.
 sc=1+.062*hold(b,-2,5,11,31)
 w=round(640/sc);h=round(360/sc);x=round(640-(640-w)*.53)
 return im.crop((x-w,360-h,x+w,360+h)).resize((1280,720),Image.Resampling.LANCZOS)
@lru_cache(30)
def light(phase):
 y,x=np.mgrid[0:720:2,0:1280:2]
 k=phase/14
 if k==0:return None
 lit=(np.exp(-((y-.24*x-146-172*k)/165)**2)*.61+.44*np.exp(-((x-75)/392)**2))
 lit=np.minimum(1,lit)
 mask=Image.fromarray((lit*255).astype('uint8')).resize((1280,720))
 def lut(slopes,bias):
  return [round(max(0,min(255,i+(s*i+b-i)*k))) for s,b in zip(slopes,bias) for i in range(256)]
 return mask,lut([1.13,1.03,.89],[6,1,-1]),lut([.82,.76,.87],[4,3,14])
def grade(im,n,f):
 if n==5 or n==6 and f<24:return im.point([min(255,round(v*s+b)) for s,b in [(1.015,1),(1.055,1),(1.115,1)] for v in range(256)])
 if n==6:
  phase=min(14,max(1,f-23))
  if f>=1116 or 469<=f<559:phase=10
  mask,sun,cool=light(phase)
  return Image.composite(im.point(sun),im.point(cool),mask)
 return im
def video(n):
 num=LEN[n];count=0
 p=sp.Popen(ff+['-i',f'in/{n}.mp4','-an','-pix_fmt','rgb24','-f','rawvideo','-'],stdout=sp.PIPE)
 bp=sp.Popen(ff+['-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-framerate','24','-i','-','-an','-c:v','libx264','-preset','veryfast','-threads','3','-crf','15','-pix_fmt','yuv420p','-g','48','-bf','0','-video_track_timescale','12288',f'out/{n}-picture.mp4'],stdin=sp.PIPE)
 rise={}
 for f in range(num):
  raw=p.stdout.read(1280*720*3);assert len(raw)==1280*720*3
  if n==5 and 459<=f<577:continue
  if n==1 and 134<=f<212:
   # Compress then push off through existing authored drawings. Regain original time before line.
   rise[f]=raw
   src=round(np.interp(f,[134,145,154,169,185,196,211],[134,145,149,162,183,193,211])/2)*2
   raw=rise[min(f,src)]
  if n==1 and 1568<=f<1600:raw=tea(f).tobytes()
  if any(a<=f<b for a,b in PATCH[n]):
   im=Image.open('qa/%d/%04d.png'%(n,f)).convert('RGB')
   raw=grade(im,n,f).tobytes()
  elif n>=5:raw=grade(Image.frombytes('RGB',(1280,720),raw),n,f).tobytes()
  bp.stdin.write(raw);count+=1
 assert p.wait()==0;bp.stdin.close();assert bp.wait()==0
 assert len(wavfile.read('out/%d.wav'%n,mmap=True)[1])==count*2000
 mux(f'out/{n}-picture.mp4',f'out/{n}.wav',f'out/S0{n}-R1.mp4')
 print(n,count,flush=True)
def mux(src,wav,dst):
 sp.run(ff+['-y','-i',src,'-i',wav,'-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','224k','-movflags','+faststart','-movie_timescale','48000',dst],check=True)
def master():
 Path('out/pictures.txt').write_text(''.join("file '%s-picture.mp4'\n"%i for i in range(1,7)))
 sp.run(ff+['-y','-f','concat','-safe','0','-i','out/pictures.txt','-c:v','copy','out/reel.mp4'],check=True)
 wavfile.write('out/reel.wav',48000,np.vstack([wavfile.read('out/%d.wav'%n)[1] for n in range(1,7)]))
 mux('out/reel.mp4','out/reel.wav','out/Houma-EP01-S01-S06-R1.mp4')
if __name__=='__main__':
 for action in sys.argv[1:]:
  if action=='master':master()
  else:video(int(action))
