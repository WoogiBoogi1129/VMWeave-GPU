# VMWeave-GPU / FLYT 호출·배치·전송 비교

집계일: 2026-12-01T21:03:20.938440+09:00

**본 측정: A/B/C 각각 독립 대응 블록 10개.** B는 워밍업 뒤 상태를 초기화하는 수정 실행기로 예비3블록·본10블록을 별도로 재측정했다. A/C는 원래 고정 실행물을 유지했다. 최종 선택은 analysis/main-selection.json에 명시했고, 원래 B 수치는 비교 조건 위반으로 제외했다. 예비값과 경로 추적값도 본 통계에서 제외한다. 아래 ±는 독립 블록 통계의 표본 표준편차이며 신뢰구간이 아니다. 상세 원값은 `analysis/main/blocks.csv`, 대응 비율은 `paired-ratios.csv`에 있다.

## A — 단일 동기식 API 왕복

| 구성 | 블록 중앙값의 평균 ± SD (µs) | 블록 p95의 평균 ± SD (µs) |
|---|---:|---:|
| F-SHM | 414.582 ± 313.789 | 1039.414 ± 182.245 |
| P0 | 484.692 ± 67.005 | 1038.607 ± 153.187 |

`cudaGetDeviceCount`의 P0−F-SHM 차이는 **70.110 µs**, 대응 P0/F-SHM 비는 **2.599 ± 2.316**이다. 음수 차이는 P0가 더 빠름을 뜻한다.

Guest CLOCK_MONOTONIC으로 호출 직전부터 반환 직후까지 측정했다. Guest 처리, 중계, backend API handler 처리, 응답 전달이 모두 포함된다. FLYT handler는 가상 장치 수1을 반환하며 native cudaGetDeviceCount를 호출하지 않는다. VMWeave handler는 native CUDA 조회를 호출한다. 같은 가상 GPU 조회 의미와 실제 backend 왕복을 비교하지만 내부 작업량이 완전히 같지는 않다. CUDA 커널 실행 지연이나 물리 링크 지연만을 뜻하지 않는다. 초기 연결·컨텍스트·2초 이상 워밍업은 제외했다. 타이머/빈 반복 측정은 각 셀의 timer-loop.u64와 blocks.csv에 보존했다.

공통 API는 양쪽에서 매 호출 backend로 전달된다. P의 locally cached cudaGetDevice는 제외했다. P 요청 payload0B/응답4B, Guest–Broker 헤더 포함24B/20B. F RPC118 요청 인자0B/결과(status,count)8B, 관측 TCP RPC record44B/36B이며 IP/TCP 링크 헤더는 포함하지 않는다. 별도 추적에서 측정100회가 실제 요청100개임을 확인했고 본 측정에서도 exact request/API counter1000을 검사했다.

A의 대응 차이 P0−F-SHM은 70.111 ± 355.471 µs였다. P0가 더 빠른 블록은 5/10개였다. F-SHM 블록 중앙값 범위는 89.419–883.826 µs, P0는 356.224–562.139 µs로, 평균 차이만으로 일관된 우열을 주장할 수 없다. 대응 비율의 평균은 평균 지연끼리 나눈 값과 다르다. 이 변동의 원인은 현재 계측으로 확정하지 않았다.

![A](analysis/main/A-round-trip.png)

## B — 기본 스트림 연속 커널과 typed 배치

| K | F-SHM 완료 (ms) | P0 완료 (ms) | 배치 ON 완료 (ms) | P0/F-SHM | 배치 ON/P0 | 배치 ON/F-SHM |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 1.671 ± 0.434 | 1.352 ± 0.324 | 1.293 ± 0.371 | 0.887 ± 0.401 | 1.007 ± 0.443 | 0.850 ± 0.377 |
| 10 | 5.890 ± 4.381 | 8.698 ± 1.321 | 1.522 ± 0.284 | 2.931 ± 2.482 | 0.180 ± 0.045 | 0.528 ± 0.458 |
| 100 | 56.069 ± 26.218 | 68.963 ± 10.444 | 2.900 ± 0.317 | 1.827 ± 1.695 | 0.043 ± 0.011 | 0.073 ± 0.060 |
| 1000 | 503.348 ± 182.951 | 689.888 ± 37.415 | 20.351 ± 1.339 | 1.706 ± 1.141 | 0.030 ± 0.002 | 0.052 ± 0.040 |

대응 시간비 평균 기준 배치 ON이 P0보다 빨랐던 K: **10, 100, 1000**. 표준편차와 블록별 비율을 함께 보아야 하며, 이것만으로 통계적 유의성을 주장하지 않는다.

