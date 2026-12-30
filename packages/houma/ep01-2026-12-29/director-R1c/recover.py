import zipfile,pathlib as p,sys
def restore(z,d,l=0):
 with zipfile.ZipFile(z) as a:
  for f in a.infolist():
   if f.is_dir() or '__MACOSX' in f.filename: continue
   assert '..' not in p.Path(f.filename).parts and not f.filename.startswith('/')
   dst=d/f.filename
   if not dst.exists():a.extract(f,d)
   if dst.suffix=='.zip' and l<2: restore(dst,dst.with_suffix(''),l+1)
for n in sys.argv[1:]:restore('in/'+n+'.zip',p.Path('src')/n)
