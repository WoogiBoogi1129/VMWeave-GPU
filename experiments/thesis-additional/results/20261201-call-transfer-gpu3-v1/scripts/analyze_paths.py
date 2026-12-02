import json,re,struct,collections,csv
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
rows=[]
paths=list((ROOT/'raw').glob('qualification2-*/path-trace.txt'))+list((ROOT/'raw').glob('qualification-B-reset-*/path-trace.txt'))
for p in sorted(paths):
 d=json.loads((p.parent/'result.json').read_text());active=False;opcodes=collections.Counter();rpc=collections.Counter();sizes=collections.Counter();bulk=collections.Counter();pending=None;f_req=[];f_resp=[];socktimes=[]
 for line in p.read_text().splitlines():
  # With -xx, payload and fd path are escaped. Select first quoted payload after fd argument.
  match=re.search(r'\)?,?\s*"((?:\\x[0-9a-f]{2})*)"',line)
  # fd paths have no quotes in -yy; the first quoted string is actual data.
  match=re.search(r'"((?:\\x[0-9a-f]{2})+)"',line)
  if not match:continue
  data=bytes.fromhex(match[1].replace('\\x',''))
  if b'MEASURE_BEGIN' in data:active=True;continue
  if b'MEASURE_END' in data:active=False
  if not active:continue
  if 'sendto(' in line and 'UNIX-STREAM' in line:
   if data.startswith(b'VMW2') and len(data)==24:
    magic,op,n,cap=struct.unpack('<IIQQ',data);opcodes[hex(op)]+=1;pending=op
   elif pending==0x7ff3 and len(data)>=48:
    direction=struct.unpack_from('<I',data)[0];n=struct.unpack_from('<Q',data,40)[0];bulk[(direction,n)]+=1;pending=None
  if 'write(' in line and 'TCP:' in line and len(data)>=28:
   # record marking + XID + CALL + RPCv2 + program + version + procedure
   if struct.unpack_from('>I',data,8)[0]==0:
    op=struct.unpack_from('>I',data,24)[0];rpc[op]+=1
    if op==118:f_req.append(int(re.search(r', (\d+)\) =',line)[1]))
  if 'read(' in line and 'TCP:' in line and len(data)>=36 and len(f_resp)<len(f_req):
   f_resp.append(int(re.search(r' = (\d+)',line)[1]))
  if 'recvfrom(' in line and 'UNIX-STREAM' in line:
   t=re.search(r'<([0-9.]+)>$',line)
   if t:socktimes.append(float(t[1])*1e6)
 row={'cell':p.parent.name,'valid':d['valid'],'kind':d['kind'],'group':d['group'],'size_or_K':d['size_or_K'],'operations':d['operations'],'measured_broker_opcodes':dict(opcodes),'measured_rpc_procedures':dict(rpc),'measured_bulk_descriptors':[{'direction':k[0],'chunk_bytes':k[1],'count':v} for k,v in bulk.items()],'F_getcount_TCP_record_request_bytes':sorted(set(f_req)),'F_getcount_TCP_record_response_bytes':sorted(set(f_resp)),'guest_socket_recv_wait_us':socktimes,'timing_scope':'Diagnostic strace only; guest local syscall duration includes tracing and response wait. Not worker-only or pure transfer time.'}
 if d['kind']=='A':assert (rpc[118] if d['group']=='F-SHM' else opcodes['0x1001'])==d['operations'],row
 if d['kind'] in ['H2D','D2H'] and d['group']=='P-bulk':
  expected=d['operations']*max(1,d['size_or_K']//16777216) if d['size_or_K']>=1048576 else 0
  assert opcodes['0x7ff3']==expected,row
  expected_descriptors={(1 if d['kind']=='H2D' else 2,min(d['size_or_K'],16777216)):expected} if expected else {}
  assert dict(bulk)==expected_descriptors,row
 if d['kind']=='B':
  if d['group']=='F-SHM':assert rpc[1018]==d['operations']*d['size_or_K'] and rpc[116]==d['operations']
  if d['group']=='P0':assert opcodes['0x2033']==d['operations']*d['size_or_K'] and opcodes['0x2035']==0
  if d['group']=='P-batch':assert opcodes['0x2035']>0 and opcodes['0x2033']==0
 if d['kind'] in ['H2D','D2H'] and d['group']=='F-SHM':assert rpc[439]==d['operations']
 rows.append(row)
(ROOT/'analysis/path-verification.json').write_text(json.dumps({'rows':rows,'status':'all assertions passed','source_contracts':{'A_P':'GET_DEVICE_COUNT0x1001, request payload0 response4; broker24-byte request and16+4-byte response','A_F':'RPC118 VOID args result(status,count)8bytes;44-byte request36-byte response TCP records observed','B_P':'typed launch0x2033, batch0x2035;0x1020 synchronization','C_P':'bulk0x7ff3 descriptor48B, direction1H2D/2D2H; >=1MiB chunks, max16MiB','C_F':'RPC439 CUDA_MEMCPY_IVSHMEM carries control; payload through shared memory, source and copy counters checked'}},indent=2))
print('Validated',len(rows),'separate traced conditions')
