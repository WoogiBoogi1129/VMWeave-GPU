# 석사 추가 실험 E1–E5 — 결과와 해석

2026-11-30~12-01, gpu-4의 **GPU 3**에서 새로 수행한 캠페인이다.
동결된 범위의 측정·검산·실패 처리·자원 정리와 로컬 인계를 완료했다.
[전체 보고서](../../experiments/thesis-additional/results/20261130-gpu1-v1/REPORT.md)에 모든 실험의 절대값·대응 비율·실패·해석 한계를 제공한다.

## 비교군과 반복

| 표기 | 의미 |
|---|---|
| N | 같은 물리 GPU의 호스트 Native. VM passthrough가 아니다. |
| F-SHM | 실제 VM의 FLYT, ivshmem 데이터 경로와 TCP RPC 제어 경로. 별도 MPS 자원 제어. |
| P0 | 제안 시스템 Guest API → Broker → SHM → Worker → CUDA, HAMi 사용, 커널 호출 배치 OFF. |
| P1 | 같은 제안 시스템 실행물의 typed 기본 스트림 배치 ON. E5b에서만 비교. |

제안 시스템 기준은 v0.5.13, 소스 `5279132f254041bc287889fc1245198d8dc451de`이다.
GPU는 RTX PRO 6000 Blackwell Server, VM은 8 vCPU·16 GiB, Native는 CPU32–39에 고정했고 VM vCPU는 고정하지 않았다.
[환경·이미지·실행물·프로토콜](../../experiments/thesis-additional/results/20261130-gpu1-v1/README.md)을 함께 확인한다.

| 실험 | 완료된 본 측정 | 해석 범위 |
|---|---:|---|
| E1 Rodinia | 120/120 | 4워크로드·3군·10블록의 전체 출력 정확성과 실행시간 |
| E2 TorchServe | 60/60 부하 셀, 4,800/4,800 정확한 성공 요청 | 고정 입력 VGG11 non-BN·FP32·batch 1·단일 CUDA handler |
| E3 메모리 한도 | 20/20 | 1024/4096 MiB 단일·두VM 경계/재사용; 상대VM 검산 317회 통과 |
| E4 성능 간섭 | 90/90 실행 셀 | 군별 5VM쌍, SGEMM·H2D·D2H, A/B/AB |
| E5a 회수 | 10/10 | 정상 5세대·작업중 5세대, 후속 새 세대 10회 검산 |
| E5b typed 배치 | 80/80 | 10블록·P0/P1·K=1/10/100/1000 |

요청 수·작업 수·VM별 행 수를 독립 반복 수로 세지 않았다. 아래 ±는 독립 블록의 **표본 표준편차**다.
시간비는 블록별 대응 비율을 계산한 뒤 평균했다. 예비 표본은 본 통계에 포함하지 않았다.

## 응용 오버헤드와 배치

E1의 P0/F-SHM 시간비 평균±SD는 NW3.220±1.764, LU3.810±2.513,
SRAD5.275±1.334, SC1.759±0.084이다.
**네 워크로드 모두 평균적으로 선택 F-SHM이 P0보다 빨랐다.** 모든 개별 블록이 같은 순위라는 뜻은 아니다.
두 VM 구성 모두 Native보다 느렸으며, 이 결과로 제안 시스템의 응용 성능 우위를 주장하지 않는다.

![E1 Native 대비 시간비](../assets/evidence/thesis-20261130/figure-4-1.png)

P1/P0 시간비는 K1에서 1.047±0.073, K10에서 0.212±0.017,
K100에서 0.0416±0.0038, K1000에서 0.0293±0.0026이었다.
큰K에서 typed 배치 이득이 있지만 K1에서는 평균 이득이 없었다.
이를 PACKED·Rodinia·PyTorch 배치 효과로 확대하지 않는다.

![E5b typed 배치 시간과 패킷 비율](../assets/evidence/thesis-20261130/figure-4-2.png)

## 실제 서비스와 모델 지원

VGG11의 전송 오류와 부정확 출력은 모두 0건이었다.
0.5requests/s에서 블록별 p95 평균은 N27.74ms, F585.6ms, P0513.2ms였고,
2requests/s에서는 N24.57ms, F920.4ms, P0504.0ms였다.
P0의 평균 p95는 F보다 낮지만 Native보다 크게 높았다. 특히 2requests/s의 F 표준편차는 518.2ms로 크다.
평균 차이만으로 유의성을 확정하거나, 두 부하로 최대 서비스 용량을 주장하지 않는다.

![E2 성공 처리량과 p95](../assets/evidence/thesis-20261130/figure-4-3.png)

