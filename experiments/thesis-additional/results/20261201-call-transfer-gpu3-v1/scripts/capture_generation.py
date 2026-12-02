"""Read only selected own process mappings and transport counters; omit credentials."""
import subprocess,json,pathlib
from record import ROOT

def capture(c,out,group,pod=None):
 out=pathlib.Path(out);out.mkdir(exist_ok=True)
 if group=='P0':
  cmds={'guest-runtime':c['ssh']+['sudo sh -c \'cat /etc/vmweave/guest-broker.env; sha256sum /opt/vmweave/lib/libvmweave_guest.so; ps -eo pid,ppid,args | sed -n "/[v]mweave/p"\''], 'worker-maps':['kubectl','exec','-n',c['namespace'],c['worker'],'--','sh','-c','cat /etc/ld.so.preload; for f in /proc/[0-9]*/maps; do if test -r "$f"; then sed -n "/libvgpu\\|libcuda\\|libcublas\\|libcudnn\\|channel/p" "$f"; fi; done']}
 else:
  pod=pod or 'comm-1201-f-backend'
  cmds={'server-runtime':['kubectl','exec','-n',c['namespace'],pod,'-c','server','--','sh','-c','ps -eo pid,ppid,args; for f in /proc/[0-9]*/maps; do if test -r "$f"; then sed -n "/libvgpu\\|libcuda\\|libcublas\\|libcudnn\\|channel\\|ivshmem/p" "$f"; fi; done; echo get_server_list | env CUDA_MPS_PIPE_DIRECTORY=/run/flyt-mps /opt/flyt-test/nvidia-cuda-mps-control'], 'server-node-log':['kubectl','exec','-n',c['namespace'],pod,'-c','server','--','cat','/tmp/node.log']}
 cmds['guest-placement']=c['ssh']+["lscpu; sed -n '/Cpus_allowed/p' /proc/self/status; ps -eo pid,psr,comm; cat /sys/devices/system/clocksource/clocksource0/current_clocksource"]
 target=c['worker'] if group=='P0' else (pod or 'comm-1201-f-backend')
 cmds['backend-placement']=['kubectl','exec','-n',c['namespace'],target]+(['-c','server'] if group!='P0' else [])+['--','sh','-c',"sed -n '/Cpus_allowed/p' /proc/1/status /proc/self/status; ps -eo pid,psr,comm"]
 for name,cmd in cmds.items():
  p=subprocess.run(cmd,capture_output=True,text=True,timeout=30);(out/(name+'.txt')).write_text(p.stdout+p.stderr);(out/(name+'-command.json')).write_text(json.dumps({'command':cmd,'returncode':p.returncode},indent=2))