주 지표는 첫 제출 직전부터 마지막 cudaDeviceSynchronize 반환까지다. 마지막 제출까지의 보조 지표는 CSV에 별도로 제공한다. 세 군 모두 동일한 1-thread comm_sequence 연산과 두 인자를 쓰며, 워밍업의 uint32 해시와 마지막 순번을 먼저 검산한 뒤, 측정 시간 밖에서 GPU 버퍼와 CPU 상태를0으로 초기화하고 동기화한다. 측정 인자는1..20K로 세 군에서 동일하며 최종 두-word 출력도 같다. 누적 해시와 마지막 순번으로 누락·중복·순서 오류를 검사한다. analysis/B-main-matched-output-validation.json은 세 군의 동일 출력과 독립 Python 해시 재계산을 확인한다. 독립 검산에서 CPU 기대 해시를 다시 계산했다. F의 stream=0 launch와 최종 sync가 동일한 client default_stream을 사용하는 것도 backend 소스로 확인했다. 블록 안 반복은 K마다20회이고, 워밍업은 별도다.

수정 B의 P0와 배치 ON은 같은 Worker generation과 같은 comm-b-probe 실행물에서 batch 환경값만 바꾸며, 두 순서를5:5로 교대한다. F-SHM을 포함한 모든 군도 같은 comm-b-probe를 사용한다. typed launch0x2033 및 batch0x2035를 별도 추적으로 확인했다. 수정 B에서는 FLYT RPC1018 launch가 측정 논리 호출 수만큼, RPC116 sync가 반복 수만큼 전송되는 것도 별도 추적으로 확인했다. FLYT api_call_cnt는 driver launch를 포함하지 않으므로 B의 논리 launch 수로 해석하지 않는다. blocks.csv는 측정 논리 호출 수, 단건 제출 수, 워밍업 포함 배치 packet/submitted 총수와 측정 구간 wire count를 제공한다. 측정 배치 packet 수는 wire requests−최종 sync 수−health 수로도 산출한다. P는 동일 PTX를 cuModuleLoadData로, F는 같은 PTX에서 만든 cubin을 파일 loader로 읽는다. 모듈 준비는 시간 밖이다.

배치 ON이 P0보다 빠른 대응 블록 수: K=1: 7/10블록, K=10: 10/10블록, K=100: 10/10블록, K=1000: 10/10블록.

K=1에서 배치 ON이 P0보다 느렸던 블록은 3/10개이며, 대응 시간비 범위는 0.632–2.159였다.

배치 큐는 최대128개이며 자동 flush 목표는200 µs다. 최종 동기화 같은 비배치 요청도 큐를 flush한다. 이는 실시간 보장이 아니며, 자세한 추적은 제출 스레드를 지연시켜 패킷 분할 수까지 바꿀 수 있다. 실제 설정의 소스 근거는 environment/kernel-batch-policy.json에 보존했다.

| K | 블록 내 측정 논리 호출 | P0 단건 제출 | 배치 ON 측정 패킷 평균 ± SD |
|---:|---:|---:|---:|
| 1 | 20 | 20 | 20.0 ± 0.0 |
| 10 | 200 | 200 | 20.0 ± 0.0 |
| 100 | 2000 | 2000 | 25.0 ± 4.1 |
| 1000 | 20000 | 20000 | 180.9 ± 11.6 |

측정 패킷 수는 측정 구간 wire request 수에서20회 최종 동기화와 health 요청 수를 뺀 값이다. 워밍업 포함 전체 패킷·논리 제출 카운터는 CSV에 별도로 보존했다.

![B](analysis/main/B-completion-and-ratios.png)

## C — pageable 전송 크기와 bulk

