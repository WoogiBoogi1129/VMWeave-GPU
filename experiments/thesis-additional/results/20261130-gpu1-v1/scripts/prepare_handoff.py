"""Generate tables and Korean results only from existing main artifacts."""
import pathlib,json,csv,statistics,shutil
R=pathlib.Path(__file__).resolve().parents[1];A=R/'analysis/main';T=R/'tables';H=R/'thesis_handoff';T.mkdir(exist_ok=True);H.mkdir(exist_ok=True)
def read(name):
 p=A/(name+'.json');return json.loads(p.read_text()) if p.exists() else []
def table(name,rows):
 (T/(name+'.json')).write_text(json.dumps(rows,ensure_ascii=False,indent=2))
 if rows:
  cols=list(dict.fromkeys(k for r in rows for k in r));f=(T/(name+'.csv')).open('w',newline='');w=csv.DictWriter(f,cols);w.writeheader();w.writerows(rows);f.close()
questions=[{'section':'4.2','experiment':'E1','question':'전체 출력이 정답과 일치하는가, Native/F-SHM 대비 응용 실행시간비는 얼마인가?','table':'4-3','figure':'4-1'},{'section':'4.2','experiment':'E5b','question':'typed 기본 스트림 배치가 실제 적용되며 마지막 동기화까지 비용은 어떠한가?','figure':'4-2'},{'section':'4.3','experiment':'E2','question':'실제 사전학습 모델과 TorchServe가 정답을 유지하며 제공하는 처리량·지연은 어떠한가?','table':'4-4','figure':'4-3'},{'section':'4.4','experiment':'E4','question':'같은 GPU의 두 VM에서 단독 대비 동시 실행 성능은 어떻게 변하는가?','figure':'4-4'},{'section':'4.5','experiment':'E3','question':'논리적 할당 한도와 해제 후 재사용이 동작하며 다른 VM의 검산이 유지되는가?','table':'4-5','figure':'4-5'},{'section':'4.6','experiment':'E5a','question':'VM 정지 뒤 연결·공유 자원과 GPU 프로세스가 회수되고 다음 세대가 동작하는가?','table':'4-6','figure':'4-6'}]
table('table-4-2-evaluation-questions',questions)
env=[{'item':'node/GPU','value':'gpu-4 / GPU 3 / RTX PRO 6000 Blackwell Server / GPU-1b4de6a0-88ae-4004-98b9-035906a2473f','evidence':'environment.json'},{'item':'source','value':'5279132f254041bc287889fc1245198d8dc451de, actual v0.5.13 digest recorded','evidence':'artifacts.json'},{'item':'VM','value':'8 vCPU, 16GiB, KubeVirt/QEMU, same physical GPU host','evidence':'raw/*generation*/identity.json and resources.json'},{'item':'GPU quota','value':'single P/F 8192MiB; E3 1024/4096MiB logical limits; F/P control policies differ','evidence':'protocol.json'},{'item':'precision/runtime','value':'FP32; CUDA12.8 / cuBLAS12.8 / cuDNN9.8 / custom torch2.11.0+flyt.cu128; exact files/digests retained','evidence':'artifacts.json and live-runtime-mappings'},{'item':'Native affinity','value':'CPU32-39; VM vCPU placement not pinned','evidence':'protocol.json'}];table('table-4-1-environment',env)
e1=read('E1-summary');ratios=read('E1-ratio-summary');blocks=read('E1-blocks');rows=[]
for x in e1:
 y=dict(x);y['n_valid_cells']=sum(1 for a in blocks if (a['workload'],a['group'])==(x['workload'],x['group']));y['evidence']='analysis/main/E1-blocks.csv'
 for denominator in ['N','F-SHM']:
  rr=next((a for a in ratios if (a['workload'],a['numerator'],a['denominator'])==(x['workload'],x['group'],denominator)),None)
  if rr:y['paired_ratio_to_'+denominator]=rr['mean'];y['paired_ratio_sd_to_'+denominator]=rr['sd']
 rows.append(y)
