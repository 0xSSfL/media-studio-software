"""Local isolated OIDN LDR RGB adapter. No network, input untouched, output atomic."""
from pathlib import Path
import argparse,tempfile,subprocess,os
import numpy as np
from PIL import Image

def write_pfm(path, rgb):
    arr=np.asarray(rgb,dtype=np.float32)
    assert arr.ndim==3 and arr.shape[2]==3 and np.isfinite(arr).all()
    h,w,_=arr.shape
    with open(path,'wb') as f:
        f.write(f'PF\n{w} {h}\n-1.0\n'.encode())
        f.write(arr[::-1].astype('<f4').tobytes())

def read_pfm(path):
    with open(path,'rb') as f:
        if f.readline().strip()!=b'PF':raise ValueError('Expected RGB PFM')
        w,h=map(int,f.readline().split())
        scale=float(f.readline())
        if scale==0:raise ValueError('Invalid PFM scale')
        dt='<f4' if scale<0 else '>f4'
        a=np.frombuffer(f.read(),dtype=dt)
        if a.size!=w*h*3:raise ValueError('Corrupt PFM length')
        a=a.reshape(h,w,3)[::-1]*abs(scale)
        if not np.isfinite(a).all():raise ValueError('Nonfinite output pixels')
        return a

def denoise(source,output,binary,threads=2,quality='high'):
    source,output,binary=map(Path,(source,output,binary))
    if source.resolve()==output.resolve():raise ValueError('Input and output must differ')
    rgb=np.asarray(Image.open(source).convert('RGB'),dtype=np.float32)/255.0
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as td:
        a,b,c=[Path(td)/x for x in ('input.pfm','output.pfm','output.png')]
        write_pfm(a,rgb)
        cmd=[str(binary.resolve()),'-d','cpu','--ldr',str(a),'--srgb','-q',quality,'--threads',str(threads),'-o',str(b)]
        subprocess.run(cmd,check=True,timeout=120,stdout=subprocess.DEVNULL)
        d=read_pfm(b)
        if d.shape!=rgb.shape:raise ValueError('Denoiser changed image dimensions')
        Image.fromarray(np.uint8(np.rint(np.clip(d,0,1)*255))).save(c)
        os.replace(c,output)

if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('source');a.add_argument('output');a.add_argument('--binary',required=True)
    a.add_argument('--threads',type=int,default=2);a.add_argument('--quality',choices=['high','balanced','fast'],default='high')
    args=a.parse_args();denoise(args.source,args.output,args.binary,args.threads,args.quality)
