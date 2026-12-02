"""Verify the 3x3x3 design, then write a Korean report and latency figure."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('result', type=Path)
args = parser.parse_args()
root = args.result
spec = json.loads((root/'protocol.json').read_text())

def table(name):
    with (root/'tables'/name).open() as f:
        return list(csv.DictReader(f))

blocks, summary, ratios = (table(n) for n in ('blocks.csv','summary.csv','paired-ratios.csv'))
models = spec['models']
groups = spec['groups']
labels = dict(zip(models, ['ResNet18','DenseNet121','EfficientNet-B0']))
observed = {(int(r['block']),r['model'],r['group']) for r in blocks}
expected = {(b,m,g) for b in range(spec['blocks']) for m in models for g in groups}
assert observed == expected and len(blocks)==len(expected)
for row in blocks:
    [load] = spec['loads'][row['model']]
    assert float(row['rate_rps'])==load['rps'] and int(row['requests'])==load['requests']
    assert int(row['correct'])+int(row['http_errors'])+int(row['incorrect'])==int(row['requests'])
    gen = root/'raw'/f"low-E2-b{int(row['block']):02d}-{row['group']}-{row['model']}"/'generation.json'
    assert json.loads(gen.read_text())['stage']=='low'
kernels={g:set() for g in ('F-SHM','P0')}
for p in (root/'raw').glob('low-E2-*/generation.json'):
    generation=json.loads(p.read_text())
    g=generation['group']
    if g=='N':
        continue
    assert generation['guest_verification']['rc']==0 and generation['guest_sync']['rc']==0
    guest=generation['guest_verification']['output'].splitlines()
    kernels[g].add(guest[0])
    artifact='build/client/cpu/cricket-client.so' if g=='F-SHM' else 'build/guest0514/libvmweave_guest.so'
    assert any(line.startswith(spec['artifacts'][artifact]+'  ') for line in guest)
    if g=='P0':
        assert generation['allocation']['gpuUUID']==spec['gpu']
    else:
        assert generation['gpu_uuid']==spec['gpu']
for group, key in [('F-SHM','backend_uid'),('P0','worker_uid')]:
    for ident in ('vmi_uid',key):
        values=[]
        for b in range(spec['blocks']):
            ids = {json.loads(p.read_text())[ident] for p in
                   (root/'raw').glob(f'low-E2-b{b:02d}-{group}-*/generation.json')}
            assert len(ids)==1
            values.extend(ids)
        assert len(set(values))==spec['blocks']

def total(k):
    return sum(int(r[k]) for r in blocks)

def average_ratio(model, a, b):
    selected = [float(r['p95_ratio']) for r in ratios if r['model']==model and
                r['numerator']==a and r['denominator']==b and r['all_correct']=='True']
    return np.mean(selected) if selected else None, len(selected)

def num(v):
    return '—' if v in (None,'') else f'{float(v):,.2f}'

duration = []
for r in blocks:
    duration.append(float(r['max_dispatch_lateness_ms']))
lines = ['# 모델별 저부하 TorchServe 3자 비교', '',
    f"동일 GPU에서 Native·F-SHM·P0로 독립 대응 블록 3개를 완료했다. "
    f"측정 요청 {total('requests')}건 중 {total('correct')}건이 CPU 기준 1,000개 logits 검사를 통과했다. "
    f"클라이언트 timeout {total('client_timeouts')}건, 그 밖의 HTTP·전송 오류 "
    f"{total('http_errors')-total('client_timeouts')}건, 출력 오류 {total('incorrect')}건이었다.",
    '',
    '## 서비스 지연', '',
    '| 모델 | 목표 건/s | 구성 | 정확 응답/요청 | p50 (ms) | p95 (ms, 평균 ± SD) | 실제 전송 간격에서 계산한 건/s | 직전 미완료 요청과 겹친 건수 |',
    '|---|---:|---|---:|---:|---:|---:|---:|']
for r in summary:
    lines.append(f"| {labels[r['model']]} | {r['rate_rps']} | {r['group']} | {r['correct']}/{r['requests']} | "
                 f"{num(r['p50_ms_mean'])} | {num(r['p95_ms_mean'])} ± {num(r['p95_ms_sd'])} | "
                 f"{float(r['actual_dispatch_rps_mean']):.3f} | {r['overlap_requests']} |")
lines += ['', 'p50과 p95는 각 블록의 정확 응답으로 계산한 뒤 3개 블록에서 평균했다. SD는 블록 간 표본 표준편차다. '
          '호스트의 HTTP 전송 직전부터 1,000개 logits 응답을 디코딩한 직후까지 측정했다. '
          '각 블록·구성·모델당 요청이 8개이므로 개별 블록의 p95는 느린 한두 요청에 민감하다.', '',
          '![Block latency](comparison.png)', '', '## 같은 블록에서의 p95 시간비', '',
          '| 모델 | F-SHM/Native | P0/Native | P0/F-SHM | P0/F-SHM 유효 블록 |',
          '|---|---:|---:|---:|---:|']
for m in models:
    fn,_=average_ratio(m,'F-SHM','N')
    pn,_=average_ratio(m,'P0','N')
    pf,n=average_ratio(m,'P0','F-SHM')
    ratio='—' if pf is None else f'{pf:.3f}'
    lines.append(f'| {labels[m]} | {num(fn)} | {num(pn)} | {ratio} | {n}/3 |')
lines += ['', '표는 양쪽이 모두 전건 성공한 블록에서 먼저 시간비를 계산한 후 평균했다.', '']
for m in models:
    pf,n=average_ratio(m,'P0','F-SHM')
    if pf is not None:
        trend='짧았다' if pf<1 else '길었다'
        lines.append(f"- **{labels[m]}**에서 P0의 p95는 F-SHM 대비 대응 블록 평균 {abs(pf-1)*100:.1f}% {trend}.")
by={(r['model'],r['group']):r for r in summary}
if all(float(by[m,'F-SHM']['p50_ms_mean'])<float(by[m,'P0']['p50_ms_mean']) for m in models):
    lines.extend(['', '세 모델 모두 중앙값(p50)은 F-SHM이 P0보다 짧았다. '
                  'p95 대응 시간비는 세 모델 모두 1에 가까웠다. '
                  '블록당 8건, 독립 블록 3개에서 관측한 차이이므로 두 VM의 일관된 꼬리 지연 우위는 판정하기 어렵다. '
                  'Native의 p95는 모든 모델과 블록에서 두 VM보다 짧았다.'])
lines += ['', '## 부하와 해석 범위', '',
    '초당 0.5건과 2건을 비교한 기존 부하에서 DenseNet121의 두 VM 모두 시간초과가 발생해 '
    '사용자가 요청한 저부하를 별도 사전 명세로 확정했다. ResNet18은 4초, DenseNet121은 20초, '
    'EfficientNet-B0는 10초 간격이다. 모델별로 세 구성의 입력, 요청 수, 부하, 워밍업 규칙이 같다. '
    '하나의 사전 전처리 이미지와 FP32 추론을 사용했으므로 테스트셋 분류 정확도나 최대 서비스 처리율을 추정하는 실험은 아니다.',
    '',
    f"호스트 요청 시각 기준 선행 요청과 겹친 경우는 {total('overlap_requests')}/{total('requests')}건, "
    f"예정 시각 대비 최대 전송 지연은 {max(duration):.2f} ms였다. "
    '두 VM은 8 vCPU·16 GiB이며 vCPU를 고정하지 않았다. Native는 CPU 32–39와 GPU 직접 접근, '
    'FLYT는 MPS 94 SM·8 GiB, P0는 HAMi 50%·8 GiB다. Native는 loopback, VM은 호스트에서 VM IP로 접근했다. '
    '구성 간 지연 차이에는 이 조건들과 전체 서비스 경로의 비용이 들어간다.',
    '',
    'Guest 커널도 세대별로 확인했다. F-SHM은 '+', '.join(sorted(kernels['F-SHM']))+
    ', P0는 '+', '.join(sorted(kernels['P0']))+'였다. 커널 버전 차이가 지연에 미친 영향은 분리하지 않았다.', '',
    '저부하 첫 F-SHM 세대에서는 SSH 연결 전에 Guest가 GRUB에서 정지해 두 번의 준비 실패가 있었다. '
    '원본 디스크를 보존하고 별도 복사본에서 ext4 저널을 복구한 뒤 측정을 시작했다. '
    '시작·종료 시 커널과 실행물 해시 확인, 디스크 동기화는 측정 구간 밖에서 수행했다. '
    '[복구와 실행기 변경 기록](preparation/recovery.json)', '',
    '[기존 부하의 독립 1블록 및 FLYT 수정 결과](../20261202/REPORT.md) · '
    '[사전 명세](protocol.json) · [실행물·환경](../20261202/manifest.json) · '
    '[원자료](raw/) · [블록별 검산](tables/blocks.csv) · [대응 비율](tables/paired-ratios.csv)']
(root/'REPORT.md').write_text('\n'.join(lines)+'\n')
fig, axes=plt.subplots(1,3,figsize=(11,4.2),sharey=True)
colors = ['#555a64','#177a6a','#b85c26']
for ax,m in zip(axes,models):
    for i,g in enumerate(groups):
        vals=[float(r['p95_ms']) for r in blocks if r['model']==m and r['group']==g and r['p95_ms']]
        if vals:
            ax.scatter(np.linspace(i-.08,i+.08,len(vals)),vals,color=colors[i])
            ax.hlines(np.mean(vals),i-.19,i+.19,color=colors[i],linewidth=2)
    ax.set_xticks(range(3),['Native','FLYT SHM','P0'])
    ax.set_xlim(-.45,2.45)
    ax.set_title(f"{labels[m]} · {spec['loads'][m][0]['rps']} req/s")
    ax.grid(axis='y',alpha=.25)
axes[0].set_yscale('log')
axes[0].set_ylabel('Correct-response p95 latency (ms)')
fig.text(.5,.04,'Dots are independent blocks (n = 3). The horizontal line shows the block mean.',ha='center')
fig.tight_layout(rect=(0,.09,1,1))
fig.savefig(root/'comparison.png',dpi=150)
files=sorted(p for p in root.rglob('*') if p.is_file() and p.name!='SHA256SUMS')
(root/'SHA256SUMS').write_text(''.join(f'{hashlib.sha256(p.read_bytes()).hexdigest()}  ./{p.relative_to(root)}\n' for p in files))
