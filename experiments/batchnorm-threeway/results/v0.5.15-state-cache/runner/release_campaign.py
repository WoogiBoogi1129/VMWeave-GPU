from campaign_bn import MODELS,stage_store,measure,archive,reset,save
from record import ROOT
from vm_lifecycle import start,halt
import flyt_pair_lifecycle as f
import json,subprocess as sp,traceback,hashlib
from stage_bn import remote
spec=json.loads((ROOT/'release-protocol.json').read_text())
raw=ROOT/'raw'
for block,order in enumerate(spec['group_orders']):
    for group in order:
        stem=f'release15-b{block:02d}-{group}'
        if (raw/(stem+'-done.json')).is_file():continue
        if group=='F-SHM':
            c=f.start('a',raw/(stem+'-start'))
        else:
            c=start(raw/(stem+'-start'),'bn-threeway-p')
        success={}
        try:
            stage_store(c)
            if group=='F-SHM':
                evidence=sp.check_output(['kubectl','exec','-n',c['namespace'],'comm-1201-f-backend','-c','server','--','sh','-ec','nvidia-smi --query-gpu=uuid --format=csv,noheader; sha256sum /opt/flyt-test/cricket-rpc-server'],text=True)
                assert spec['gpu'] in evidence and spec['flyt_server_sha256'] in evidence
                guest=sp.check_output(c['ssh']+['sha256sum /tmp/flyt-test/cricket-client.so; uname -r'],text=True)
                assert spec['flyt_client_sha256'] in guest
                save(raw/(stem+'-flags.json'),dict(server=evidence,guest=guest))
            if group!='F-SHM':
                assert c['channel_status']['gpuUUID']==spec['gpu']
                lib=ROOT/'build/release/libvmweave_guest.so'
                dest=remote+'/release15'
                sp.run(c['ssh']+['mkdir -p '+dest],check=True)
                sp.run(c['scp']+[str(lib),'ubuntu@'+c['ip']+':'+dest+'/libvmweave_guest.so'],check=True)
                state=sp.check_output(c['ssh']+['cd '+dest+' && ln -sfn libvmweave_guest.so libcuda.so.1 && sha256sum libvmweave_guest.so /opt/vmweave/control/guest_broker.py && p=$(pgrep -of "^/usr/bin/python3 /opt/vmweave/control/guest_broker.py ") && sudo cat /proc/$p/environ | tr "\\0" "\\n" | grep -E "^VMWEAVE_(BULK_COPY|KERNEL_BATCH)="'],text=True)
                assert state.split()[0]==spec['guest_sha256'] and all('VMWEAVE_'+x+'=1' in state.splitlines() for x in ['BULK_COPY','KERNEL_BATCH'])
                assert spec['broker_sha256'] in state
                save(raw/(stem+'-flags.json'),dict(state=state,channel= c['channel_status'],worker=c['worker_uid']))
            for m in spec['model_orders'][block]:
                if group=='F-SHM':reset(c,raw/(stem+'-'+m+'-manager'))
                path=raw/f'release15-E2-b{block:02d}-{group}-{m}'
                try:
                    success[m]=measure(group,block,'release15',m,c,[(spec['loads'][m][0]['rps'],8)])
                except Exception as exc:
                    success[m]=False
                    save(raw/(stem+'-'+m+'-failure.json'),dict(reason=str(exc),trace=traceback.format_exc()))
                for file in [*path.glob('load-*/requests.jsonl'),*path.glob('warmup.jsonl')]:archive(file)
                print(block,group,m,success[m],flush=True)
        finally:
            if group=='F-SHM':f.stop('a',raw/(stem+'-stop'))
            else:halt(raw/(stem+'-stop'),'bn-threeway-p')
        save(raw/(stem+'-done.json'),success)
