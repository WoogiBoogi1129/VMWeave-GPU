import pathlib,subprocess,hashlib,json
from record import ROOT
def stage(c):
 folder='/tmp/thesis-guest';subprocess.run(c['ssh']+['mkdir -p '+folder],check=True)
 files=[p for p in (ROOT/'build/guest').iterdir() if p.is_file() and p.name in ['interference-probe','comm-probe','sequence-v2.ptx','sequence-v2.cubin','cuobjdump','path-trace.so']]
 subprocess.run(c['scp']+[str(p) for p in files]+['ubuntu@'+c['ip']+':'+folder+'/'],check=True)
 expected={folder+'/'+p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
 for p in (ROOT/'build/cuda-libs').iterdir():
  target='/opt/thesis-libs/'+p.name;digest=hashlib.sha256(p.read_bytes()).hexdigest();q=subprocess.run(c['ssh']+['sha256sum '+target],capture_output=True,text=True)
  if q.returncode or q.stdout.split()[0]!=digest:
   subprocess.run(c['scp']+[str(p),'ubuntu@'+c['ip']+':/tmp/'+p.name],check=True);subprocess.run(c['ssh']+['sudo mkdir -p /opt/thesis-libs && sudo mv /tmp/'+p.name+' '+target],check=True)
  subprocess.run(c['ssh']+['ln -sf '+target+' '+folder+'/'+p.name],check=True)
  expected[target]=digest
 q=subprocess.check_output(c['ssh']+['sha256sum '+' '.join(expected)],text=True);observed={l.split()[1]:l.split()[0] for l in q.splitlines()};assert expected==observed
 return expected
