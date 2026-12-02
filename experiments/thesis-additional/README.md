# 석사학위논문 실험 결과 — E1–E5, 호출·배치·전송, 내부 계측

2026-11-30~12-02에 gpu-4의 GPU 3에서 수행한 세 캠페인의 결과와 해석을 모았다.
[전체 결과 요약](REPORT.md)을 먼저 읽고, 수치 인용에는 각 캠페인의 원표·명세·체크섬을 함께 사용한다.

| 캠페인 | 완료 범위 | 결과와 재현 |
|---|---|---|
| 11-30~12-01 E1–E5 | 응용, VGG11 서비스, 메모리 한도, 간섭, 회수, typed 배치 | [보고서](results/20261130-gpu1-v1/REPORT.md) · [공개 범위](results/20261130-gpu1-v1/README.md) |
| 12-01 A/B/C | 호출 왕복·동일 커널 배치·크기별 전송 440셀, 기존 E4 실행기 40셀 | [결과·해석](results/20261201-call-transfer-gpu3-v1/RESULTS.md) · [공개·재현 안내](results/20261201-call-transfer-gpu3-v1/README.md) |
| 12-02 내부 계측 | 64 MiB H2D/D2H, F-SHM/P0/bulk × 계측 OFF/ON, 예비36·본120셀 | [결과·해석](results/20261202-transfer-stage-gpu3-v1/RESULTS.md) · [공개·재현 안내](results/20261202-transfer-stage-gpu3-v1/README.md) |

12-01 보고서의 내부 구간 **미측정**은 당시 상태를 보존한 기록이다.
12-02 후속 계측으로 Guest–Broker 소프트웨어 구간과 Worker CUDA API 구간을 측정했다.
물리 링크만의 전송 시간과 GPU DMA만의 시간, SHM·IPC·대기의 개별 기여는 여전히 분리하지 않았다.
기존 결과와 후속 결과를 합쳐 평균하지 않는다.

## 저장소 자료만으로 검산

저장소 루트에서 실행한다. 의존성 설치 후에는 GPU·VM·클러스터·원래 노드의 자료 없이 분석할 수 있다.
검증기는 임시 복사본에서 실행하며 공개된 원자료와 결과를 덮어쓰지 않는다.

```bash
python3 -m venv /tmp/thesis-analysis-venv
/tmp/thesis-analysis-venv/bin/pip install -r experiments/thesis-additional/results/20261201-call-transfer-gpu3-v1/requirements-analysis.txt
python3 experiments/thesis-additional/runner/verify_complete_publication.py \
  --python /tmp/thesis-analysis-venv/bin/python \
  --output /tmp/thesis-publication-verification.json
```

[공개 검증 기록](publication/verification-20261202.json)은 세 캠페인의 파일 무결성, 원자료 계산,
CSV·PNG·SVG 재생성 비교를 담는다. 기존 E1–E5의 전체 tensor 재검산이나 GPU 실험 재실행을 뜻하지 않는다.
새 캠페인의 ELF·CUDA 바이너리는 Git에서 제외하고 해시·출처·로컬 압축본 위치를 manifest에 남겼다.
각 원본 파일의 포함/제외 사유와 원본 해시를 확인할 수 있다. 비밀번호·private key·VM 디스크는 공개하지 않는다.

실제 GPU 재실행에는 해당 실행물·VM/PVC·GPU 사용권과 환경 재구성이 필요하다.
캠페인별 GPU 실행 명령과 이 저장소의 오프라인 분석 명령은 별도다.
