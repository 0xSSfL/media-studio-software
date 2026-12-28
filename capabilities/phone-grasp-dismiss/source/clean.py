"""Isolated CPU Open Image Denoise 2.5.1; original render preserved. LDR sRGB, no model external upload."""
import argparse,sys,subprocess,tempfile,time
from pathlib import Path
from PIL import Image
import numpy as np
P=Path(__file__).resolve().parent.parent/'houma-realism-morning-scene';BIN=P/'oidn/oidn-2.5.1.x86_64.linux/bin/oidnDenoise'
import os
BIN=Path(os.getenv("OIDN_BIN",str(BIN))).resolve()
def denoise(src,dst,threads=3):
 im=np.asarray(Image.open(src).convert('RGB'),dtype=np.float32)/255
 h,w,_=im.shape
 with tempfile.TemporaryDirectory(dir='.') as td:
  a,b=Path(td)/'in.pfm',Path(td)/'out.pfm'
  with a.open('wb') as f:f.write(f'PF\n{w} {h}\n-1.0\n'.encode());f.write(im[::-1].astype('<f4').tobytes())
  r=subprocess.run([str(BIN),'-d','cpu','--ldr',str(a),'--srgb','-q','high','--threads',str(threads),'-o',str(b)],capture_output=True,text=True,check=True)
  with b.open('rb') as f:
   assert f.readline().strip()==b'PF';ww,hh=map(int,f.readline().split());scale=float(f.readline());assert ww==w and hh==h and scale<0
   arr=np.frombuffer(f.read(),dtype='<f4').reshape(h,w,3)[::-1]
  Image.fromarray(np.uint8(np.rint(np.clip(arr,0,1)*255))).save(dst)
  print(r.stdout.strip(),flush=True)
if __name__=='__main__':denoise(Path(sys.argv[1]),Path(sys.argv[2]))
