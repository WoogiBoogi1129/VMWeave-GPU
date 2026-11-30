import json,re,subprocess,shlex,hashlib
from record import ROOT,run
from measure_e1 import ENV
IDS={1:0,10:13,100:14,1000:15}
def measure(block,stage,c,duration=3,warm=1):
 results=[]
 for enabled in ([0,1] if block%2==0 else [1,0]):
  for K,id in IDS.items():
   out=ROOT/'raw'/f'{stage}-E5b-b{block:02d}-P{enabled}-K{K}';out.mkdir();remote='/tmp/thesis-guest/'+out.name
   env=ENV.replace('VMWEAVE_KERNEL_BATCH=0','VMWEAVE_KERNEL_BATCH='+str(enabled))
   command=c['ssh']+['mkdir -p '+remote+' && sudo timeout -k 5 120 env '+env+' /tmp/thesis-guest/batch-probe-v2 /tmp/thesis-guest/sequence-v2.ptx '+remote+' '+str(id)+' '+str(duration)+' '+str(warm)+' 0']
   p,rc=run(out.name,command,timeout=150);subprocess.run(c['scp']+['ubuntu@'+c['ip']+':'+remote+'/*.u64',str(out)],capture_output=True,timeout=30)
   rows=[]
   for line in (p/'stdout.txt').read_text().splitlines():
    if line.startswith('{'):rows.append(json.loads(line))
   stats=re.findall(r'kernel-batch packets=(\d+) submitted=(\d+) terminal_error=(\d+)',(p/'stderr.txt').read_text());actual=[x for x in rows if x.get('event')=='RESULT'];correct=rc==0 and len(actual)==1 and actual[0]['correctness']=='PASS';counter_valid=(bool(stats) and int(stats[-1][2])==0 and int(stats[-1][1])==actual[0]['total_launches']) if enabled and correct else not enabled and not stats
   r={'experiment':'E5b','batch_opcode':'0x2035','caps_opcode':'0x2034','max_records':128,'flush_target_us':200,'stage':stage,'block':block,'group':'P'+str(enabled),'K':K,'command_run_id':p.name,'returncode':rc,'valid':bool(correct and counter_valid),'events':rows,'batch_counters':stats,'duration_s':duration,'warm_s':warm,'warm_min_operations':10,'identity':c,'binary_sha256':hashlib.sha256((ROOT/'build/guest/batch-probe-v2').read_bytes()).hexdigest(),'ptx_sha256':hashlib.sha256((ROOT/'build/guest/sequence-v2.ptx').read_bytes()).hexdigest()};(out/'result.json').write_text(json.dumps(r,indent=2));results.append(r);print(json.dumps({'stage':stage,'block':block,'group':r['group'],'K':K,'valid':r['valid']}),flush=True)
 return results
