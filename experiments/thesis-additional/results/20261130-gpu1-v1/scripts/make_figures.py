"""Static thesis figures from main block data only; no plots for missing results."""
import pathlib,json,shutil
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
R=pathlib.Path(__file__).resolve().parents[1];A=R/'analysis/main';F=R/'figures';F.mkdir(exist_ok=True);plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'savefig.bbox':'tight'})
captions=[]
def get(name):
 p=A/(name+'.json');return json.loads(p.read_text()) if p.exists() else []
def save(fig,name,caption,sources):
 fig.savefig(F/(name+'.pdf'));fig.savefig(F/(name+'.png'),dpi=240);plt.close(fig);captions.append({'figure':name,'caption_ko':caption,'sources':['analysis/main/'+x+'.json' for x in sources]})
r=get('E1-ratio-summary')
if r:
 fig,ax=plt.subplots(figsize=(6.5,3.5));ws=['nw','lu','srad','sc'];xx=np.arange(4)
 for i,(g,m) in enumerate([('F-SHM','o'),('P0','s')]):
  v=[next((x for x in r if x['workload']==w and x['numerator']==g and x['denominator']=='N'),None) for w in ws];idx=[j for j,x in enumerate(v) if x];ax.errorbar(xx[idx]+(i-.5)*.12,[v[j]['mean'] for j in idx],yerr=[v[j]['sd'] or 0 for j in idx],fmt=m+'-',color='black',mfc='white' if i==0 else 'black',capsize=3,label=g)
 ax.axhline(1,color='gray',ls='--');ax.set_xticks(xx,[w.upper() for w in ws]);ax.set_ylabel('Paired time ratio to Native');ax.legend();save(fig,'figure-4-1','그림 4-1. 대응 독립 블록의 Native 대비 실행시간비. 기호는 블록 시간비 평균, 오차막대는 표본 표준편차이다. 1보다 클수록 Native보다 느리다.',['E1-ratio-summary','E1-paired-ratios'])
r=get('E5b-summary');b=get('E5b-blocks')
if r:
 fig,axes=plt.subplots(1,2,figsize=(8,3.4))
 for group,m in [('P0','o'),('P1','s')]:
  v=sorted([x for x in r if x['group']==group],key=lambda x:x['K']);axes[0].errorbar([x['K'] for x in v],[x['mean']/1e6 for x in v],yerr=[(x['sd'] or 0)/1e6 for x in v],fmt=m+'-',color='black',mfc='white' if group=='P0' else 'black',capsize=3,label=group)
 v=[x for x in b if x['group']=='P1' and x['valid']];ks=sorted(set(x['K'] for x in v));rates=[np.mean([x['packets']/x['submitted'] for x in v if x['K']==k]) for k in ks];axes[1].plot(ks,rates,'ks-');axes[0].set_ylabel('Time per K launches + sync (ms)');axes[1].set_ylabel('Batch packets / submitted launches')
 for ax in axes:ax.set_xscale('log');ax.set_yscale('log');ax.set_xlabel('K')
 axes[0].legend();save(fig,'figure-4-2','그림 4-2. typed 기본 스트림에서 K회 커널 호출과 마지막 동기화 비용 및 P1 배치 패킷/제출 호출 비율. 패킷 카운터에는 준비·워밍업 호출도 포함된다. 양 패널의 두 축은 로그 척도이며 시간 오차막대는 독립 블록 평균의 표본 표준편차이다.',['E5b-summary','E5b-blocks'])