관리 API의 자동 GPU 탐지는 VM에서 실패했지만, custom handler의 CUDA parameter·입력·출력과 전체 logits를 검산했다.
ResNet18·DenseNet121·EfficientNetB0는 공통 서비스 평가에 포함하지 못했다.
P의 BatchNorm 경로와 F의 앞선 candidate 실패, 최종 F revision에서의 재시험 미수행을 구별한다.
[모델별 지원·측정 상태](../../experiments/thesis-additional/results/20261130-gpu1-v1/tables/table-4-4-model-support.csv)를 따른다.

## 다중 VM 간섭·메모리·회수

E4 연산의 동시/단독 처리량 유지율은 P0 VM A/B에서 약 0.769/0.795, F에서 0.537/0.537이다.
각자의 단독 성능이 분모이므로 유지율을 절대 처리량 우위로 바꿔 읽을 수 없다.
P는 HAMi cores 50, F는 94 SM 요청과 독립 MPS 서버이며 정책이 다르다.
P 전 블록을 먼저 측정한 후 F를 측정했으므로 군 간 비교에 시간 교란도 남는다.
GPU 경계 시각 중첩은 커널의 하드웨어 동시 상주를 증명하지 않는다.

![E4 같은 블록의 동시/단독 유지율](../assets/evidence/thesis-20261130/figure-4-4.png)

E3는 논리적 할당 한도와 해제·재사용 및 상대VM 검산을 확인했다.
Guest 계상량, HAMi 비동기 exporter와 NVML 물리 사용량을 구별하며,
물리적 VRAM 분할·악의적 접근 방어·실행중 quota 변경은 검증하지 않았다.

![E3 한도별 첫 블록 관측](../assets/evidence/thesis-20261130/figure-4-5.png)

![E3 방향별 첫 VM쌍과 상대VM 검산](../assets/evidence/thesis-20261130/figure-4-5-pairs.png)

E5a의 회수 완료 관측 시간은 정상 39.22±0.74초, 작업중 40.06±2.44초다.
VM·Worker·Attachment·공유 파일·회수 기록·GPU PID와 후속 새 세대 실행을 함께 확인했다.
단일 호스트 단조 시계와 폴링 불확실 구간을 사용하며 모든 장애 상황의 보장으로 확대하지 않는다.

![E5a 실제 종료·회수 관측 구간](../assets/evidence/thesis-20261130/figure-4-6.png)

## 실패·해석 한계와 자료 위치

phase1 블록 6 중단 및 E4 F 블록 2 준비 timeout에서 이미 완료된 유효 표본을 보존하고,
측정 전 실패한 준비만 새 세대로 재개했다. 그 사이의 긴 시간 간격은 한계로 남겼다.
E4 static cudart, SSH host-key 충돌, F 오프라인 RPC 의존성 문제와 후속 검증은 실패 장부에 있다.
64개 비정상 명령/모델 기록을 27개 진단 묶음으로 연결했으며, 연쇄 실패 행을 독립 실패 실험 수로 세지 않는다.

제안 시스템 런타임·Operator는 수정하지 않았다. FLYT에는 출처를 기록한 세 국소 호환성 수정을 적용했다.
원 custom PyTorch의 전체 재빌드 계보 미확보, 한GPU·고정입력, CPU/네트워크 배치 차이,
선택 RPC 로깅과 공유 호스트 배경 부하도 해석 한계다.

- [전체 보고서·절대 처리량·원자료 대응](../../experiments/thesis-additional/results/20261130-gpu1-v1/REPORT.md)
- [국문 결과 본문](../../experiments/thesis-additional/results/20261130-gpu1-v1/thesis_handoff/results-ko.txt) · [방법·한계·제 3장 수정 사항](../../experiments/thesis-additional/results/20261130-gpu1-v1/thesis_handoff/methods-and-scope.txt)
- [주장–근거 대응](../../experiments/thesis-additional/results/20261130-gpu1-v1/thesis_handoff/claims-evidence.json) · [실패 장부](../../experiments/thesis-additional/results/20261130-gpu1-v1/analysis/failure-ledger.csv)
- [재현 안내와 공개 manifest](../../experiments/thesis-additional/results/20261130-gpu1-v1/README.md) · [저장소 subset 재현 검증](../../experiments/thesis-additional/results/20261130-gpu1-v1/publication-verification.json)

저장소에는 전체 실험의 통계 재생성 입력을 포함한다. 전체 tensor 출력·실행 바이너리를 포함한 6.21GB 원자료 압축본은 gpu-4 로컬에 보존하고 해시를 공개했다.
전체 묶음의 공개 다운로드 URL은 아직 없다. Git 자료만으로 통계·표·그림은 재생성할 수 있지만,
생략한 binary 출력의 재검산이나 GPU 재실행에는 별도 자료·환경이 필요하다.
