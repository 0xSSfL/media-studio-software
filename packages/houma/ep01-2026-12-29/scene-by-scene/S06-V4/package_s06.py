from pathlib import Path
import zipfile,hashlib
files=[Path(x) for x in ('README.md','render_hd.py','assemble_verify.py','package_s06.py','replay_samples.py','contact_plan.py','V4-CONTACT-EVENTS.json','V4-ACTUAL-CONTACT-VERIFICATION.json','REPLAY-EXPECTED.json','REPLAY-RECEIPT.json','S06-V4-MANIFEST.json','carry.png','physical-table-mask.png','workshop-chair.png','bike-steel.png','plate-bike-removed.png','S05-LAST.png','output/S05-dry.wav','output/S05-timeline.json','output/S06-dry.wav','output/S06-timeline.json','baseline/Houma-S06-End-of-Work-V3-Picture.mp4','baseline/V3-CONTACT-EVENTS.json')]
files+=list(Path('art').glob('*.png'))
for p in Path('source').rglob('*'):
 if p.is_file() and '__pycache__' not in str(p):files.append(p)
files+=list(Path('.').glob('ACTUAL-S06-V4-*.jpg'));files+=list(Path('output-render').glob('hd-*.json'));files+=[Path('V4-PREFLIGHT.jpg')]
deps=[f'{hashlib.sha256(p.read_bytes()).hexdigest()}  {p}' for p in files];Path('asset-dependencies.sha256').write_text('\n'.join(deps)+'\n');files.append(Path('asset-dependencies.sha256'))
name=Path('Houma-S06-End-of-Work-V4-Editable.zip')
with zipfile.ZipFile(name,'w',zipfile.ZIP_DEFLATED,compresslevel=4) as z:
 for p in sorted(set(files)):z.write(p,p)
with zipfile.ZipFile(name) as z:assert z.testzip() is None;print('entries',len(z.namelist()))
print('sha256',hashlib.sha256(name.read_bytes()).hexdigest(),'bytes',name.stat().st_size)
