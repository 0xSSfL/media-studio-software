from pathlib import Path
import zipfile,hashlib
files=[Path(x) for x in ('README.md','render_hd.py','assemble_verify.py','package_s07.py','replay_samples.py','REPLAY-EXPECTED.json','REPLAY-RECEIPT.json','S07-V1-MANIFEST.json','ACTUAL-MOVEMENT-LEDGER.json','carry.png','plate-bike-removed.png','bike-steel.png','output/S07-dry.wav','output/S07-timeline.json','baseline/picture-only.mp4')]
files+=list(Path('art').glob('*.png'))
for p in Path('source').rglob('*'):
 if p.is_file() and '__pycache__' not in str(p):files.append(p)
files+=list(Path('history').glob('*'))
files+=list(Path('.').glob('ACTUAL-S07-V1-*.jpg'));files+=list(Path('output-render').glob('hd-*.json'))
deps=[f'{hashlib.sha256(p.read_bytes()).hexdigest()}  {p}' for p in files];Path('asset-dependencies.sha256').write_text('\n'.join(deps)+'\n');files.append(Path('asset-dependencies.sha256'))
name=Path('Houma-S07-The-Invitation-V1-Editable.zip')
with zipfile.ZipFile(name,'w',zipfile.ZIP_DEFLATED,compresslevel=4) as z:
 for p in sorted(set(files)):z.write(p,p)
with zipfile.ZipFile(name) as z:assert z.testzip() is None;print('entries',len(z.namelist()))
print('sha256',hashlib.sha256(name.read_bytes()).hexdigest(),'bytes',name.stat().st_size)
