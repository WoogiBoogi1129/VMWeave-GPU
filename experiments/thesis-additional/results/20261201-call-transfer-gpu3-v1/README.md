# 20261201-call-transfer-gpu3-v1 공개 자료

[결과와 해석](RESULTS.md) · [세 캠페인 통합 보고서](../../REPORT.md)

12-01 원보고서의 내부 구간 미측정은 당시 기록이다. [12-02 후속 계측](../20261202-transfer-stage-gpu3-v1/RESULTS.md)에서 Guest–Broker 소프트웨어 구간과 Worker CUDA API 시간을 측정했다. 물리 링크·순수 DMA 시간과 SHM/IPC/대기의 개별 기여는 여전히 분리하지 않았다.

## 공개 범위와 원본 보존

실제 실행한 원자료·실패/제외 기록·명세·환경 식별·실행/분석 소스·CSV·PNG/SVG를 포함한다.
원본의 바이트는 수정하지 않았다. 원래 README와 체크섬은 각각
[ORIGINAL-README.md](ORIGINAL-README.md), [ORIGINAL-SHA256SUMS](ORIGINAL-SHA256SUMS)로 보존했다.
원로그의 절대 경로와 로컬 전용 보관 설명은 실행 당시 기록이며, 현재 공개 범위는 이 문서와
[manifest.json](manifest.json)이 정의한다.

manifest는 모든 원본 파일의 경로·길이·SHA256과 공개 경로 또는 제외 사유를 제공한다.
ELF 실행물/라이브러리/cubin·CUDA 사용자 라이브러리·Python cache·중복 재생성 디렉터리는 제외했다.
제외한 실행물을 사용한 실제 측정의 해시 검증은 원 [독립 검산](analysis/independent-audit.json)에 보존했다.
Git 자료만으로 그 실행물을 복원하거나 GPU 재측정할 수 있다고 주장하지 않는다.
전체 로컬 압축본 위치·크기·해시는 manifest에 기록했으며 공개 다운로드 URL은 없다.
새로 포함한 개별 파일은 모두 10 MiB 미만으로, 작은 원자료를 직접 검산할 수 있도록 Git에 보존한다.

## GPU 없는 오프라인 검산

이 디렉터리에서 `sha256sum -c SHA256SUMS`로 공개 파일 전체를 확인한다.
원본 ORIGINAL-SHA256SUMS에는 제외 파일도 들어 있으므로 공개 subset에 직접 적용하지 않는다.
세 캠페인의 [통합 검증 명령](../../README.md)은 임시 복사본에서 원 실행기의 분석을 수행하며,
원자료에서 계산한 CSV·PNG·SVG의 바이트 일치와 독립 산술 검산을 확인한다.
계측 캠페인의 검증기는 원 audit의 모든 산술 검사를 재사용하되, 노드 로컬 바이너리와
원래 부모 디렉터리 검사 전에 종료하는 임시 adapter를 사용한다. 제외 바이너리는 재검증했다고 표시하지 않는다.
측정 소스와 노드용 audit 자체는 수정하지 않았다.

## 실제 GPU 재실행

RESULTS.md의 명령과 scripts/는 당시 노드 환경을 전제로 한 실행 기록이다.
GPU 사용권, 실행물 확보, VM/PVC/tmpfs 상태, SSH 준비와 환경 확인이 필요하다.
별도 새 결과 경로를 사용해야 하며 저장소 원자료 위에 측정을 다시 쓰면 안 된다.
