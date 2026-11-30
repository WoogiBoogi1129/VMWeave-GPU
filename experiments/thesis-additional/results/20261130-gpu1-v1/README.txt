석사학위논문 추가 실험 — 현재 노드 독립 캠페인
논문 가제: 쿠버네티스 환경에서의 GPU 지원 가상머신 서비스의 설계 및 구현
시스템 본문 명칭: 제안 시스템

진행 상태는 STATUS.json을 우선 확인한다. 디렉터리가 존재한다는 사실은 전체 실험 완료를 뜻하지 않는다.
현재 노드: gpu-4. 전용 사용을 승인받은 장치는 GPU 3, UUID GPU-1b4de6a0-88ae-4004-98b9-035906a2473f.
디렉터리 이름의 gpu1은 처음 생성 당시 이름이다. GPU 1은 HAMi 제외 목록에 있어 사용자 승인으로 GPU 3으로 전환했다. GPU 1의 준비 기록은 보존하되 GPU 3 본 통계에 포함하지 않는다.
namespace: vmweave-test-a. 기존 operator가 관리하는 namespace 안에서 thesis-1130-* 자원과 별도 소유 표식을 사용했다. 기존 VM/Pod/GPU 0·2·4 작업과 전역 클러스터 설정은 보존한다.

읽는 순서
1. STATUS.json: 완료·미완료·실패·재개 지점.
2. environment.json, artifacts.json: 현재 환경과 실행물/소스/입력/가중치 해시. release 레코드의 과거 배포 UID와 현 노드 관측을 구별한다.
3. protocol.json 및 artifacts/protocol-*.json: 본 측정 전에 동결된 범위, 수정 이력, 독립 반복 단위.
4. analysis/main/: 본 측정의 블록별 값, 요약, 검산/실패 및 원자료 대응. pilot*, qualification은 본 통계와 분리한다.
5. tables/, figures/, thesis_handoff/: 제4장 표·그림·국문 결과와 주장-근거-한계 대응.
6. raw/: 실행 명령, 반환 코드, 변환하지 않은 로그, GPU 출력, 관측 시계열. output-*.bin.gz는 검산 후 원본 SHA256을 왕복 검증한 무손실 압축본이다. 해당 폴더 compression-manifest.json을 확인한다.

비교군
N: 같은 물리 GPU 호스트의 Native. VM passthrough가 아니다.
F-SHM: 실제 KubeVirt VM과 FLYT 서버의 ivshmem 데이터 경로. 호출 제어는 TCP RPC를 함께 사용한다. FLYT/MPS quota를 사용하며 HAMi를 추가 적용하지 않는다.
P0: 제안 시스템 Guest API → Broker → SHM → Worker → CUDA, HAMi Device Plugin 및 실제 주입된 HAMi-core 사용. 커널 배치 OFF.
P1: 같은 실행물에서 typed 기본 스트림 배치만 ON. PACKED/Rodinia/PyTorch 성능을 배치 효과로 해석하지 않는다.

재현과 전달
분석·그림 재생성은 Python 가상환경에 scripts/analysis-requirements.txt를 설치한 후 ANALYSIS_PYTHON=/경로/venv/bin/python bash scripts/reproduce_analysis.sh를 사용한다. 분석만 수행하며 GPU 또는 Kubernetes 자원을 생성하지 않는다.
GPU 재실행에는 현재 노드에서 발견한 이미지/사용자 라이브러리/VM 기반 이미지가 필요하다. 로컬 태그가 다른 PC에도 있다고 가정하지 않는다. artifacts.json의 digest, 출처와 재구축 한계를 먼저 확인한다.
실행 스크립트의 당시 절대 경로는 원래 명령의 증거다. 다른 노드에서는 prepare_vm.py와 런타임/이미지 경로, 허용된 GPU UUID, namespace를 새 환경의 실제 값으로 구성해야 한다. 이전 PC의 kubeconfig나 SSH 별칭은 사용하지 않는다.
개인키는 이 디렉터리 밖의 제한된 별도 경로에 있다. 결과 묶음에 개인키·토큰·전체 kubeconfig를 포함하지 않는다. 큰 VM/컨테이너 이미지와 모델 가중치는 자동으로 묶지 않는다.
원본 저장소에는 push/PR/병합을 수행하지 않는다. 결과는 이 노드에만 저장한다.

최종 인계: 동결된 측정·검산·표/그림·국문 초안·소유 자원 정리가 완료되었다. 이 압축본의 STATUS.json은 포장 시점 기록이며, 압축 해제 후 무결성 및 분석 재실행의 최종 판정은 두 압축파일 옆 verification.json과 delivery-status.json을 함께 확인한다. 두 묶음을 같은 디렉터리에 풀고 캠페인 루트에서 sha256sum -c checksums.sha256로 검증한다. archives.sha256은 압축파일 자체를 검증한다. 분석 의존성은 별도 Python 환경에 설치하며, GPU 재실행용 이미지·가중치·VM 디스크는 포함하지 않는다.