| 방향 | 크기 | F-SHM (GiB/s) | P0 (GiB/s) | bulk ON (GiB/s) | bulk 실제 경로 |
|---|---:|---:|---:|---:|---|
| H2D | 4 KiB | 0.003 ± 0.001 | 0.003 ± 0.001 | 0.003 ± 0.000 | 기본 경로 |
| H2D | 64 KiB | 0.045 ± 0.013 | 0.040 ± 0.008 | 0.035 ± 0.004 | 기본 경로 |
| H2D | 1 MiB | 0.481 ± 0.116 | 0.155 ± 0.015 | 0.229 ± 0.021 | memfd |
| H2D | 16 MiB | 1.707 ± 0.081 | 0.207 ± 0.015 | 0.424 ± 0.023 | memfd |
| H2D | 64 MiB | 2.352 ± 0.173 | 0.311 ± 0.030 | 0.451 ± 0.015 | memfd |
| D2H | 4 KiB | 0.004 ± 0.003 | 0.003 ± 0.001 | 0.002 ± 0.000 | 기본 경로 |
| D2H | 64 KiB | 0.036 ± 0.008 | 0.038 ± 0.008 | 0.033 ± 0.004 | 기본 경로 |
| D2H | 1 MiB | 0.444 ± 0.064 | 0.147 ± 0.013 | 0.264 ± 0.014 | memfd |
| D2H | 16 MiB | 1.664 ± 0.098 | 0.209 ± 0.014 | 0.770 ± 0.125 | memfd |
| D2H | 64 MiB | 2.172 ± 0.240 | 0.340 ± 0.023 | 0.781 ± 0.081 | memfd |

처리량 = 성공한 payload 바이트 합 / 개별 완료 구간 시간 합 / 2³⁰. 모든 군에서 pageable malloc 버퍼 사전 할당·초기화, cudaMemcpy 후 cudaDeviceSynchronize까지 같은 경계를 사용했다. 입력은 기존 E4와 같은 반복 float 패턴이며 seed_label은 난수 시드가 아니다. 전체 데이터 검산은 측정 뒤이며 H2D 검사용 D2H는 H2D 시간에 포함하지 않는다. 방향·크기별 지연 중앙값/p95와 평균도 CSV에 있다. 각 셀32회 반복, 독립 블록10개다.

64 MiB H2D: P0 0.311 → bulk 0.451 GiB/s, F-SHM 2.352 GiB/s. F−VMWeave 처리량 차이는 2.041 → 1.901 GiB/s로 변했다. 대응 bulk/P0 완료 시간비는 0.689 ± 0.058이다.
64 MiB D2H: P0 0.340 → bulk 0.781 GiB/s, F-SHM 2.172 GiB/s. F−VMWeave 처리량 차이는 1.832 → 1.392 GiB/s로 변했다. 대응 bulk/P0 완료 시간비는 0.441 ± 0.056이다.

bulk는 ≥1 MiB에서 memfd가 실제 선택됐고, 4/64 KiB는 기본 경로였다. 배치는 OFF로 고정했다. Broker bulk capability는 모든 P군에서 켜 두고 Guest bulk 값만 바꿨으며, 별도 BULK_DIRECT 최적화는 모두 OFF였다. 64 MiB는 최대16 MiB chunk4개로 처리된다. 경로 확인 실행은 시간 집계에서 제외했다.

### 기존 E4 실행기 재측정

64 MiB pageable 조건을 원래 interference-probe 바이너리 SHA256 `9f6dcc5c82246098aed64c2f72b49389f8731dd938f8f1d81495a93236cea073`로 별도 재실행했다. 두 VM backend가 존재하고 A만 전송한다. F의 B는 lazy RPC server가 실제 생성되도록 먼저 준비 호출을 수행했다. 단일 VM 조건으로 대체하지 않았다. 원 실행기는10초 지속 반복의 전체 loop 처리량을 보고하므로 새 고정32회 실행기 수치와 합쳐 평균내지 않는다.

| 방향 | F-SHM 기존 E4 실행기 (GiB/s) | P0 기존 E4 실행기 (GiB/s) |
|---|---:|---:|
| H2D | 2.356 ± 0.143 | 0.298 ± 0.021 |
| D2H | 2.308 ± 0.104 | 0.347 ± 0.041 |

과거 F-SHM 약2.1–2.3 GiB/s, P0 약0.3–0.4 GiB/s는 역사적 관측값이며 새 표의 데이터로 사용하지 않았다.

![C](analysis/main/C-size-throughput.png)

## 경로·환경·한계

