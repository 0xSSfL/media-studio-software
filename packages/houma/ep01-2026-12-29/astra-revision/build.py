from pathlib import Path
s=Path('scene01-v2.py').read_text()
def section(a,b,rep):
 global s
 i=s.index(a);j=s.index(b,i+len(a));s=s[:i]+rep+'\n'+s[j:]
s=s.replace("base=capless(P._head('amin',expr,0,0,0,0));return CL._apply(src,CL._field(base,'amin','head-'+expr,flip,'terrace'))","return CL._apply(src,field(expr,flip))")
s=s.replace("im=origpart('amin','torso').convert","im=P._part('amin','torso')[0].convert")
s=s.replace("NIGHT=t<24.2","NIGHT=t<23.58")
s=s.replace("r['shot']","r.get('shot','dressing')")
section("def dressing(t):","# Original empty table",Path('costume.py').read_text()+"""
chairmask=Image.new('L',(W,H));ImageDraw.Draw(chairmask).polygon([(1030,442),(1046,437),(1075,476),(1280,454),(1280,720),(1058,720)],fill=255)
CHAIR=bed.copy();CHAIR.putalpha(chairmask.filter(ImageFilter.GaussianBlur(.7)))\n"""+Path('dressing.py').read_text())
if Path("other.py").exists():exec(Path("other.py").read_text())
Path('morning.py').write_text(s)
