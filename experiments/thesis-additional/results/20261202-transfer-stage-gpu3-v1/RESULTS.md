# 64 MiB 전송 내부 구간 추가 계측

집계 시각: 2026-12-02T12:49:19.022343+09:00

**대상은 이전 비교에서 미측정이었던 64 MiB pageable H2D/D2H 내부 구간이다.** A·B와 전송 크기별 전체 실험은 반복하지 않았다. F-SHM/P0/bulk ON × 두 방향 × 계측 OFF/ON을 예비3블록·본10블록으로 측정했다. 본 블록 내부16회, 워밍업2초 이상이면서 최소10회다. 이전 측정값과 새 값을 합쳐 통계를 내지 않았다.

모든 아래 시간은 ms/64 MiB다. 구간 표는 각 블록 내부 평균의 블록 간 평균 ± 표본 SD이며, 오차막대는 신뢰구간이 아니다. 계측 ON/OFF 시간비만 대응 블록 중앙값으로 계산했다. 세부 값은 summary.csv, 블록 원값은 blocks.csv, 각 복사의 분해 값은 per-copy-stages.csv에 있다.

## Worker 측 직접 관측

| 방향 | 구성 | 계측 ON 전체 완료 | Worker CUDA 복사 | Worker handler 전체 | CUDA 복사 / 전체 평균 |
|---|---|---:|---:|---:|---:|
| H2D | F-SHM | 27.673 ± 2.555 | 13.109 ± 1.856 | 13.143 ± 1.855 | 47.4% |
| H2D | P0 | 198.655 ± 14.859 | 16.659 ± 2.110 | 16.820 ± 2.112 | 8.4% |
| H2D | P-bulk | 138.275 ± 8.732 | 16.217 ± 1.944 | 16.371 ± 1.947 | 11.7% |
| D2H | F-SHM | 28.424 ± 3.079 | 13.147 ± 1.788 | 13.183 ± 1.787 | 46.3% |
| D2H | P0 | 168.330 ± 22.327 | 16.258 ± 2.480 | 16.408 ± 2.486 | 9.7% |
| D2H | P-bulk | 82.874 ± 12.728 | 13.641 ± 1.279 | 13.783 ± 1.285 | 16.5% |

Worker CUDA 복사는 실제 cudaMemcpy 진입부터 반환까지다. CUDA runtime, HAMi 또는 MPS 정책의 영향과 해당 API 호출 안의 대기를 포함한다. 최종 GPU 동기화는 전체 완료 시간에 포함되며, 이 API 구간을 GPU DMA만의 순수 완료 시간으로 해석하지 않는다. 같은 호스트 monotonic clock에서 구간별 차이를 계산했다. P는16 MiB chunk4개, F는64 MiB 호출1개의 시간을 합산했다. 각 CUDA 호출이 같은 스레드의 Worker dispatch 또는 FLYT ivshmem RPC handler 안에 들어가는지 검산했다.

P 구성에서 직접 추적한 최종 cudaDeviceSynchronize의 Worker 호출 시간도 확인했다. 이 값은 전체 시간에 이미 포함되므로 분해 그래프에 다시 더하지 않는다.

H2D: P0 0.044 ± 0.002 ms, P-bulk 0.043 ± 0.005 ms.
D2H: P0 0.043 ± 0.005 ms, P-bulk 0.038 ± 0.005 ms.

![Worker](analysis/main/worker-copy.png)

## Guest–Broker 구간

| 방향 | 구성 | 요청 전 처리 | 요청 전달 | Broker 요청 준비 | native transport | Broker 응답 준비 | 응답 반환 | Guest 기타·최종 sync |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| H2D | P0 | 0.026 ± 0.002 | 89.174 ± 12.078 | 16.508 ± 3.219 | 75.718 ± 3.408 | 0.185 ± 0.020 | 1.049 ± 0.072 | 15.994 ± 0.691 |
| H2D | P-bulk | 14.134 ± 1.244 | 1.363 ± 0.129 | 31.238 ± 4.503 | 75.330 ± 4.087 | 0.128 ± 0.028 | 1.028 ± 0.084 | 15.054 ± 0.838 |
| D2H | P0 | 0.017 ± 0.003 | 0.487 ± 0.094 | 13.372 ± 4.288 | 76.261 ± 6.539 | 20.133 ± 7.822 | 55.400 ± 6.905 | 2.659 ± 1.064 |
| D2H | P-bulk | 0.020 ± 0.002 | 1.119 ± 0.113 | 0.405 ± 0.022 | 64.301 ± 10.061 | 0.113 ± 0.009 | 15.335 ± 2.277 | 1.582 ± 0.405 |

