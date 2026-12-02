"""Check the matched experiment and render the optimized workload comparison."""
import argparse
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path
from statistics import mean

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

MODELS = {'resnet18':'ResNet18', 'densenet121':'DenseNet121', 'efficientnet_b0':'EfficientNet-B0'}
GROUPS = ('F-SHM','P0','Opt')

def load(path):
    return json.loads(path.read_text())

def csv_rows(path):
    with path.open(newline='') as f:
        return list(csv.DictReader(f))

def check_protocol(root,spec,rows):
    seen=set()
    generations={group:set() for group in GROUPS}
    per_block={}
    for row in rows:
        b=int(row['block'])
        m,g=row['model'],row['group']
        load_rule=spec['loads'][m][0]
        assert float(row['rate_rps'])==load_rule['rps'] and int(row['requests'])==load_rule['requests']
        seen.add((b,m,g))
        info=load(root/'raw'/f'opt-E2-b{b:02d}-{g}-{m}'/'generation.json')
        assert info['stage']=='opt' and info['guest_sync']['rc']==0
        if g=='F-SHM':
            fact=load(root/'environment'/f'F-SHM-{b}.json')
            assert fact['client']==spec['artifacts']['build/client/cpu/cricket-client.so']
            assert fact['server']==spec['artifacts']['build/server/cpu/cricket-rpc-server']
            uid=(info['vmi_uid'],info['backend_uid'])
            assert uid==(fact['vmi'],fact['backend']) and info['gpu_uuid']==spec['gpu']
        else:
            desired=str(int(g=='Opt'))
            flags=info['broker_flags']
            app=load(root/'environment'/f'{g}-{b}-app.json')
            assert app['vmi']==info['vmi_uid']
            assert app['observed']=={'VMWEAVE_BULK_COPY':desired,'VMWEAVE_KERNEL_BATCH':desired}
            for key in ('VMWEAVE_KERNEL_BATCH','VMWEAVE_BULK_COPY'):
                assert info[key]==desired and key+'='+desired in flags['live']
            assert flags['gpu']==spec['gpu'] and info['allocation']['gpuUUID']==spec['gpu']
            assert info['allocation']['compute']==50 and info['allocation']['memoryMiB']==8192
            assert any(s.startswith(spec['artifacts']['build/guest0514/libvmweave_guest.so']+'  ') for s in flags['live'])
            uid=(info['vmi_uid'],info['worker_uid'])
            assert uid==(flags['vmi'],flags['worker'])
        assert per_block.setdefault((b,g),uid)==uid
        generations[g].add(uid)
    expected={(b,m,g) for b in range(3) for m in MODELS for g in GROUPS}
    assert seen==expected and len(rows)==len(expected)
    assert all(len(ids)==3 for ids in generations.values())
    assert len(set().union(*generations.values()))==9

