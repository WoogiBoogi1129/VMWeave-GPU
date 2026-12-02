import json,time,subprocess,pathlib,os,hashlib
from record import ROOT,run
from prepare_vm import k,NS

def start(instance,out):
 out=pathlib.Path(out);out.mkdir();vm='comm-1201-f-vm' if instance=='a' else 'comm-1201-f-b';pod='comm-1201-f-backend' if instance=='a' else 'comm-1201-f-b-backend';state='flyt-state.json' if instance=='a' else 'flyt-pair-b-state.json'
 def script(name):
  p,rc=run('flyt-pair-'+instance+'-'+name,['env','FLYT_INSTANCE='+instance,'python3',str(ROOT/'scripts'/name)],timeout=300);assert rc==0
 script('prepare_flyt_pair_backend.py');k('patch','vm',vm,'-n',NS,'--type=merge','-p','{"spec":{"runStrategy":"Always"}}')
 for _ in range(150):
  v=k('get','vmi',vm,'-n',NS,'--ignore-not-found','-o','json')
  if isinstance(v,dict) and v.get('status',{}).get('phase')=='Running':break
  time.sleep(2)
 else:raise TimeoutError('F pair VM start')
 script('prepare_flyt_pair_stack.py');script('start_flyt_pair.py');c=json.loads((ROOT/'build'/state).read_text());(out/'identity.json').write_text(json.dumps(c,indent=2))
 subprocess.run(c['scp']+[str(ROOT/'build/guest/interference-probe'),str(ROOT/'build/guest/cuobjdump'),'ubuntu@'+c['ip']+':/tmp/flyt-test/'],check=True)
 subprocess.run(c['ssh']+['sudo mkdir -p /usr/local/cuda/bin && sudo cp /tmp/flyt-test/cuobjdump /usr/local/cuda/bin/cuobjdump'],check=True)
 # cuBLAS aliases go through the verified FLYT client shim.
 subprocess.run(c['ssh']+['cd /tmp/flyt-test && rm -f libcudnn.so.9 libcublas.so.12 libcublasLt.so.12 && ln -sf cricket-client.so libcuda.so && ln -sf cricket-client.so libcuda.so.1'],check=True)
 extra=[ROOT/'build/guest'/name for name in ['comm-probe','sequence-v2.cubin','sequence-v2.ptx']]
 subprocess.run(c['scp']+[str(p) for p in extra]+['ubuntu@'+c['ip']+':/tmp/flyt-test/'],check=True)
 subprocess.run(['kubectl','exec','-n',NS,pod,'-c','server','--','mkdir','-p','/tmp/flyt-test'],check=True)
 for p in extra[1:]:subprocess.run(['kubectl','cp',str(p),NS+'/'+pod+':/tmp/flyt-test/'+p.name,'-c','server'],check=True)
 digest=hashlib.sha256((ROOT/'build/guest/interference-probe').read_bytes()).hexdigest();observed=subprocess.check_output(c['ssh']+['sha256sum /tmp/flyt-test/interference-probe'],text=True);assert observed.split()[0]==digest;(out/'probe-sha256.txt').write_text(observed)
 return c

def stop(instance,out):
 out=pathlib.Path(out);out.mkdir();vm='comm-1201-f-vm' if instance=='a' else 'comm-1201-f-b';pod='comm-1201-f-backend' if instance=='a' else 'comm-1201-f-b-backend';t=time.monotonic_ns();k('patch','vm',vm,'-n',NS,'--type=merge','-p','{"spec":{"runStrategy":"Halted"}}');k('delete','pod',pod,'-n',NS,'--ignore-not-found','--wait=true','--timeout=60s')
 for _ in range(120):
  v=k('get','vmi',vm,'-n',NS,'--ignore-not-found','-o','json')
  if not isinstance(v,dict):break
  time.sleep(1)
 else:raise TimeoutError('F pair stop')
 (out/'result.json').write_text(json.dumps({'complete':True,'request_ns':t,'observed_end_ns':time.monotonic_ns()}))
