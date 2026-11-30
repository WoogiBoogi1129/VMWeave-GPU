import pathlib,json,hashlib,subprocess,shutil
from record import ROOT,run
base=pathlib.Path('/home/ubuntu/taeuk/flyt-k8s-poc-github/.local/rodinia-threeway-20261023');out=ROOT/'artifacts';out.mkdir(exist_ok=True)
result={}
for name in ['flyt-host','flyt-guest']:
 d=base/name
 def git(*a):return subprocess.check_output(['git','-C',str(d),*a],text=True)
 x={'origin':git('remote','get-url','origin').strip(),'commit':git('rev-parse','HEAD').strip(),'status':git('status','--short'),'submodules':git('submodule','status')};patch=git('diff','--binary');(out/(name+'.patch')).write_text(patch);x['patch_sha256']=hashlib.sha256(patch.encode()).hexdigest();result[name]=x
 sub=d/'submodules/libtirpc';sp=subprocess.check_output(['git','-C',str(sub),'diff','--binary'],text=True);(out/(name+'-libtirpc.patch')).write_text(sp)
# Small source inputs and exact diagnostic sources; binaries separately hashed, no weights/disks/images.
for filename in ['probe-v2.c','flyt-probe.c','activity-probe.c','compute_probe.cu','nw_cpu.c','Model.Containerfile','Service.Containerfile']:
 p=ROOT/'build'/filename
 if p.exists():shutil.copy2(p,out/filename)
for filename in ['nw-reference.bin','srad-reference/output-02.bin','sc-reference/output.txt']:
 p=ROOT/'build'/filename;target=out/'cpu-references'/filename;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,target)
result['flyt_runtime_files']={}
for p in pathlib.Path('/tmp/vmweave-thesis-20261130/flyt-runtime').iterdir():
 if p.is_file():result['flyt_runtime_files'][p.name]={'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size}
result['guest_base_disk_qcow2']={'sha256':hashlib.file_digest(open('/tmp/vmweave-thesis-20261130/root/disk.qcow2','rb'),'sha256').hexdigest(),'origin':'local observed localhost/flyt-evidence-guest:16g-20260922; extracted disk/disk.img or qcow2 and converted to raw; not included'}
for image in ['localhost/flyt-evidence-guest:16g-20260922','localhost/vmweave-rnn-builder:validated','localhost/flyt-threeway-server:20261025','localhost/thesis-model-env:20261130','localhost/thesis-service-env:20261130']:
 a=json.loads(subprocess.check_output(['podman','image','inspect',image],text=True))[0];result.setdefault('local_images',{})[image]={k:a.get(k) for k in ['Id','Digest','RepoDigests','Created','Size']}
(out/'provenance.json').write_text(json.dumps(result,indent=2));print('provenance collected')
