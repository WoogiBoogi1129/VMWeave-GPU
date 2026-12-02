from record import ROOT
from vm_lifecycle import start,halt
from flags import prepare_next
from stage_bn import remote
import hashlib,subprocess as sp
name='bn-threeway-p'
c=start(ROOT/'raw/candidate-stage-start',name)
try:
    lib=ROOT/'build/candidate/libvmweave_guest.so'
    dest=remote+'/candidate-auto'
    sp.run(c['ssh']+['mkdir -p '+dest],check=True)
    sp.run(c['scp']+[str(lib),'ubuntu@'+c['ip']+':'+dest+'/libvmweave_guest.so'],check=True)
    h=hashlib.sha256(lib.read_bytes()).hexdigest()
    assert sp.check_output(c['ssh']+['cd '+dest+' && ln -sfn libvmweave_guest.so libcuda.so.1 && sha256sum libvmweave_guest.so'],text=True).split()[0]==h
    prepare_next(c,True)
finally:
    halt(ROOT/'raw/candidate-stage-stop',name)