- 요청 전 처리: client broker_exchange 진입 → 복사 요청 헤더 send 진입. validation/health 검사와 bulk H2D의 memfd 채우기 등이 포함된다.
- 요청 전달: 복사 요청 헤더 send 진입 → Broker가 요청 전체를 수신한 직후. 소켓 전달, Python 버퍼링·복사와 스케줄링이 포함된다. bulk payload는 이 구간 전에 memfd에 준비된다.
- Broker 요청 준비: 요청 수신 완료 → native transport 호출 진입. envelope 구성·버퍼 준비·bulk staging 등이 포함된다.
- native transport: Broker native 호출 진입 → 반환. SHM 전송, session IPC, Worker 처리와 대기를 포함한다.
- Broker 응답 준비: native 반환 → 응답 준비 완료. 결과 변환과 상태 처리가 포함된다.
- 응답 반환: Broker 응답 준비 완료 → client broker_exchange 반환. 응답 구성·소켓 전송 또는 memfd 복사·파싱이 포함된다.
- Guest 기타·최종 sync: 전체 cudaMemcpy+최종 동기화 완료 시간에서 네 chunk의 broker_exchange 구간 합을 뺀 값이다.

이 구간들은 모두 **동일 VM의 CLOCK_MONOTONIC**으로 측정했다. 매 chunk에서 client 시작 ≤ send ≤ Broker 수신 ≤ native 시작 ≤ native 끝 ≤ 응답 준비 ≤ client 끝 순서와 구간 합의 정확한 일치를 확인했다. Guest와 호스트의 timestamp를 서로 빼지 않았다.

**요청 전달·응답 반환은 소프트웨어 처리를 포함하는 전달 구간이다. 물리 링크만의 순수 전송 시간으로 해석하지 않는다.** F-SHM에는 VMWeave Broker가 없으므로 이 표의 구간은 해당하지 않는다.

## 관측한 격차와 남은 미분리 비용

H2D: 계측 ON 전체 완료 평균은 P0 198.655 → bulk 138.275 ms였다. 요청 전 처리+요청 전달+응답 반환의 합은 90.249 → 16.525 ms로 관측됐다. 이는 측정 구간의 차이이며, 계측·스케줄링·정책 차이를 제거한 단일 원인의 인과 효과 추정치는 아니다.
D2H: 계측 ON 전체 완료 평균은 P0 168.330 → bulk 82.874 ms였다. 요청 전 처리+요청 전달+응답 반환의 합은 55.904 → 16.473 ms로 관측됐다. 이는 측정 구간의 차이이며, 계측·스케줄링·정책 차이를 제거한 단일 원인의 인과 효과 추정치는 아니다.

| 방향 | 구성 | native transport − Worker handler |
|---|---|---:|
| H2D | P0 | 58.899 ± 1.582 |
| H2D | P-bulk | 58.959 ± 2.865 |
| D2H | P0 | 59.854 ± 5.283 |
| D2H | P-bulk | 50.518 ± 9.205 |

이 잔여 시간은 대응되는 호출의 경과 시간끼리 뺀 값이다. SHM 큐 전송·session IPC·추가 복사·스케줄링 대기 등을 아직 개별 분해하지 않았으므로 원인을 하나로 단정하지 않는다. Worker handler−CUDA 복사 구간도 CSV에 별도 보존했다. F의 전체−handler 잔여에는 Guest SHM 복사·RPC 제어·최종 동기화 등이 함께 남는다.

