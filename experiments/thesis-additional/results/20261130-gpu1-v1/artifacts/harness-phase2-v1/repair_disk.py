import time,json,subprocess,pathlib
from prepare_vm import k,NAME,NS,BASE
from record import ROOT
for _ in range(120):
 v=k('get','vmi',NAME,'-n',NS,'--ignore-not-found','-o','json');c=k('get','sharedmemorychannel',NAME,'-n',NS,'-o','json')
 if not v and c.get('status',{}).get('phase')=='Stopped':break
 time.sleep(1)
else:raise RuntimeError('VM still active, refusing disk conversion')
(ROOT/'raw/disk-failed-boot-stopped.json').write_text(json.dumps(c,indent=2))
p=BASE/'root';subprocess.run(['qemu-img','info','--output=json',str(p/'disk.qcow2')],check=True)
subprocess.run(['qemu-img','convert','-f','qcow2','-O','raw',str(p/'disk.qcow2'),str(p/'disk.img.new')],check=True)
(p/'disk.img').rename(p/'blank-disk.failed-boot.img');(p/'disk.img.new').rename(p/'disk.img');(p/'disk.img').chmod(0o666)
subprocess.run(['qemu-img','info','--output=json',str(p/'disk.img')],check=True)
k('patch','vm',NAME,'-n',NS,'--type=merge','-p','{"spec":{"runStrategy":"Always"}}');print('Converted offline QCOW2 into PVC raw disk.img; restarted owned VM')
