"""Physical camera utilities for the café plates. Distances metres; normalized UV (0,0) top left.
Requires only NumPy in the episode rendering computer, not Blender."""
import json, os, sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
import config as _config
def _data(name):
    stage=Path(os.environ['HOUMA_STAGE_JSON']) if os.environ.get('HOUMA_STAGE_JSON') else _config.art_dir()/'cafe_stage.json'
    if not stage.is_file(): raise FileNotFoundError(f'cafe stage metadata missing: {stage} (restore assets or rebuild plates; see cli.py plates)')
    return json.loads(stage.read_text())[name]
def project(name,xyz):
    """Project a world coordinate to native normalized screen coordinates."""
    P=np.asarray(_data(name)['P']);a=P@np.r_[np.asarray(xyz,float),1];return tuple(a[:2]/a[2])
def ground(name,uv):
    """Back-project a shoe contact UV to the café floor in actual set coordinates."""
    p=np.asarray(_data(name)['P']);h=p[:,[0,1,3]];a=np.linalg.solve(h,np.r_[np.asarray(uv,float),1]);return (a[0]/a[2],a[1]/a[2],0.)
def head_height(name,foot_uv,head_uv):
    """Recover approximate vertical object height from screen extent (with fixed X/Y)."""
    p=np.asarray(_data(name)['P']);X,Y,_=ground(name,foot_uv);u,v=head_uv
    a=p[1]@np.array([X,Y,0,1]);b=p[2]@np.array([X,Y,0,1])
    return float((a-v*b)/(v*p[2,2]-p[1,2]))
def cast_target(name,foot_uv,height_m,light='amber'):
    """Screen UV of top-of-object shadow on floor under named actual source;
    used to orient actor/contact or prop shadows. Not a full silhouette."""
    l=np.asarray(_data(name)['lights'][light],float);f=np.asarray(ground(name,foot_uv));h=f+np.array([0,0,height_m]);d=h-l
    if d[2]>=-.001:return foot_uv
    d=l+d*(-l[2]/d[2]);return project(name,d)