- GPU3 UUID `GPU-1b4de6a0-88ae-4004-98b9-035906a2473f`, RTX PRO6000 Blackwell Server, driver580.173.02, CUDA 사용자 라이브러리12.8. 정확한 실행물 SHA256과 이미지 식별자는 environment/manifest.json 및 각 generation 기록에 있다.
- Guest source/검토 기준5279132f254041bc287889fc1245198d8dc451de, Worker 이미지 revision d98e210efde8922364808a47fb2730a9524fd18b. 두 커밋의 runtime/shm diff는0이며 실제 Worker SHA256과 이미지 digest는 environment/worker-image-source.json에 별도 기록했다. 과거 공개c3f32463fa7fe6487978f00d68402cf40db8407c. 선택한 FLYT 호환 수정 실행물과 VMWeave guest/worker를 재사용했다. 공통 benchmark만 새로 만들었고 loader 준비 실수 수정 전 기록을 보존했다.
- VM 8vCPU/16GiB, CPU 수동 고정 없음. P HAMi8192MiB/cores50와 F MPS8192MiB/94SM은 같지 않은 자원 정책이다. F manager RUST_LOG=debug 및 기존 LOG=ERROR backend build와 P의 metric/trace OFF 설정을 기록했다. 이러한 설정과 정책 차이를 포함한 구성 비교이며, 전체 차이를 RPC 또는 공유 메모리 하나의 효과로 분해하지 않는다.
- 새 VM disk는 이 실험 소유 tmpfs에 배치했다. 기존 디스크·namespace의 다른 작업은 수정하지 않았다. tmpfs 상태는 노드 재부팅 시 사라진다.
- F manager의 SHM offset은 프로세스마다512MiB 증가하고 재사용하지 않는다. 초기 연속 실행에서 실패하여 유휴 client manager를 매 프로세스 전에 재시작했다. 실행물 변경 없이 offset0에서 연결·워밍업하고 측정했다. 기존60초 감시 주기는 유지했으며 원인은 회수 주기가 아니라 allocator의 단조 증가다.
- F의 ivshmem-memcpy-rpc-call-cnt는 총 호출 수가 아니라 각 복사의 추가 chunk 수(rpc_cnt−1)를 센다. 이 크기 범위에서는0이 정상이다. global_shm_enabled=0은 별도의 local-process SHM 플래그이며 VM 데이터 경로의 ivshmem_context_enabled는1이다. 실제 데이터 경로는 active ivshmem context, source 분기, 양방향 RPC439 trace와 전체 출력 검산으로 확인했다.
- Guest socket syscall 시간은 별도 strace에서 확보했으나 추적 비용 및 backend 응답 대기를 포함한다. Worker CUDA copy 시간과 Guest–Broker 순수 전달 시간을 개별적으로 분리한 값은 미측정이다. bpftrace는 설치돼 있으나 호스트 계측에 필요한 sudo 권한을 사용할 수 없었고, 이 실패는 environment/bpftrace-info.txt에 보존했다. 큰 격차의 세부 원인은 확정하지 않는다.

## 실패 기록과 재현

초기 P 로더 준비 실패29셀과 F offset 매핑 실패7셀은 별도 qualification 기록으로 남기고 본 결과에서 제외했다. 준비 수정 후44조건을 통과했고, 수정 B 제출 경로를 포함해29개 별도 추적조건을 확인했다. 원래 B는 시간 기준 워밍업 횟수에 따라 측정 시작 순번과 출력값이 달랐다. 각 실행의 수치 검산은 통과했지만 요청한 동일 인자·출력 비교를 만족하지 않아 원래 본 B120조건과 예비 B를 제외했다. 원자료는 보존했고 수정 B3+10블록으로 대체했다. 변경된 benchmark 해시와 명세는 B-protocol.json에 있다. 본 측정 유효성/실패 수는 analysis/main/validation.json, 독립 재계산 결과는 analysis/independent-audit.json에 있다. A/C 실행 순서는 protocol.json, 수정 B 순서는 B-protocol.json에 있다. 각 실험의 비교 쌍 선후는5:5로 균형 잡혀 있다. B는 별도 대응 블록 계열이며 A/C와 교차한 시간비를 계산하지 않는다.

분석 재생성:

```bash
cd /home/ubuntu/taeuk/thesis-experiments/20261201-call-transfer-gpu3-v1
/home/ubuntu/taeuk/thesis-experiments/20261130-gpu1-v1/build/analysis-venv/bin/python scripts/analyze.py main
python3 scripts/analyze_paths.py
python3 scripts/audit_results.py
python3 scripts/write_report.py
```

같은 노드의 보존된 VM/PVC와 private SSH key가 있고 GPU3 사용이 확보된 상태에서 새 prefix로10블록 재측정:

```bash
bash scripts/rerun.sh repeat-20261202
```

prefix는 기존 raw 경로와 겹치지 않게 지정한다. VM·backend lifecycle을 포함하므로 실행 중인 campaign과 동시에 실행하지 않는다. 원자료는 raw/, 명세는 protocol.json 및 B-protocol.json, 환경·실행물은 environment/ 및 artifacts/, 실행기는 scripts/ 및 build/comm_probe.c에 있다.