table('table-4-3-benchmarks',rows)
models=json.loads((R/'analysis/model-support.json').read_text())
table('table-4-4-model-support',models);table('table-4-5-memory-quota',read('E3-cells'));table('table-4-6-reclaim',read('E5a-cells'))
claims=[{'claim':'제안 시스템의 실제 VM–SHM–GPU 경로에서 Rodinia 전체 출력 정확성을 검증했다.','evidence':'analysis/main/E1-blocks.csv 및 raw/main-E1-*/validation.json','limit':'해당 네 입력·GPU·라이브러리 구성에 한정; 일반 CUDA 완전 지원 주장이 아니다.'},{'claim':'typed 기본 스트림에서 배치 패킷과 순서 민감 검산을 함께 확인했다.','evidence':'analysis/main/E5b-blocks.csv','limit':'PACKED/Rodinia/PyTorch 배치 효과로 확대하지 않는다.'},{'claim':'실제 TorchServe의 성공 처리량·지연·오류와 전체 logits를 기록했다.','evidence':'analysis/main/E2-blocks.csv','limit':'채택 모델·고정 단일 입력·FP32 batch1에 한정; 서비스 미지원 비교군은 제외 사유를 명시한다.'},{'claim':'HAMi 논리적 할당 한도의 경계·해제·재사용과 다른 VM 검산을 관측했다.','evidence':'analysis/main/E3-cells.csv, E3-memory-observations.csv','limit':'물리 VRAM 하드웨어 분할 또는 악의적 접근 방어를 증명하지 않는다.'},{'claim':'같은 블록의 단독 대비 두 VM 동시 실행 성능을 비교했다.','evidence':'analysis/main/E4-paired-ratios.csv','limit':'실제 측정된 비교군만 해당; F/P 정책 차이와 중첩 관측 수준의 제한이 남는다.'},{'claim':'정상/작업 중 VM 종료에서 회수와 후속 새 세대 실행을 연결했다.','evidence':'analysis/main/E5a-cells.csv, E5a-event-intervals.csv','limit':'폴링 구간보다 세밀한 사건 순서와 모든 장애 유형에 대한 보장을 주장하지 않는다.'}]
# Claims are qualified by evidence availability; an empty table never counts as confirmation.
for x in claims:
 first=x['evidence'].split(',')[0].split(' 및 ')[0];p=R/first;x['evidence_available']=p.exists() and p.stat().st_size>30
 if not x['evidence_available']:x['claim']='미확보: '+x['claim']
table('table-4-7-claims-and-limits',claims);(H/'claims-evidence.json').write_text(json.dumps(claims,ensure_ascii=False,indent=2))
text=['제4장 결과 반영용 국문 초안 — 확보된 본 측정 자료에 한정','원고 파일을 직접 수정한 것이 아니며 제목·확정 목차·제5장·초록을 새로 작성하지 않았다.','']
text+=['4.2 벤치마크를 이용한 정확성과 실행 오버헤드 평가',f'E1의 유효한 측정 셀은 {len(blocks)}개이다. 정확성 실패·누락 셀은 analysis/main/E1-invalid.json 및 셀 인벤토리와 함께 확인한다. 내부 워밍업을 독립 표본으로 세지 않고 대응 블록 시간비를 계산했다.']
for w in ['nw','lu','srad','sc']:
 rr=[x for x in ratios if x['workload']==w]
 for x in rr:text.append(f"{w.upper()}: {x['numerator']}/{x['denominator']} 시간비 평균 {x['mean']:.4g}, 표본 표준편차 {x['sd']:.4g}, 독립 대응 블록 {x['n_independent_blocks']}개. 근거: analysis/main/E1-paired-ratios.csv.")
text.append('E5b는 typed 기본 스트림 진단이며, 동결한 K별 순서 민감 검산과 실제 배치 카운터를 함께 확인한다. 아래 비율은 블록마다 P1/P0를 먼저 계산한 값이다. 1보다 크면 배치 ON의 실행시간이 더 길다. Rodinia 또는 PyTorch의 배치 효과로 해석하지 않는다.')
for x in read('E5b-ratio-summary'):
 text.append(f"K={x['K']}: P1/P0 시간비 평균 {x['mean']:.4g}, 표본 표준편차 {x['sd']:.4g}, 독립 대응 블록 {x['n_independent_blocks']}개. 근거: analysis/main/E5b-paired-ratios.csv; 패킷·submitted와 개별 실행시간은 E5b-blocks.csv.")
