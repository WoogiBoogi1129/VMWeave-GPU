import pathlib,subprocess,json,time,shlex
from prepare_vm import k,NAME,NS,PRIVATE
from record import ROOT
start=time.monotonic();timeline=[]
for _ in range(150):
 v=k('get','vmi',NAME,'-n',NS,'--ignore-not-found','-o','json')
 if isinstance(v,dict) and v.get('status',{}).get('phase')=='Running' and v['status'].get('interfaces'):
  ip=v['status']['interfaces'][0].get('ipAddress')
  if ip:break
 time.sleep(2)
else:raise RuntimeError('VMI Running timeout')
opts=['-i',str(PRIVATE/'guest-key'),'-o','BatchMode=yes','-o','ConnectTimeout=5','-o','StrictHostKeyChecking=accept-new','-o','UserKnownHostsFile='+str(PRIVATE/'known-hosts')]
ssh=['ssh',*opts,'ubuntu@'+ip];scp=['scp',*opts]
for _ in range(30):
 r=subprocess.run(ssh+['true'],capture_output=True,timeout=8)
 if r.returncode==0:break
 time.sleep(2)
else:
 # Pod network may be unreachable from this host; forward only this experiment's SSH port.
 pods=k('get','pods','-n',NS,'-l','kubevirt.io/domain='+NAME,'-o','json')['items']
 assert len(pods)==1
 log=(PRIVATE/'port-forward.log').open('a')
 pf=subprocess.Popen(['kubectl','port-forward','-n',NS,'pod/'+pods[0]['metadata']['name'],'18130:22'],stdout=log,stderr=log)
 (PRIVATE/'port-forward.pid').write_text(str(pf.pid));time.sleep(2)
 ssh=['ssh',*opts,'-p','18130','ubuntu@127.0.0.1'];scp=['scp',*opts,'-P','18130'];ip='127.0.0.1'
 r=subprocess.run(ssh+['true'],capture_output=True,timeout=10)
 if r.returncode:raise RuntimeError('SSH via owned Pod forward failed: '+r.stderr.decode())
conn={'ip':ip,'vm':NAME,'namespace':NS,'vmi_uid':v['metadata']['uid'],'ssh':ssh,'scp':scp};(ROOT/'build/connection.json').write_text(json.dumps(conn,indent=2))
subprocess.run(scp+['-r',str(ROOT/'build/guest'),'ubuntu@'+ip+':/tmp/thesis-guest'],check=True)
subprocess.run(ssh+['sudo sh /tmp/thesis-guest/install_guest_broker.sh /tmp/thesis-guest && sudo systemctl restart vmweave-guest-broker.service && sudo systemctl --no-pager status vmweave-guest-broker.service'],check=True)
subprocess.run(ssh+['mkdir -p /tmp/thesis-rodinia; ls /opt; /opt/torch-venv/bin/python -c "import torch; print(torch.__version__)"; uname -a; sha256sum /opt/vmweave/lib/libvmweave_guest.so'],check=True)
subprocess.run(scp+[str(ROOT/'build/rodinia'/s) for s in ['nw','lu','srad','sc']]+[str(ROOT/'build/cuda-libs/libcudart.so.12'),'ubuntu@'+ip+':/tmp/thesis-rodinia/'],check=True)
print(json.dumps({'status':'guest_ready','ip':ip,'vmi_uid':v['metadata']['uid'],'setup_elapsed_s':time.monotonic()-start}))
