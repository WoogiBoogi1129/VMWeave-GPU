# 증거 색인

각 묶음의 README와 manifest가 실제 실행 조건의 기준입니다. 데이터·화면·실패 기록을 삭제하거나 덮어쓰지 않습니다.

| 결과 묶음 | 내용 |
|---|---|
| [2026-12-02 BatchNorm 복구·TorchServe 3자 비교](../../experiments/batchnorm-threeway/README.md) | FLYT 추론 RPC 수정, Native·F-SHM·P0 출력 검산과 지연 |
| [2026-12-02 석사 전체 결과·후속 계측](../../experiments/thesis-additional/REPORT.md) | E1–E5, 호출·배치·전송 A/B/C, 64 MiB Guest–Broker·Worker 계측. 원자료·수정 B 제외 기록·독립 검산·오프라인 재현 |
| [2026-11-30~12-01 석사 추가 실험](../../experiments/thesis-additional/README.md) | E1–E5 전체 결과·국문 해석·독립 블록·실패/중단·재현 입력. VGG11 4,800건 정확성 통과; F-SHM/P0 성능 차이와 한계 포함 |
| [2026-11-13 작은 CNN](../../experiments/cnn-model/README.md) | 두 Conv 블록·ReLU·MaxPool·Linear, MNIST80개 샘플, GPU80 step/1,040개 텐서·독립 검산; 기능 검사 |
| [2026-11-13 Conv2d backward](../../experiments/cnn-training/README.md) | 입력/가중치 gradient·bias·SGD·누적, GPU216 step/1,302개 텐서 |
| [2026-11-13 Conv2d forward](../../experiments/cnn-forward/README.md) | legacy forward198개 결과·기본 graph 실패·회귀·복원 |
| [2026-11-08 기본 경로 LSTM](../../experiments/rnn-default/README.md) | 후보 cuDNN RNN v8·cuBLASLt 중계, 128-step 학습·CPU 검산·체크포인트 재개·회귀; 성능 비교 아님 |
| [2026-11-06 공식 PyTorch·Device Plugin](../../experiments/device-plugin-pytorch/README.md) | 공식 이미지 GPU 연산·5-step 학습, cuBLASLt 실패·우회, 자원 회수·재사용, 실제 PNG |
| [2026-11-02~03 학습 3방식 비교](../../experiments/training-threeway/README.md) | 제한된 MLP 정식 300회, 검산·실패·중단 기록 |
| [2026-10-28~30 내부 Kubernetes](../../experiments/nested-k8s-gpu/README.md) | 비특권 GPU Pod 기능, SGEMM·복사·Rodinia; Device Plugin 미사용 |
| [AI·passthrough 비교 campaign](../../experiments/ai-passthrough/README.md) | 실행별 학습·SGEMM·Rodinia 결과와 비교 조건 |
| [다중 VM 격리·경합](../../experiments/thesis-isolation/README.md) | VRAM·성능 경합과 후속 조건별 증거 |
| [SM/core 제한](../../experiments/sm-core-limit/README.md) | 단일·동시 조건의 상한 설정과 검증 범위 |
| [HAMi DRA smoke](../../experiments/dra-smoke/README.md) | DRA 경로 검증, 일반 HAMi와 구분 |
| [2026-10-16 VRAM 계상](../../experiments/vram-accounting/README.md) | 단일 10회·동시 10쌍·PyTorch 10회+추가 2회, 4 KiB 경계·물리 한도 초과·Grafana·원본 |
| [2026-09-30 performance](../../experiments/evidence/results/2026-09-30-performance/) | 10월 1일 완료: 75세션·185구간·공유 20쌍, 중단 1쌍 보존, 원시 표본·Grafana·명령 이력 |
| [2026-09-30 Operator](../../experiments/operator/2026-09-30/) | 중앙 Go Operator·두 namespace GPU smoke; 성능 재측정 아님 |
| [2026-09-22](../../experiments/evidence/results/2026-09-22/) | 초기 VM 실행·개발 증거 |
| [2026-09-22-pytorch](../../experiments/evidence/results/2026-09-22-pytorch/) | 고정 PyTorch 학습 |
| [2026-09-24-showcase](../../experiments/evidence/results/2026-09-24-showcase/) | 후속 시연·실증 |
| [2026-09-28-campaign](../../experiments/evidence/results/2026-09-28-campaign/) | 실험 campaign 기록 |
| [2026-09-28-stage1](../../experiments/evidence/results/2026-09-28-stage1/) | 평가 1 원본 |
| [2026-09-28-stage1-terminal](../../experiments/evidence/results/2026-09-28-stage1-terminal/) | 평가 1 실제 터미널 |
| [2026-09-28-stage2](../../experiments/evidence/results/2026-09-28-stage2/) | 평가 2 최초 독립 실행 |
| [2026-09-28-stage2-static](../../experiments/evidence/results/2026-09-28-stage2-static/) | 평가 2 대표 재실행·정적 화면 |
| [2026-09-29-stage3](../../experiments/evidence/results/2026-09-29-stage3/) | 평가 3 메모리 제한 |
| [2026-09-29-overhead](../../experiments/evidence/results/2026-09-29-overhead/) | N/T/S 비교·제외·중단 기록 |

[전체 도구와 기존 증거 안내](../../experiments/evidence/README.md) · [보존 정책](artifacts.md)
