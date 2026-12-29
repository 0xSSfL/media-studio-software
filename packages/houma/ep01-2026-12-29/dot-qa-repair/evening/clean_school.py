from PIL import Image
import numpy as np
from scipy.ndimage import convolve
im=np.array(Image.open('SCHOOL-CLEAN.png').convert('RGB').resize((1280,720),Image.Resampling.LANCZOS)).astype(float)
# two tiny baked realistic extras removed by bounded harmonic fill; preserve arch and wall geometry.
mask=np.zeros(im.shape[:2],bool);mask[353:391,134:163]=True
# local harmonic inpaint with the existing painted color boundary
roi=im[350:394,131:166].copy(); m=mask[350:394,131:166]
roi[m]=np.mean(roi[~m],axis=0)
kernel=np.array([[0,1,0],[1,0,1],[0,1,0]],float)/4
for _ in range(500):
 for c in range(3):
  z=convolve(roi[:,:,c],kernel,mode='nearest');roi[:,:,c][m]=z[m]
im[350:394,131:166]=roi
Image.fromarray(im.clip(0,255).astype('uint8')).save('SCHOOL-CARTOON-CLEAN.png')
