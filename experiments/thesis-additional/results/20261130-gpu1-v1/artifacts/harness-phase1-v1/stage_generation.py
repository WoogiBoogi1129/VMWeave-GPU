"""Restore ephemeral guest executables and verify exact bytes on every generation."""
import subprocess,json,hashlib
from record import ROOT

def stage(c):
 folders={'/tmp/thesis-guest':[ROOT/'build/guest'/x for x in ['batch-probe-v2','sequence-v2.ptx','activity-probe','vram-probe','interference-probe']],'/tmp/thesis-rodinia':[ROOT/'build/rodinia'/x for x in ['nw','lu','srad','sc']]}
 # Only actual user-space CUDA libraries, never native libcuda in the VM.
 libs=[p for p in (ROOT/'build/cuda-libs').iterdir() if p.is_file() and p.name.startswith(('libcudart.so','libcublas.so','libcublasLt.so'))]
 expected={}
 # Prefer matching persistent libraries already installed for model qualification.
 persistent={}
 for p in libs:
  digest=hashlib.sha256(p.read_bytes()).hexdigest();target='/opt/flyt-cuda-libs/'+p.name
  check=subprocess.run(c['ssh']+['sha256sum '+target],capture_output=True,text=True)
  if check.returncode or check.stdout.split()[0]!=digest:
   target='/opt/thesis-generation-libs/'+p.name;check=subprocess.run(c['ssh']+['sha256sum '+target],capture_output=True,text=True)
   if check.returncode or check.stdout.split()[0]!=digest:
    subprocess.run(c['scp']+[str(p),'ubuntu@'+c['ip']+':/tmp/'+p.name],check=True)
    subprocess.run(c['ssh']+['sudo mkdir -p /opt/thesis-generation-libs && sudo mv /tmp/'+p.name+' '+target],check=True)
  persistent[p.name]=target
 for folder,files in folders.items():
  subprocess.run(c['ssh']+['mkdir -p '+folder],check=True);subprocess.run(c['scp']+[str(x) for x in files]+['ubuntu@'+c['ip']+':'+folder+'/'],check=True)
  subprocess.run(c['ssh']+['; '.join('ln -sf '+target+' '+folder+'/'+name for name,target in persistent.items())],check=True)
  expected.update({folder+'/'+p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files+libs})
 result=subprocess.run(c['ssh']+['sha256sum '+' '.join(expected)],capture_output=True,text=True,check=True)
 observed={line.split()[1]:line.split()[0] for line in result.stdout.splitlines()};assert observed==expected,'Guest generation byte mismatch'
 trim=subprocess.run(c['ssh']+['sudo fstrim -v /'],capture_output=True,text=True,timeout=60)
 return {'expected_and_verified_sha256':expected,'vmi_uid':c['vmi_uid'],'owned_guest_trim':{'rc':trim.returncode,'stdout':trim.stdout,'stderr':trim.stderr}}
