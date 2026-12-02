import json
import subprocess
import shlex
import time
from record import ROOT
spec=json.loads((ROOT/'release-protocol.json').read_text())
code="""from pathlib import Path
import json
for p in Path('/proc').glob('[0-9]*'):
 try:
  argv=(p/'cmdline').read_bytes().split(b'\\0')
  if not any(arg.endswith(b'/ts/model_service_worker.py') for arg in argv): continue
  env=dict(item.split(b'=',1) for item in (p/'environ').read_bytes().split(b'\\0') if b'=' in item)
  keys=['VMWEAVE_BULK_COPY','VMWEAVE_KERNEL_BATCH','VMWEAVE_STATE_CACHE','FLYT_STATE_CACHE','LD_PRELOAD']
  maps=set()
  for row in (p/'maps').read_text().splitlines():
   file=row.split()[-1]
   if file.endswith(('libvmweave_guest.so','cricket-client.so')):maps.add(file)
  print(json.dumps(dict(env={key:env.get(key.encode(),b'').decode() for key in keys},mapped=sorted(maps))))
 except (OSError,ValueError):continue
"""
raw=ROOT/'raw'
for b,groups in enumerate(spec['group_orders']):
 for group in groups:
  for model in spec['model_orders'][b]:
   path=raw/f'release15-E2-b{b:02d}-{group}-{model}'
   while not (path/'context.json').exists():time.sleep(3)
   while not (path/'model-readiness.jsonl').exists() and not (path/'result.json').exists():time.sleep(2)
   if (path/'policy.json').is_file():continue
   while not (path/'result.json').exists():
    c=json.loads((path/'context.json').read_text())['identity']
    p=subprocess.run(c['ssh']+['sudo python3 -c '+shlex.quote(code)],capture_output=True,text=True,timeout=15)
    rows=[json.loads(line) for line in p.stdout.splitlines() if line.startswith('{')]
    if len(rows)==1 and rows[0]['mapped']:
     r=rows[0]; e=r['env']
     if group=='F-SHM':assert any(x.endswith('/cricket-client.so') for x in r['mapped'])
     else:
      assert any(x.endswith('/release15/libvmweave_guest.so') for x in r['mapped'])
      assert e['VMWEAVE_BULK_COPY']==e['VMWEAVE_KERNEL_BATCH']=='1' and e['VMWEAVE_STATE_CACHE']==('0' if group=='Wire' else '')
     (path/'policy.json').write_text(json.dumps(r,indent=2)+'\n');break
    time.sleep(3)