text+=['','4.3 실제 워크로드의 실행 성능 평가','단독 forward 호환성과 TorchServe 성능은 표 4-4 및 별도 서비스 원자료로 구분한다. 지원 실패는 CPU fallback이나 모델 구조 변경으로 회피하지 않았다.','서비스는 VGG11 비-BN, FP32, batch=1, CUDA를 명시적으로 요구하는 단일 handler Worker에서 측정했다. VM의 TorchServe 관리 API는 GPU 자동 탐지 실패로 CPU 장치 메타데이터를 표시하지만 실제 모델 매개변수·입력·출력의 cuda:0와 전체 logits 검산을 별도로 확인했다. 일반 TorchServe GPU 자동 탐지 지원을 주장하지 않는다.','0.5/2 rps의 공통 부하를 사용했으며, 2 rps는 P0 예비 응답시간에 근거한 높은 부하다. 모든 비교군의 포화 용량을 탐색한 결과가 아니다. 성공 처리량의 분모는 최초 실제 요청 시작부터 최종 응답 또는 오류 완료까지의 유한 요청 구간이므로 입력률보다 조금 높을 수 있다. 지연 분위수는 각 블록의 요청 표본에서 계산하며, 아래 수치는 블록별 분위수의 평균이다. 요청을 독립 반복으로 세지 않는다.']
for x in read('E2-summary'):
 if x['metric'] in ['success_throughput_rps','latency_p95_ms']:text.append(f"{x['group']}, 입력 {x['load_rps']:g} rps: {x['metric']}의 독립 블록 평균 {x['mean']:.4g}, 표본 표준편차 {x['sd']:.4g}; 블록 {x['n_independent_blocks']}개, 요청 {x['requests']}개, 전송 오류 {x['transport_errors']}개. 근거: analysis/main/E2-blocks.csv.")
text.append('각 블록의 요청 수는 0.5 rps에서 40건, 2 rps에서 120건이다. p95/p99는 성공 요청 지연에 NumPy linear 분위수 보간을 적용했다. 특히 40건의 p99는 표본 상단의 제한된 정보에 의존하므로 안정적인 꼬리 지연 보장으로 해석하지 않는다. p99를 포함한 개별 블록값은 analysis/main/E2-blocks.csv에 제공한다.')
text+=['','4.4 다중 VM 공유 환경의 성능 간섭 평가','실행한 비교군의 VM별 단독/동시 비율은 analysis/main/E4-paired-ratios.csv를 인용한다. 측정된 연산·전송 처리량은 단위가 달라 합산하지 않는다. 호스트 수신 메시지와 동일 GPU globaltimer 경계 시각으로 관측한 작업 구간 중첩을 제공한다. 경계 사이의 호출·스케줄링 대기까지 포함하므로 하드웨어 동시 커널 실행의 증명과 구별한다.']
for x in read('E4-summary'):
 if x['metric']=='throughput_retention':text.append(f"{x['group']} {x['kind']} VM {x['side']}: 처리량 유지율 평균 {x['mean']:.4g}, 표준편차 {x['sd']:.4g}, 독립 블록 {x['n_independent_blocks']}개.")
e3=read('E3-cells');text+=['','4.5 VM 간 GPU 메모리 사용량 격리 평가',f"단일/두 VM 시험 중 원자료가 확보된 셀은 {len(e3)}개이고, 조건의 검산 규칙을 통과한 셀은 {sum(bool(x['valid']) for x in e3)}개이다. 의도된 OOM은 실행 실패와 구별한다. 실제 quota, Guest 계상값, HAMi와 NVML 관측을 표 4-5 및 analysis/main/E3-memory-observations.csv에서 대조한다. 논리적 한도의 관측을 물리적 VRAM 분할 보장으로 해석하지 않는다."]
text+=['','4.6 VM 실행 종료와 자원 회수 평가']
for x in read('E5a-summary'):text.append(f"{x['mode']}: 회수와 후속 검산을 통과한 독립 세대 {x['n_independent_generations']}개, 관측된 회수 완료 시간 평균 {x['mean_s']:.4g}초, 표준편차 {x['sd_s']:.4g}초. 실제 폴링 구간 불확실성은 E5a-event-intervals.csv에 별도 제공한다.")
text+=['','4.7 결과 종합과 한계','확인 가능한 주장과 미확보 근거는 표 4-7을 따른다. 수치 우위는 확보한 대응 블록만으로 판단하며 과거 FLYT TCP 기록이나 논문 수치를 빈 셀에 대입하지 않는다. custom PyTorch 빌드의 전체 패치/재빌드 계보가 확보되지 않은 점, Native/VM CPU 배치 및 네트워크 경로 차이, 공유 호스트의 배경 부하, 수집기 자체 비용을 명시한다.']
if (R/'analysis/background-source.json').exists():
 text.append('공유 호스트의 기존 Prometheus 기록에서 CPU 사용률·load·가용 RAM·파일시스템 여유를 수집했다(analysis/background-timeseries.csv). 이는 실험 자체와 다른 작업이 합쳐진 호스트 관측이며 배경 부하만의 인과 효과를 분리하지 않는다. 이 기록으로 표본을 제외하거나 측정 조건을 사후 변경하지 않았다.')
(H/'results-ko.txt').write_text('\n'.join(text)+'\n');print('Generated evidence-linked tables and Korean results draft')