r=get('E2-summary')
if r:
 fig,axes=plt.subplots(1,2,figsize=(8,3.5))
 for group,m in [('N','o'),('F-SHM','^'),('P0','s')]:
  for ax,metric in zip(axes,['success_throughput_rps','latency_p95_ms']):
   v=[x for x in r if x['group']==group and x['metric']==metric];ax.errorbar([x['load_rps'] for x in v],[x['mean'] for x in v],yerr=[x['sd'] or 0 for x in v],fmt=m+'-',color='black',mfc='white' if group=='N' else 'black',capsize=3,label=group);ax.set_xlabel('Offered load (requests/s)')
 axes[0].set_ylabel('Correct successful requests/s');axes[1].set_ylabel('Within-block p95 latency (ms)');axes[0].legend();save(fig,'figure-4-3','그림 4-3. VGG11 FP32 batch 1의 실제 TorchServe 처리량과 성공 요청의 블록별 p95 지연. 오차막대는 독립 블록 간 표준편차이며 요청 수를 독립 반복 수로 세지 않는다. 실제 측정된 비교군만 표시한다.',['E2-summary','E2-blocks'])
r=get('E4-summary')
if r:
 fig,ax=plt.subplots(figsize=(7,3.5));kinds=['compute','H2D','D2H'];groups=sorted(set(x['group'] for x in r));i=0
 for group in groups:
  for side,m in [('A','o'),('B','s')]:
   v=[next((x for x in r if (x['group'],x['side'],x['kind'],x['metric'])==(group,side,k,'throughput_retention')),None) for k in kinds];idx=[j for j,x in enumerate(v) if x];ax.errorbar(np.array(idx)+(i-(len(groups)*2-1)/2)*.06,[v[j]['mean'] for j in idx],yerr=[v[j]['sd'] or 0 for j in idx],fmt=m+('-' if group=='P0' else '--'),color='black',mfc='white' if side=='A' else 'black',capsize=3,label=group+' VM '+side);i+=1
 ax.axhline(1,color='gray',ls=':');ax.set_xticks(range(3),kinds);ax.set_ylabel('Concurrent / solo throughput');ax.legend(fontsize=8);save(fig,'figure-4-4','그림 4-4. 같은 블록의 단독 실행 대비 동시 실행 처리량 유지율. 연산·전송 처리량의 단위는 다르므로 합산하지 않았다. F/P 자원 제어 정책의 차이는 본문에 명시한다.',['E4-summary','E4-paired-ratios'])
r=get('E3-memory-observations')
if r:
 cells=sorted(set(x['cell'] for x in r if 'single-b00' in x['cell']));fig,axes=plt.subplots(1,len(cells),figsize=(8,3.4),squeeze=False)
 for ax,cell in zip(axes[0],cells):
  v=[x for x in r if x['cell']==cell and 'total' in x];ax.plot([x['seq'] for x in v],[x['total']/2**20 for x in v],'k--',label='Guest total');ax.plot([x['seq'] for x in v],[(x['total']-x['free'])/2**20 for x in v],'ko-',mfc='white',label='Guest accounted used');ax.set_title(cell.split('-')[-1]+' MiB quota');ax.set_xlabel('Recorded allocation step');ax.set_ylabel('MiB')
  z=[x for x in v if 'nvml_own_worker_mib' in x];ax.plot([x['seq'] for x in z],[x['nvml_own_worker_mib'] for x in z],'k:',label='NVML own Worker')
  z=[x for x in v if 'hami_vgpu_memory_used_bytes' in x];ax.plot([x['seq'] for x in z],[x['hami_vgpu_memory_used_bytes']/2**20 for x in z],'k^',ms=3,label='HAMi exported used')
 axes[0,0].legend(fontsize=7,loc='lower center',bbox_to_anchor=(1.05,1.12),ncol=2);fig.subplots_adjust(wspace=.3);save(fig,'figure-4-5','그림 4-5. 두 한도에서 첫 독립 블록의 실제 할당 단계별 Guest 총량·계상 사용량, HAMi exporter 관측과 PID–Pod UID가 확인된 Worker의 NVML 사용량. 논리적 계상량과 물리 사용량 및 비동기 exporter 관측을 구별한다. 모든 반복의 HAMi·NVML·검산 원자료는 대응 CSV/JSON에 제공한다.',['E3-memory-observations','E3-cells'])
