# Imported 2026-12-25 from Free Delivery canonical snapshot (619-entry final-source.zip,
# sha256 459beed5...), path/config adaptations only; see docs/FREE-DELIVERY-INTEGRATION.md.
"""Render the packed stair geometry, then apply Phase 2 pigment finish.
cd Houma && python source/p3_stair_render.py stair_H stair_mid_H landing_H
CPU only; passing --samples and --threads controls cost. JPEG is the production plate, raw.png retained separately.
"""
import subprocess, sys, pathlib, argparse, os
import sys as _s;_s.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
import config as _config
P=pathlib.Path(__file__).resolve().parent;A=_config.art_dir();R=A/'raw';R.mkdir(exist_ok=True)
p=argparse.ArgumentParser();p.add_argument('cameras',nargs='+');p.add_argument('--threads',type=int,default=3);p.add_argument('--samples',type=int,default=10);p.add_argument('--pct',type=int,default=100);q=p.parse_args()
for n in q.cameras:
 assert n in ('stair_H','stair_mid_H','landing_H','landing_21_H','stair_V','stair_lower_V','stair_upper_V','stair_mid_V','landing_V')
 w,h=(1920,1080) if n.endswith('_H') else (1080,1920)
 raw=R/('p3_'+n+'.png');dst=A/('p3_'+n+'.jpg');ex=f"import bpy;s=bpy.context.scene;s.render.threads_mode='FIXED';s.render.threads={q.threads};s.camera=bpy.data.objects[{n!r}];s.render.resolution_x={w};s.render.resolution_y={h};s.render.resolution_percentage={q.pct};s.cycles.samples={q.samples};s.cycles.use_denoising=False;s.render.filepath={str(raw)!r};bpy.ops.render.render(write_still=True)"
 with (R/('p3_'+n+'.log')).open('w') as f:subprocess.run([_config.blender_bin(),'-b',str(A/'p3_stair_world.blend'),'-t',str(q.threads),'--python-exit-code','3','--python-expr',ex],stdout=f,stderr=subprocess.STDOUT,check=True)
 subprocess.run([sys.executable,str(P/'exterior_finish.py'),str(raw),str(dst),'--scene','terrace'],check=True)
 print(str(dst),flush=True)
