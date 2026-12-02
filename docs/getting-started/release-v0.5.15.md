# v0.5.15 장치·컨텍스트 반복 조회

Broker를 사용하는 Guest 프로세스는 장치 번호와 primary context 상태를 합쳐 여덟 번째로 조회할 때 세션 캐시 사용을 협상한다. 단일 장치와 Worker 세션의 epoch를 확인한 뒤 성공한 장치 0 조회와 활성 컨텍스트 조회를 재사용한다. 모델, CUDA 커널, 동기화 위치는 바꾸지 않는다.

| 애플리케이션 환경 변수 | 동작 |
|---|---|
| 미설정 또는 `VMWEAVE_STATE_CACHE=auto` | 반복 조회를 감지한 뒤 한 번 협상 |
| `VMWEAVE_STATE_CACHE=0` | 모든 조회를 Worker로 전달 |
| `VMWEAVE_STATE_CACHE=1` | 첫 호출에서 협상 |

실행 중인 프로세스의 설정을 바꾸려면 새 프로세스를 시작한다. 연결 종료, 장치 변경, API 오류, 50 ms 상태 확인 기한 및 자식 프로세스 격리는 기존 정책을 따른다. 배치와 bulk 복사는 각각 독립된 옵션이다.

[캐시 범위와 세션 검증](../runtime/state-cache.md)

[운영 VM 적용 결과 및 검산](../../deploy/releases/evidence/v0.5.15/README.md) · [릴리스 이미지와 Helm digest](../../deploy/releases/v0.5.15.json)

[세 모델의 TorchServe 서비스 지연과 블록별 FLYT 비교](../../experiments/batchnorm-threeway/results/v0.5.15-state-cache/REPORT.md)
