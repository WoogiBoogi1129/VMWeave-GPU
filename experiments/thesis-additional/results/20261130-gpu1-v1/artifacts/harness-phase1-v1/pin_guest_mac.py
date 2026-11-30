import json,pathlib
from record import ROOT,run
from prepare_vm import k,NS
import flyt_lifecycle
run('flyt-netplan-readonly-confirm',['debugfs','-R','cat /etc/netplan/50-cloud-init.yaml',str(ROOT/'build/flyt-partition-readonly.img')],timeout=20)
flyt_lifecycle.stop(ROOT/'raw/f-network-qualification-stop')
macs={'thesis-1130-f-vm':'ae:37:39:71:12:80','thesis-1130-p-a':'e6:35:18:4b:b9:b9','thesis-1130-q-a':'ba:0c:5e:9c:a5:b9','thesis-1130-q-b':'4a:8a:c7:31:93:87'}
for name,mac in macs.items():
 v=k('get','vm',name,'-n',NS,'-o','json');assert v['spec']['runStrategy']=='Halted';interfaces=v['spec']['template']['spec']['domain']['devices']['interfaces'];assert len(interfaces)==1;interfaces[0]['macAddress']=mac
 patch={'spec':{'template':{'spec':{'domain':{'devices':{'interfaces':interfaces}}}}}};k('patch','vm',name,'-n',NS,'--type=merge','-p',json.dumps(patch));print(name,mac,'fixed to first boot disk network configuration',flush=True)
(ROOT/'build/stable-macs.json').write_text(json.dumps(macs,indent=2))
