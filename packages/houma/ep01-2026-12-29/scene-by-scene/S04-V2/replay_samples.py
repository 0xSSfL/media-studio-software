from pathlib import Path
import json,hashlib,sys
sys.path.insert(0,'source')
import s04
q=json.load(open('REPLAY-EXPECTED.json'));rows=[]
for f,expected in q.items():
 im,r=s04.render(int(f));actual=hashlib.sha256(im.convert('RGB').tobytes()).hexdigest();assert actual==expected,(f,actual,expected)
 rows.append({'frame':int(f),'sha256':actual,'pixel_exact':True})
print(json.dumps(rows,indent=2))
