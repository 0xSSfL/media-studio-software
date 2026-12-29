from pathlib import Path
s=Path('baseline.py').read_text()
s=s[:s.index('def bedroom(')]+Path('wake.py').read_text()+'\n'+s[s.index('def anchor('):]
s=s.replace('if t<19:r=bedroom','if t<19.75:r=bedroom')
if Path('pull.py').exists():exec(Path('pull.py').read_text())
Path('morning.py').write_text(s)
