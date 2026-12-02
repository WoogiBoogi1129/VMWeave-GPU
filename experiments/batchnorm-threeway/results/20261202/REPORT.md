# BatchNorm 추론 경로 복구와 3자 서비스 비교

수정 전 FLYT는 BatchNorm2d 입력 준비까지 진행한 뒤 Guest에서 cuDNN 심볼을 찾지 못했다. 수정 후에는 서버에서 `cudnnBatchNormalizationForwardInference` 실행 성공을 191회 기록했다. 단독 검사에서 1회, ResNet18·DenseNet121·EfficientNet-B0에서 각각 20·121·49회다. 단일 모델의 CPU 대비 최대 절대 오차는 각각 5.72×10⁻⁶, 6.20×10⁻⁶, 2.21×10⁻⁶이었다. [수정 전후 실행 로그와 해시](qualification/) · [RPC 구현 및 적용 범위](../../patches/README.md)

## 예비 측정

각 구성과 모델을 GPU 3에서 TorchServe worker 1개, batch 1로 실행했다. 워밍업을 따로 검산한 뒤 초당 0.5건에서 2개, 2건에서 4개 요청을 예약했다. **9개 모델·구성 조합의 측정 요청 54/54건**이 HTTP 200, CUDA 출력 장치, 모델명, 1,000개 logits의 CPU 기준 검사를 통과했다. 예비 측정은 독립 블록 1개로 장시간 부하에서의 지연·오류율을 확정하기에 표본이 작다. [요청 원자료](raw/) · [예비 집계 CSV](pilot-tables/summary.csv)

| 모델 | Native p95 | F-SHM p95 | P0 p95 |
|---|---:|---:|---:|
| ResNet18 | 32.1 ms | 988 ms | 1,292 ms |
| DenseNet121 | 54.9 ms | 13,588 ms | 12,700 ms |
| EfficientNet-B0 | 40.6 ms | 7,880 ms | 5,076 ms |

표는 초당 0.5건 예비 측정이다. HTTP 호출 직전부터 전체 logits 수신·JSON 파싱 완료까지의 시간이며, 큐 대기, 전송, TorchServe 처리와 추론을 포함한다. Native는 host loopback을 사용하고 VM에는 host에서 VM 인터페이스로 연결했다. Native는 GPU 직접 접근, F-SHM은 MPS 94 SM/8 GiB, P0는 HAMi 50%/8 GiB다. Native는 CPU 32–39, 각 VM은 고정하지 않은 8 vCPU를 사용했다. 구성 간 차이를 BatchNorm RPC 단독 비용으로 해석할 수 없다.

FLYT Guest의 공유 메모리 활성화와 backend의 공유 파일 매핑을 확인했다. 본 측정 첫 F-SHM 세대에서 설치된 client/server SHA-256을 다시 읽어 빌드 해시와 일치함을 확인했고, node manager의 상세 BatchNorm 추적은 꺼져 있었다. [Guest 로그](qualification/candidate-single64.txt) · [backend mmap](qualification/f-backend-mappings.txt) · [설치 해시](qualification/main-f-runtime.json)

## 본 측정 설계

기존 E2와 같은 부하에서 독립 블록 10개, 모델·구성·블록당 40+120개 요청으로 사전 확정했다. 블록 안에서 구성과 모델의 순서를 회전한다. timeout은 60초이고 부하 생성기의 동시 작업 스레드 상한은 32다. 포화 시 실제 전송 지연과 성공 건수를 함께 봐야 한다. 성공 응답 p95와 timeout을 분리하고 두 군 모두 전건 출력 검사를 통과한 대응 블록에서 p95비를 계산한다. [사전 명세](protocol.json)
