"""Offline native still finishing: structure-preserving denoise, localized tone separation and subtle printed grain. No downloaded models."""
from pathlib import Path
import numpy as np
from PIL import Image,ImageFilter
from scipy.ndimage import gaussian_filter, median_filter
def grade(path):
    im=Image.open(path).convert('RGB'); w,h=im.size;im=im.filter(ImageFilter.MedianFilter(3))
    a=np.asarray(im,dtype=np.float32)/255; luma=a @ np.array([.26,.62,.12],dtype='f')
    # Guided decomposition: noise reduces in flat planes, plate edges remain coherent.
    mean=gaussian_filter(luma,1.45); vv=np.maximum(0,gaussian_filter(luma*luma,1.45)-mean*mean);blend= vv/(vv+.0041)
    for c in range(3):
      mu=gaussian_filter(a[:,:,c],1.47);a[:,:,c]=mu+(a[:,:,c]-mu)*blend
    luma=a @ np.array([.26,.62,.12],dtype='f')
    # painter's cool bounce in crevices, copper in highlights; midpoint density and tiny ink emphasis.
    sh=np.maximum(0,1-luma/.67);hi=np.maximum(0,(luma-.34)/.66)
    a[:,:,0]=a[:,:,0]*(1-.25*sh)+hi*.018
    a[:,:,1]=a[:,:,1]*(1-.055*sh)+sh*.018
    a[:,:,2]=a[:,:,2]*(1+.075*sh)+sh*.029-hi*.024
    soft=gaussian_filter(luma,1.65); edge=np.clip((soft-luma-.015)*1.35,0,.10); a-=edge[:,:,None]*.71
    yy,xx=np.mgrid[:h,:w]; vig=.99-.175*np.clip((2*xx/w-1)**2*.62+(2*yy/h-1)**2*.57,0,1.30)
    a*=vig[:,:,None]; g=np.random.default_rng(765).normal(0,.0024,(h,w)).astype('f')
    a=np.clip(a+g[:,:,None],0,1);Image.fromarray(np.uint8(a*255+.5)).save(path,compress_level=3)
