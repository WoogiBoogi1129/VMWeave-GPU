import json,time,subprocess as sp
from pathlib import Path
d=Path(__file__).resolve().parents[1]
for b in range(3):
    marker=d/'raw'/f'opt-b{b:02d}-F-SHM-start/identity.json'
    while not marker.exists():time.sleep(5)
    c=json.loads(marker.read_text())
    client=sp.check_output(c['ssh']+['sha256sum /tmp/flyt-test/cricket-client.so'],text=True).split()[0]
    server=sp.check_output(['kubectl','-n',c['namespace'],'exec','comm-1201-f-backend','-c','server','--','sha256sum','/opt/flyt-test/cricket-rpc-server'],text=True).split()[0]
    s=json.loads((d/'opt-protocol.json').read_text())['artifacts']
    assert client==s['build/client/cpu/cricket-client.so'] and server==s['build/server/cpu/cricket-rpc-server']
    (d/'raw'/f'opt-b{b:02d}-F-SHM-installed.json').write_text(json.dumps(dict(block=b,client=client,server=server,vmi=c['vmi_uid'],backend=c['backend_uid']),indent=2)+'\n')
