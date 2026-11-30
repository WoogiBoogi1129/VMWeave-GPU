import pathlib,json,subprocess
from record import ROOT,run
from vm_lifecycle import halt
for name in ['thesis-1130-q-a','thesis-1130-q-b']:print(halt(ROOT/'raw'/('preflight-stop-'+name),name),flush=True)
p,rc=run('f-extra-qualification',['python3',str(ROOT/'scripts/f_extra_qual.py')],timeout=1300);print('F qualification result',rc,flush=True)
