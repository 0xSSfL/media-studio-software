from pathlib import Path
import zipfile,hashlib,sys
files=[Path(x) for x in ('README.md','render_hd.py','render_open_patch.py','replay_picture.sh','S05-initial-render-source.py','assemble_verify.py','package_s05.py','replay_samples.py','REPLAY-EXPECTED.json','S05-V1-MANIFEST.json','carry.png','physical-table-mask.png','workshop-chair.png','S04-LAST.png','output/S05-dry.wav','output/S05-timeline.json','art/NEIGHBORHOOD-V54-LIVING-PLATE.png','art/work-source.png','art/parcel.png')]
if Path('REPLAY-RECEIPT.json').exists():files.append(Path('REPLAY-RECEIPT.json'))
for p in Path('source').rglob('*'):
 if p.is_file() and '__pycache__' not in str(p) and p.name not in ('s04.py','s06.py','render_patch.py','courier_variant.py'):files.append(p)
files+=list(Path('patch-render').glob('*.json'));files+=list(Path('.').glob('ACTUAL-*.jpg'));files+=list(Path('.').glob('baseline.jpg'));files+=list(Path('output-render').glob('hd-*.json'))
deps=[f'{hashlib.sha256(p.read_bytes()).hexdigest()}  {p}' for p in files];Path('asset-dependencies.sha256').write_text('\n'.join(deps)+'\n');files.append(Path('asset-dependencies.sha256'))
name=Path('Houma-S05-Lunch-V1-Editable.zip')
with zipfile.ZipFile(name,'w',zipfile.ZIP_DEFLATED,compresslevel=4) as z:
 for p in sorted(set(files)):z.write(p,p)
with zipfile.ZipFile(name) as z:assert z.testzip() is None;print('entries',len(z.namelist()))
print('sha256',hashlib.sha256(name.read_bytes()).hexdigest(),'bytes',name.stat().st_size)
