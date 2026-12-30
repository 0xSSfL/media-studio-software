import sys,hashlib,json
sys.path.insert(0,'source');import pavement
q=json.load(open('REPLAY-EXPECTED.json'));rows=[]
for f,h in q.items():
 im=pavement.render(int(f));a=hashlib.sha256(im.tobytes()).hexdigest();assert a==h,(f,a,h);rows.append({'frame':int(f),'sha256':a,'pixel_exact':True})
print(json.dumps(rows,indent=2))
