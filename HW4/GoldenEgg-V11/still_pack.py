from pathlib import Path
import hashlib,json,zipfile
p=Path(__file__).resolve().parent
meta=json.loads((p/'origin.json').read_text(encoding='utf-8-sig'))
vox=['gojo1','gojo2','gojo3','gojo4','roller','shouts','starburst','wryyy']
source=['still_render.py','still_stage.py','still_finish.py','still_test.py','still_sound.py','still_pack.py','surge_foley.py','still_cues.json','STILL_README.md','replay.py','goldcut.py','nova_shots.py','reference_sound.py','origin.json','orbit.wav']
members=[*source,*('voices/'+v+'.wav' for v in vox)]
for key,val in meta['files'].items():
 f='main/'+key.split('/',2)[2]
 assert hashlib.sha256((p/f).read_bytes()).hexdigest()==val,f
 members.append(f)
if not (p/'STILL_README.md').exists():members[members.index('STILL_README.md')]='README.md'
for f in members:
 if f.endswith('.py'):compile((p/f).read_text(encoding='utf-8-sig'),f,'exec')
with zipfile.ZipFile(p/'GoldenEgg_v11-source.zip','w',compression=zipfile.ZIP_DEFLATED,compresslevel=4) as z:
 for f in members:z.write(p/f,'README.md' if f=='STILL_README.md' else f)
with zipfile.ZipFile(p/'GoldenEgg_v11-source.zip') as z:
 assert z.testzip() is None and z.namelist()==['README.md' if m=='STILL_README.md' else m for m in members]
 for f in members:
  assert z.read('README.md' if f=='STILL_README.md' else f)==(p/f).read_bytes(),f
 print(len(members),'files,',len(meta['files']),'original files verified;', (p/'GoldenEgg_v11-source.zip').stat().st_size,'bytes')
