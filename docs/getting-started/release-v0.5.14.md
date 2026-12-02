# VMWeave v0.5.14 BatchNorm2d 추론

이 릴리스는 FP32 packed NCHW에서 cuDNN spatial BatchNorm 추론을 지원한다.
런타임 Guest와 Worker를 같은 릴리스로 설치한다. Worker가 cuDNN 객체와 GPU
메모리를 소유하며, 저장된 채널 평균·분산과 학습된 scale·bias로 추론을 수행한다.
[세 모델 검산 결과](../../experiments/batchnorm-inference/results/20261202/REPORT.md)에
기존 Native 결과와의 비교가 있다.

Operator chart 버전은 0.5.14다. 공개 릴리스의 SHA256SUMS를 검증한 다음
images.json의 digest로 Operator, Guest, Worker를 지정한다. Kubernetes를
구동하는 Guest의 Device Plugin 패키지는 0.1.5이며, 그 chart의 librarySHA256은
실제로 설치한 새 Guest 라이브러리의 SHA-256을 사용한다.

중앙 Helm의 기존 values를 보존하고 Operator 이미지 digest를 갱신한다.
실행 중인 VM은 유휴 여부를 확인하고 Guest 패키지와 기존 설정을 백업한다.
기존 Profile·Request를 복제해 Worker digest를 갱신한 후 정상 종료 상태에서
Channel을 교체한다. 기동 후 Broker가 보고한 라이브러리 해시와 예약 자원,
Device Plugin의 allocatable, 실제 GPU 계산 결과를 확인한다.

롤백 시 중앙 및 Guest Helm의 이전 revision, 이전 Guest 패키지와
이전 Profile·Request로 복원한다. BatchNorm 추론 검증 범위는 legacy cuDNN,
FP32 평가 모드이며 학습·역전파와 혼합정밀도는 별도 범위다.

공개 이미지·chart의 [digest 목록](../../deploy/releases/v0.5.14.json)과
[운영 VM 적용 결과 및 롤백 대상](../../deploy/releases/evidence/v0.5.14/README.md)을 함께 확인한다.