def route_table(root):
    out=[]
    directory=root/'qualification'
    trace=[tuple(map(int,s.split()[1:])) for s in (directory/'events.txt').read_text().splitlines()]
    for m in MODELS:
        for phase in load(directory/(m+'.json')):
            events=[(api,kind,n) for t,api,kind,n in trace if phase['begin']<=t<=phase['end']]
            counts=Counter(hex(api) for api,kind,n in events)
            assert dict(counts)==phase['counts']
            out.append(dict(model=m,phase=phase['phase'],packed=counts['0x2044'],typed_single=counts['0x2033'],
                            batch_packets=counts['0x2035'],batch_records=sum(n for api,k,n in events if api==0x2035),
                            async_copy=counts['0x2020'],bulk_h2d=sum(api==0x7ff3 and k==1 for api,k,n in events),
                            bulk_d2h=sum(api==0x7ff3 and k==2 for api,k,n in events)))
    with (root/'tables/routes.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    return out

def render(root,rows,summary,ratios,routes):
    total=lambda k: sum(int(r[k]) for r in rows)
    report=['# 두 최적화를 켠 VMWeave와 FLYT의 TorchServe 지연', '',
            f"GPU 3에서 F-SHM, VMWeave OFF/OFF(P0), VMWeave ON/ON(Opt)을 같은 블록에 배치했다. "
            f"독립 블록 3개, 27개 조건, {total('correct')}/{total('requests')}건이 요청별 1,000개 logits 검사를 통과했다. "
            f"시간초과 {total('client_timeouts')}건, 출력 검산 실패 {total('incorrect')}건, "
            f"선행 요청 완료 전에 전송한 요청 {total('overlap_requests')}건이었다.",'',
            '| 모델 | 요청 간격 | F-SHM p95 | OFF/OFF p95 | ON/ON p95 | ON/ON ÷ F-SHM | ON/ON ÷ OFF/OFF |',
            '|---|---:|---:|---:|---:|---:|---:|']
    for m,name in MODELS.items():
        by={r['group']:r for r in summary if r['model']==m}
        latencies=[f"{float(by[g]['p95_ms_mean']):,.1f} ms" for g in GROUPS]
        quotients=[]
        for denom in GROUPS[:2]:
            values=[float(r['p95_ratio']) for r in ratios if r['model']==m and r['numerator']=='Opt'
                    and r['denominator']==denom and r['all_correct']=='True']
            quotients.append(f'{mean(values):.3f} ({len(values)}/3)' if values else '— (0/3)')
        report.append('| '+' | '.join([name,f"{1/float(by['Opt']['rate_rps']):g}초",*latencies,*quotients])+' |')
    report+=['','p95는 호스트의 HTTP 요청 전송 직전부터 전체 응답을 디코딩한 직후까지의 블록별 p95를 평균한 값이다. '
             '시간비는 전건 정확한 양쪽 블록의 p95를 먼저 나누고 평균했다. 괄호 안은 유효 대응 블록 수다. '
             '블록별 요청이 8개라 p95는 가장 느린 한두 응답에 민감하다. p50과 독립 블록 간 표준편차는 요약 CSV에 있다.', '',
             '![Individual block p95 latency in milliseconds](comparison.png)', '',
             '## 옵션이 실제로 선택된 경로', '',
             '별도 진단 세대에서 동일 MAR의 핸들러를 초기화하고 같은 이미지로 워밍업 후 한 번 추론했다. '
             '아래 횟수는 모델별 한 번의 추론 구간에서 Guest Broker가 관찰한 요청이다. 원자료에는 초기화와 워밍업도 포함된다.', '',
             '| 모델 | PACKED 커널 제출 | typed 단건 | 배치 패킷 | 비동기 복사 | bulk H2D | bulk D2H |',
             '|---|---:|---:|---:|---:|---:|---:|']
    for r in routes:
        if r['phase']=='inference':
            report.append('| '+' | '.join([MODELS[r['model']],*[str(r[k]) for k in ('packed','typed_single','batch_packets','async_copy','bulk_h2d','bulk_d2h')]])+' |')
    pos=load(root/'positive/result.json')
    report+=['',f"같은 GPU에서 typed 커널 100회 연속 제출 및 1 MiB 동기식 복사로 양성 대조를 수행했다. "
             f"진단 Broker에서 배치 {pos['batch_packets']}패킷을 포착했고, 가장 큰 패킷에 커널 {pos['largest_packet']}개가 담겼다. "
             f"memfd bulk 요청은 H2D {pos['h2d_bulk']}회, D2H {pos['d2h_bulk']}회 관측됐다. "
             '양성 대조는 서비스 시간 통계에서 제외했다.', '',
             'VMWeave 0.5.14는 기본 스트림의 typed 커널 제출을 배치하고, 1 MiB 이상 동기식 복사 청크에 bulk를 적용한다. '
             '세 모델의 계측된 추론은 PACKED 제출과 비동기 복사를 사용했다. 입력 텐서 602,112바이트와 출력 logits 4,000바이트도 각각 bulk 최소 크기보다 작다. '
             'ON/ON이 이 호출을 묶거나 memfd로 보냈다는 근거가 없으므로, 관측된 p95 차이를 두 최적화의 효과로 귀속할 수 없다. '
             '실험은 FP32·batch 1·단일 입력·저부하를 사용했다. 두 VM의 GPU 자원 정책과 커널 버전도 다르다. '
             '전체 서비스 지연에 대한 해석은 이 범위에 한정한다.', '',
             '진단 계측은 시간 측정 전에 제거했다. 시간 측정 세대마다 실행 중인 Broker의 환경과 배포본 해시, '
             '모델별 시작 명령의 두 플래그와 세대별 실제 TorchServe worker 환경을 검산했다. F-SHM client/server의 설치 해시도 세대별로 대조했다. '
             '이전 Native 결과는 이번 대응 비교에 넣지 않았다.', '',
             '[확정 명세](protocol.json) · [분석 표](tables/) · [형식별 진단](qualification/) · '
             '[양성 대조](positive/) · [이전 Native 포함 비교](../20261202-low/REPORT.md)']
    (root/'REPORT.md').write_text('\n'.join(report)+'\n')
    fig,axes=plt.subplots(1,3,figsize=(10,3.8))
    for ax,(m,name) in zip(axes,MODELS.items()):
        for i,g in enumerate(GROUPS):
            data=[float(r['p95_ms']) for r in rows if r['group']==g and r['model']==m and r['p95_ms']]
            x=[i+.065*(j-1) for j in range(len(data))]
            ax.scatter(x,data,color=['#19786e','#8659aa','#bf611e'][i])
            if data: ax.hlines(mean(data),i-.18,i+.18,color='black',linewidth=1.2)
        ax.set_xticks(range(3),['FLYT','OFF/OFF','ON/ON'])
        ax.set_xlim(-.45,2.45)
        ax.set_ylim(bottom=0)
        ax.set_title(name)
        ax.grid(axis='y',alpha=.2)
    axes[0].set_ylabel('Service p95 latency (ms)')
    fig.text(.5,.03,'Dots: independent blocks (n = 3). Horizontal lines: mean block p95. Panel scales differ.',ha='center')
    fig.tight_layout(rect=(0,.08,1,1))
    fig.savefig(root/'comparison.png',dpi=150)
    plt.close(fig)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('result',type=Path)
    root=parser.parse_args().result
    rows=csv_rows(root/'tables/blocks.csv')
    check_protocol(root,load(root/'protocol.json'),rows)
    render(root,rows,csv_rows(root/'tables/summary.csv'),csv_rows(root/'tables/paired-ratios.csv'),route_table(root))
    files=sorted(p for p in root.rglob('*') if p.is_file() and p.name!='SHA256SUMS')
    (root/'SHA256SUMS').write_text(''.join(f'{hashlib.sha256(p.read_bytes()).hexdigest()}  ./{p.relative_to(root)}\n' for p in files))