# Predetermined first paired block in each quota direction; all repeats remain CSV.
r=get('E3-memory-observations');paircells=sorted(set(x['cell'] for x in r if 'pair-b00' in x['cell']))
if paircells:
 fig,axes=plt.subplots(2,len(paircells),figsize=(9,6),squeeze=False)
 for j,cell in enumerate(paircells):
  v=sorted([x for x in r if x['cell']==cell],key=lambda x:x['host_ns']);origin=min(x['host_ns'] for x in v)
  for participant,style in [('pressure-A','k-'),('protected-B','k--')]:
   z=[x for x in v if x['participant']==participant];axes[0,j].plot([(x['host_ns']-origin)/1e9 for x in z],[x['guest_accounted_used_bytes']/2**20 for x in z],style,label=participant+' Guest accounted')
  z=[x for x in v if 'nvml_device_mib' in x];axes[0,j].plot([(x['host_ns']-origin)/1e9 for x in z],[x['nvml_device_mib'] for x in z],':',color='gray',label='NVML whole GPU')
  z=[x for x in v if x['participant']=='protected-B' and x['label']=='concurrent_check'];axes[1,j].plot([(x['host_ns']-origin)/1e9 for x in z],[x['roundtrip_ms'] for x in z],'ko-',mfc='white',ms=3,label='B check roundtrip')
  bad=[x for x in z if x['verify_rc']!=0 or x['rc']!=0]
  if bad:axes[1,j].plot([(x['host_ns']-origin)/1e9 for x in bad],[x['roundtrip_ms'] for x in bad],'kx',ms=9,label='Failed check')
  axes[0,j].set_title(cell.split('-A')[-1].replace('-B',' / B')+' MiB');axes[0,j].set_ylabel('MiB');axes[1,j].set_ylabel('B check roundtrip (ms)');axes[1,j].set_xlabel('Host monotonic elapsed (s)')
 axes[0,0].legend(fontsize=7);axes[1,0].legend(fontsize=7);save(fig,'figure-4-5-pairs','그림 4-5 보조 패널. 방향별 첫 독립 블록의 A/B Guest 계상량, 장치 전체 NVML 사용량과 B 검산 응답시간. 계상 영역이 다른 값을 동일한 제한값으로 해석하지 않는다. 검산 시각은 실제 호스트 관측값이며 0.2초는 sleep 설정일 뿐 정확한 관측 주기가 아니다.',['E3-memory-observations','E3-cells'])
r=get('E5a-event-intervals')
if r:
 cells=[next((x['cell'] for x in r if '-'+mode+'-' in x['cell']),None) for mode in ['normal','active']];fig,axes=plt.subplots(1,2,figsize=(10,4.5));names=['VMI_absent','Worker_absent','Attachments_detached_or_absent','Reclaim_authorization_record_seen','Reclaim_completion_record_seen','Channel_reclaim_acknowledged','Shared_files_empty','Recorded_GPU_PIDs_absent','All_owned_resources_stopped'];labels=['VMI absent','Worker absent','Attachment detached','Authorization record','Completion record','Reclaim acknowledged','SHM files empty','Recorded GPU PIDs absent','All resources stopped']
 for ax,cell in zip(axes,cells):
  for i,name in enumerate(names):
   v=next((x for x in r if x['cell']==cell and x['event']==name),None)
   if v:ax.plot([v['lower_s'],v['upper_s']],[i,i],'k-',lw=3);ax.plot(v['upper_s'],i,'ko',ms=3)
  ax.set_yticks(range(len(names)),labels);ax.invert_yaxis();ax.set_xlabel('Seconds after VM halt request');ax.set_title(cell or 'No result')
 fig.tight_layout();save(fig,'figure-4-6','그림 4-6. 정상 종료·작업 중 종료의 첫 관측 사례. 선분은 연속 폴링 사이 사건 발생 가능 구간이며 단일 호스트 단조 시계를 사용했다. 겹친 구간으로 사건의 엄격한 선후관계를 주장하지 않는다.',['E5a-event-intervals','E5a-cells'])
(F/'captions.json').write_text(json.dumps(captions,ensure_ascii=False,indent=2));print('Generated',len(captions),'measured-data figures')
