# GPU 3 측정 재실행

이 실행기는 gpu-4의 기존 실험 PVC, 인증이 설정된 kubectl, 배정된 GPU 3, 이전 E2의 FLYT 실행물·MAR·CPU 기준값을 사용한다. 클러스터 객체를 새 노드에 이식할 때는 GPU UUID, 노드, 디스크, 이미지와 CPU 기준값의 SHA-256을 먼저 확인한다.

실행 디렉터리에는 이전 `20261202-bn-optimized` 캠페인의 `scripts`, `low-protocol.json`, 동일한 FLYT build 및 model-store를 준비한다. 기존 측정 디렉터리는 새 실행 디렉터리와 분리한다. 이전 캠페인의 공개 실행기 변경은 `experiments/batchnorm-threeway/runner/optimized/`에 있다. 이 디렉터리의 스크립트를 새 캠페인 `scripts/`에 복사하고 `release-runner.patch`를 적용한다. 상위의 `protocol.json`을 캠페인 루트의 `release-protocol.json`으로 복사한다.

```bash
patch -p1 < /path/to/runner/release-runner.patch
python3 -u scripts/release_campaign.py
```

측정 전제는 실험 VM이 세션 Worker와 Broker를 시작할 수 있고, Broker의 배치·bulk가 모두 켜져 있으며, `build/release/libvmweave_guest.so`가 프로토콜의 릴리스 해시와 같다는 것이다. 이 실행에서 사용한 바인딩 변경은 `rebind_lab.py`에 있다. 이미 교체된 바인딩에는 재실행할 필요가 없다. 각 VM 세대의 명령, 상태, 로그, HTTP 응답은 캠페인의 `raw/`에 기록한다.

기본 상태 조회의 병목 진단은 릴리스 v0.5.14 Broker의 개별 일반 응답 직후 기록한 Guest 단조 시계 구간이다. `profile.bin.gz`에는 little endian `<QQIIQ` (시작 ns, 종료 ns, API, 반환 코드, 요청 데이터 길이)가 순서대로 들어 있다. 진단용 Broker를 정상 측정과 운영 VM에 설치하지 않는다.
