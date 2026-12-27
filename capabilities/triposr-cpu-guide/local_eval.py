"""Offline CPU-only TripoSR evaluation; no image upload or model downloads."""
import argparse, hashlib, json, os, resource, sys, time
from pathlib import Path
from PIL import Image
import numpy as np
import torch
from skimage.measure import marching_cubes
from omegaconf import OmegaConf
import trimesh

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'src'))
# The local source is patched only to avoid optional background-removal import
# and use a downloaded, pinned config instead of runtime HF requests.
from tsr.system import TSR
from tsr.models.isosurface import MarchingCubeHelper
from tsr.utils import resize_foreground

def mc_cpu(self, level):
    density=(-level.detach().cpu().numpy()).reshape(self.resolution,self.resolution,self.resolution)
    v,f,_,_=marching_cubes(density,level=0.0,gradient_direction="descent",allow_degenerate=False)
    return torch.from_numpy(v.copy()).to(level.device)/(self.resolution-1),torch.from_numpy(f.astype(np.int64).copy()).to(level.device)
MarchingCubeHelper.forward=mc_cpu
def step(s):
    print(f"{s}: {time.monotonic()-t0:.1f}s peak_rss_kib={resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}",flush=True)

def prep(source):
    rgba=Image.open(source).convert("RGBA")
    if rgba.getchannel("A").getextrema()[0]<255:
        rgba=resize_foreground(rgba,0.85)
        base=Image.new("RGBA",rgba.size,(128,128,128,255))
        base.alpha_composite(rgba)
        return base.convert("RGB")
    return rgba.convert("RGB")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("input");p.add_argument("output");p.add_argument("--resolution",type=int,default=96);a=p.parse_args()
    t0=time.monotonic();torch.set_num_threads(6);torch.set_num_interop_threads(1)
    out=Path(a.output);out.mkdir(parents=True,exist_ok=True)
    # Test asymmetric axis ordering and bounds without any learned model.
    h=MarchingCubeHelper(21);grid=h.grid_vertices
    level=(((grid-torch.tensor([.25,.5,.7]))**2).sum(-1)-.15**2)
    v,f=h(level);assert torch.max(torch.abs(v.mean(0)-torch.tensor([.25,.5,.7]))) < .03
    step("CPU marching cubes axis check passed")
    cfg=OmegaConf.load(ROOT/'model/config.yaml');OmegaConf.resolve(cfg)
    model=TSR(cfg)
    step("model initialized")
    ckpt=torch.load(ROOT/'model/model.ckpt',map_location="cpu",weights_only=True,mmap=True)
    model.load_state_dict(ckpt,strict=True,assign=True);del ckpt
    model.eval();model.renderer.set_chunk_size(4096)
    step("official checkpoint loaded with weights_only=True")
    im=prep(a.input);im.save(out/'input.png')
    with torch.inference_mode():
        codes=model([im],device="cpu");step("image inference")
        m=model.extract_mesh(codes,True,resolution=a.resolution)[0]
    step("mesh extraction")
    m.remove_unreferenced_vertices();m.fix_normals()
    assert len(m.vertices)>100 and len(m.faces)>100 and np.isfinite(m.vertices).all()
    m.export(out/'mesh.glb');m.export(out/'mesh.ply')
    report={"vertices":len(m.vertices),"faces":len(m.faces),"bounds":m.bounds.tolist(),"watertight":bool(m.is_watertight),"components":len(m.split(only_watertight=False)),"resolution":a.resolution,"runtime_s":time.monotonic()-t0,"peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,"input_sha256":hashlib.sha256(Path(a.input).read_bytes()).hexdigest(),"glb_sha256":hashlib.sha256((out/'mesh.glb').read_bytes()).hexdigest(),"device":"cpu"}
    (out/'receipt.json').write_text(json.dumps(report,indent=2));print(json.dumps(report),flush=True)
