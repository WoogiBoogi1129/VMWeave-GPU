# v0.5.14 운영 VM 배포 검증

2026-12-02에 `gpu-4`의 중앙 Operator와 `vmweave-test-b/dp-dev-20261105`의
Guest, Worker, 내부 Kubernetes Device Plugin을 공개 패키지로 교체했다.
GPU 2의 UUID, compute 25%, 1024 MiB, 한 슬롯을 유지했고, 새 Channel과
Broker가 Ready이며 내부 노드가 `vmweave.io/gpu: 1`을 광고하는 것을 확인했다.

| 배포 항목 | 이전 | 적용 버전 |
|---|---|---|
| 중앙 Operator Helm | 0.5.13, revision 23 | 0.5.14, revision 24 |
| VM 내부 Device Plugin Helm | 0.1.4, revision 5 | 0.1.5, revision 6 |
| Profile 및 Request | dp-dev-20261105-v0513 | dp-dev-20261105-v0514 |

런타임과 Plugin의 Guest 이미지에서 패키지 체크섬, 소스 커밋 및 라이브러리
SHA-256 일치를 확인했다. Registry digest로 Operator, Worker, helper, hook 및 내부
Device Plugin을 지정했다. 중앙 Helm의 관리 namespace와 TLS 설정을 보존했다.
기존 HAMi와 DRA 설치는 이 배포의 변경 대상에서 제외했다. 실제 배포 식별자는
[런타임 릴리스 기록](../../v0.5.14.json)과 [Device Plugin 기록](../../device-plugin-v0.1.5.json)에 있다.

## 실제 VM의 출력 검산

원래 E2 실행기와 사전학습 가중치, 전처리, FP32 평가 모드를 사용했다.
입력 하나당 1,000개 logits를 같은 실행의 CPU 출력과 비교했다.
아래 세 모델의 GPU 출력 파일은 모두 기존 GPU 3 Native 출력 파일과 SHA-256까지
일치했다. GPU 2에서 수행한 운영 VM 검증은 한 모델당 단일 forward다.

| 모델 | CPU 대비 최대 절대 오차 | CPU/GPU Top-1 인덱스 |
|---|---:|---:|
| ResNet18 | 4.7684e-6 | 107 / 107 |
| DenseNet121 | 6.6757e-6 | 539 / 539 |
| EfficientNet-B0 | 2.1011e-6 | 21 / 21 |

64채널 기본 stream 및 32채널 명시적 stream의 BatchNorm2d 단독 검사는
FP64 수식 기준을 FP32로 반올림한 값과 비교해 모두 최대 절대 오차
9.5367e-7이었다. 내부 Kubernetes에서는 새 workload 이미지로 한 슬롯을 요청한
PTX 복사·커널 및 SGEMM Pod가 각각 성공했다. 테스트 namespace를 삭제하고
Broker의 ready 및 activeClient=false를 확인했다. 이번 결과는 기능 정확성 검증이다.

## 재확인과 롤백

저장소 루트에서 다음 명령을 실행하면 배포 기록의 이미지, 자원, 버전과
세 모델의 출력 해시를 이전 Native 파일로 재검산한다.

```sh
python3 deploy/releases/evidence/v0.5.14/validate.py
```

이전 Profile·Request는 보존했다. 이번 노드 배포의 Guest 백업은 VM 내부
`/home/ubuntu/bn-release-0514/guest-before.tgz`에 있다. 롤백 시 유휴 확인 후
Guest 파일을 복원하고 기존 Profile·Request를 사용하는 새 Channel로 부팅한다.
중앙 Helm revision 23, 내부 Device Plugin revision 5로 복원한 뒤 이전 Guest
라이브러리 해시와 슬롯을 확인한다. [배포 당시 검증 데이터](validation.json)
