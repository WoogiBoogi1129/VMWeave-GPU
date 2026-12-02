# 실험과 평가

실험은 주장과 원본 증거를 연결해 읽습니다. 아래의 **평가 실험 1~3**은
개발 브랜치의 Stage 1~7과 다른 분류입니다.

| 평가 | 관측 결과 | 원본·재현 |
|---|---|---|
| 1. 요청과 실행 연결 | 요청 등록→배치→GPU 실행→검산→회수 기록 | [실제 터미널 기록](../../experiments/evidence/results/2026-09-28-stage1-terminal/README.md) |
| 2. SHM 요청 왕복 | 새 대표 실행 1회, 18요청·72추적 레코드, 정수 262,144개 불일치 0 | [정적 화면과 원본](../../experiments/evidence/results/2026-09-28-stage2-static/README.md) |
| 3. 두 VM 메모리 제한 | VM 쌍 3/3 PASS, 1 GiB/4 GiB 정책과 OOM 후 재할당 | [평가 요약](memory.md) |
| N/T/S 오버헤드 | 새 경로별 5회·105구간, 8개 지연 지표 모두 S > T | [새 평가](resource-performance.md) |
| 연산 상한·공유 성능 | 단일 VM 20회·공유 20쌍 완료; 단일 25·50·75 및 공유 25 기준 위반 | [새 평가](resource-performance.md) |
| 16MiB H2D 원인 | Guest 중간 복사 제거의 계측 OFF 개선과 CPU 비용 검증 | [원인 분석](h2d-diagnosis.md) |
| VRAM 경계·계상 (2026-10-16) | 단일 10회·동시 10쌍·학습 10회+추가 2회; 초기 550 MiB, 학습 상태 물리 한도 초과 확인 | [보고서·Grafana·그래프](../../experiments/vram-accounting/README.md) |
| PyTorch 학습 재검증 (2026-10-16) | 새 VM·SSH·CUDA MLP 100 step 및 CPU 정확성 비교 PASS, 첫 loss.item() 실패 보존 | [보고서·스크린샷](../../experiments/pytorch-smoke/README.md) |
| 제한된 PyTorch 학습 | 고정 FP32 eager MLP·SGD, passthrough와 정확성 비교 | [구현·검증 보고서](../../experiments/evidence/PYTORCH_IMPLEMENTATION_2026-09-22.md) |
| VMWeave/passthrough 학습 성능 (2026-10-16~17) | 동일 GPU·FP32 MLP 80측정; VMWeave/PT 처리량 1.790–2.121%, 큰 모델 복사 제한과 공유 호스트 변경 기록 | [보고서·Grafana·그래프](../../experiments/ai-passthrough/README.md) |

[2026-11-02~03 PyTorch 학습 통신·연산 통합 비교](../../experiments/training-threeway/results/20261102/REPORT.md)는
동일 GPU의 VMWeave v0.5.5·Flyt SHM·Passthrough를 10조건 × 10블록, 정식 300회로 비교했다.
조건별 VMWeave 처리량은 Flyt의 2.34–4.24배, Passthrough의 6.9–8.8%였으며,
정확성 25건·변경 입력 전송 24건과 설정 복구를 확인했다. 제한된 합성 MLP 결과이며
두 PCIe 사건, 중단 블록 교체, 검산 환경 재구성 및 짧은 Passthrough 측정 구간을 보고서에 공개한다.

[2026-11-30~12-01 추가 실험 E1–E5](thesis-additional-20261130.md)는 같은 GPU3에서 Native·F-SHM·제안 시스템을 비교했다.
Rodinia 120셀, VGG11 서비스60셀/4,800요청, 메모리20셀, 간섭90셀, 회수10세대, typed 배치80셀을 완료했다.
응용 성능에서 P0가 불리한 결과와 모델 지원 한계·중단 이력을 함께 공개한다.

## 재현과 판정

[2026-12-02 석사 실험 전체 결과와 내부 계측](thesis-complete-20261202.md)은 E1–E5에
호출·배치·전송 A/B/C와 64 MiB 내부 구간 측정을 연결한다.
A/B/C 440셀·기존 E4 실행기40셀, 내부 계측120셀을 완료했고 수정 B의 채택·제외 사유를 공개한다.
Worker CUDA API 밖의 큰 비용을 관측했으며 SHM·IPC·대기의 개별 원인은 미확정으로 남긴다.

[2026-10-30 내부 Kubernetes 전송·애플리케이션 처리량](../../experiments/nested-k8s-gpu/results/20261030-transfer-app-throughput/REPORT.md)은
H2D/D2H의 복사 완료 지연·유효 대역폭과 Rodinia NW/SRAD의 처리량을 Guest/Pod 각 3회로 비교한다.
기존 SGEMM 결과를 함께 정리하며, 전송 경로와 실제 알고리즘 처리 구간의 측정 경계를 명시한다.
AI 모델 추론·학습 처리량이나 GPU PCIe 최대 대역폭을 뜻하지 않는다.

[2026-10-29 내부 Kubernetes SGEMM 처리량](../../experiments/nested-k8s-gpu/results/20261029-sgemm-throughput/REPORT.md)은
같은 Worker VM의 Guest 직접 실행과 Pod 실행을 행렬 크기별 3쌍으로 비교했다.
12개 실행의 검산·회수는 통과했으며, Pod 처리량의 일관된 저하는 관측하지 않았다. 통계적 동등성을 입증한 결과는 아니다.
[VMWeave·Flyt·Passthrough 기존 결과 비교](../../experiments/nested-k8s-gpu/results/20261029-performance-comparison/REPORT.md)는
워크로드·GPU quota·버전·측정 경계 차이를 구분하며, 동일 조건 4방식 순위를 주장하지 않는다.

[VM 내부 2노드 Kubernetes·GPU Pod 실험](../../experiments/nested-k8s-gpu/README.md)은
2026-10-28 별도 Operator에서 두 Node Ready와 GPU Pod 정확성·회수·운영 조건의 기능 PASS를 기록했다.
외부 재배포가 겹쳐 환경 불변과 장애 영향 분리는 확인하지 못했다.
[기존 중앙 Operator로 수행할 상세 실습](../guides/nested-k8s-lab.md)은 별도 자료이며 전체 실습은 아직 미실행이다.

[재현 절차](reproduction.md)는 오프라인 증거 검증과 GPU 재실행을 구분합니다.
실행 성공만으로 전체 실험 계획을 PASS로 바꾸지 않습니다.
실패·제외·대체·중단 기록은 해당 결과의 일부입니다.

과거 2026-09-28 실험 2의 독립 실행 3회와 9월 29일 종료된 대표 재실행 1회는
서로 다른 자료입니다. 최신 화면을 과거 실행의 촬영본처럼 설명하지 않습니다.
터미널/Grafana 정적 캡처는 수집된 로그와 시계열을 사후 조회한 화면입니다.

[전체 증거 색인](catalog.md) · [보존·인용 정책](artifacts.md)