![분해](analysis/main/stage-breakdown.png)

## 계측 영향과 유효성

| 방향 | 구성 | 계측 OFF 완료 중앙값 평균 (ms) | 계측 ON 완료 중앙값 평균 (ms) | 대응 ON/OFF 시간비 |
|---|---|---:|---:|---:|
| H2D | F-SHM | 26.145 ± 4.015 | 27.702 ± 2.554 | 1.076 ± 0.148 |
| H2D | P0 | 207.800 ± 23.355 | 198.473 ± 16.311 | 0.963 ± 0.105 |
| H2D | P-bulk | 133.236 ± 8.974 | 137.184 ± 8.635 | 1.035 ± 0.108 |
| D2H | F-SHM | 27.008 ± 4.433 | 28.359 ± 3.059 | 1.072 ± 0.181 |
| D2H | P0 | 172.060 ± 27.117 | 167.416 ± 23.516 | 0.986 ± 0.158 |
| D2H | P-bulk | 79.523 ± 11.803 | 82.751 ± 12.654 | 1.065 ± 0.249 |

ON/OFF 순서는 조건별5:5로 교대했다. 이 비율에는 계측 비용과 실행 간 변동이 함께 포함된다. 1 미만 관측만으로 계측이 성능을 개선한다고 해석하지 않는다. 내부 분해 값은 계측 ON 조건의 관측치로 제시하며, 계측 OFF의 정확한 분해라고 주장하지 않는다.

![계측 영향](analysis/main/instrumentation-overhead.png)

- 출력 전체 memcmp, 모든 CUDA 반환값, chunk 방향·바이트 합·순서, 초기화/워밍업/검사용 역복사 제외를 검사했다. bpftrace lost-event가 없음을 확인했다.
- root 권한으로 전송을 수행하는 VM A의 backend container cgroup에 해당하는 이벤트만 수집했다. bpftrace 소스, 라이브러리 경로, PID/cgroup, 원시 entry/return 기록은 trace-jobs/에 있다. 비밀번호는 파일이나 재실행 스크립트에 저장하지 않았다.
- Client 계측은 별도 LD_PRELOAD 라이브러리이며 원 CUDA shim을 교체하지 않았다. Broker는 연결 시점에 계측 함수를 선택한다. OFF는 원래 serve 함수 본문과 AST가 동일하고, ctypes 호출도 원형을 사용한다. 연결 분기 검사는 워밍업 전에 끝난다. 변경된 Broker 소스와 해시는 별도로 보존했다.
- GPU3 UUID GPU-1b4de6a0-88ae-4004-98b9-035906a2473f, 기존 두 VM backend 배치와 정책을 유지했다. P HAMi50%/8192MiB와 F MPS94SM/8192MiB, CPU 비고정 등 서로 다른 환경 요소도 유지·기록했다.
- 첫 준비에서 동일 VM 부팅 내 Broker 재시작이 보호 조건으로 거부됐다. 로그를 보존하고 새 VM 부팅으로 복구했다. 보호 조건이나 클러스터 전역 설정은 변경하지 않았다.

## 파일과 재현

- protocol.json: 확정 명세·해시
- raw/: 원자료·출력 검산·Guest 구간·모든 실행 명령
- trace-jobs/: Worker 추적 원자료와 cgroup 범위
- analysis/main/: CSV와 PNG/SVG 그래프
- analysis/independent-audit.json: 독립 계산 및 재생성 해시 검증
- environment/broker-restoration.json: 원래 Broker 복원 확인

분석만 재생성:

```bash
cd /home/ubuntu/taeuk/thesis-experiments/20261202-transfer-stage-gpu3-v1
/home/ubuntu/taeuk/thesis-experiments/20261130-gpu1-v1/build/analysis-venv/bin/python scripts/analyze_all.py main
python3 scripts/audit.py
python3 scripts/write_report.py
```

같은 노드에서 새 결과 디렉터리로 재측정하는 절차는 REPRODUCE.md에 있다. GPU3 사용권과 기존 VM/PVC/tmpfs 보존 상태가 필요하다.
