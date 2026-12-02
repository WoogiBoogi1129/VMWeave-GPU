# BatchNorm을 사용하는 분류 모델의 TorchServe 3자 비교

ResNet18·DenseNet121·EfficientNet-B0의 같은 FP32 사전학습 가중치와 전처리 입력을 GPU 3에서 Native, FLYT 공유 메모리(F-SHM), VMWeave 0.5.14 기본 구성(P0)으로 서비스했다. 2026-11-30 E2에서 서비스 측정 전에 배제됐던 세 모델을 대상으로 한다. P0의 bulk와 호출 배치는 모두 OFF다.

- [VMWeave v0.5.15 자동 상태 캐시·캐시 OFF·FLYT의 저부하 TorchServe 측정](results/v0.5.15-state-cache/REPORT.md)
- [두 최적화 ON/ON·OFF/OFF·FLYT 대응 비교와 실제 호출 경로](results/20261202-optimized/REPORT.md) · [재실행·검산](runner/optimized/README.md)
- [모델별 저부하 3블록 결과·해석](results/20261202-low/REPORT.md) · [실험 명세](results/20261202-low/protocol.json)
- [기존 E2 부하의 검산·측정 보고서](results/20261202/REPORT.md)
- [FLYT RPC 수정과 빌드 방법](patches/README.md)
- [측정 전 확정한 조건과 실행물 해시](results/20261202/protocol.json)
- [기존 E2 보고서](../thesis-additional/results/20261130-gpu1-v1/REPORT.md)

## 저장소에서 결과 검산

저장소 루트에서 Python 3와 NumPy로 실행한다. 기본 참조는 기존 E2에 보존된 모델별 CPU 출력이다.

```sh
x=experiments/batchnorm-threeway
python3 "$x/runner/analyze.py" --stage pilot --out /tmp/bn-threeway-pilot
diff -r "$x/results/20261202/pilot-tables" /tmp/bn-threeway-pilot
(cd "$x/results/20261202" && sha256sum -c SHA256SUMS)
```

저부하 측정 자료가 있는 checkout에서는 GPU 없이 같은 표와 그림을 새 경로에서 검산한다. 저장소 루트에서 실행한다.

```sh
x=experiments/batchnorm-threeway
r="$x/results/20261202-low"
t=$(mktemp -d)
cp -r "$r/raw" "$r/preparation" "$r/protocol.json" "$t/"
python3 "$x/runner/analyze.py" --stage low --raw "$t/raw" --out "$t/tables"
python3 "$x/runner/low-load/summarize.py" "$t"
diff -r "$r/tables" "$t/tables"
cmp "$r/REPORT.md" "$t/REPORT.md"
(cd "$r" && sha256sum --quiet -c SHA256SUMS)
```

## 노드에서 서비스 재실행

`runner/node/`는 실제 사용한 스크립트의 스냅샷이다. `gpu-4`의 GPU 3, 전용 VM·PVC, 이전 E2의 Python 환경과 모델 입력, 12월 1일 전송 실험의 VM 이미지·FLYT 초기 상태, 로컬 체크포인트 및 이미지가 필요하다. 실행 중인 campaign과 겹치지 않는 새 형제 디렉터리를 만들고 `scripts/`에 스냅샷을 복사한다. `build/`에 이 노드의 준비된 실행물·실험 리소스 정보를 복원하고 `raw/`를 생성한다. `runner/service-config.properties`는 `build/`에 둔다. 다른 노드는 VM·GPU·경로와 CPU affinity를 먼저 매핑해야 한다. 새 MAR를 만들면 ZIP 메타데이터 때문에 전체 archive digest가 달라질 수 있다. 입력·가중치·handler 해시를 함께 대조한다.

```sh
python3 scripts/package.py
# 기존 FLYT 실패 상태와 수정 실행물 준비 후 단일 추론 및 서버 추적
FLYT_TRACE_BATCHNORM=1 python3 scripts/qual_f.py
python3 scripts/campaign_bn.py pilot --group F-SHM --existing-f
python3 scripts/campaign_bn.py pilot --group N
python3 scripts/campaign_bn.py pilot --group P0
python3 scripts/freeze.py
python3 -u scripts/campaign_bn.py main
```

위 단일 추론은 수정 전 FLYT 서비스를 이미 기동하고 패치된 binary를 build에 준비한 상태에서 수행한다. 예비 F-SHM은 그 서버를 재사용했다. 본 측정은 블록·구성별로 서비스를 새로 시작한다. 클러스터 접근 정보는 해당 노드에서 공급한다.

본 측정 원자료가 포함된 버전에서는 아래와 같이 표와 그림을 다시 생성한다. 블록별 응답 오류도 집계에 포함한다.

```sh
x=experiments/batchnorm-threeway
r="$x/results/20261202"
python3 "$x/runner/analyze.py" --raw "$r/raw" --out /tmp/bn-threeway-main/tables
diff -r "$r/tables" /tmp/bn-threeway-main/tables
python3 "$x/runner/plot.py" /tmp/bn-threeway-main
```

## 모델별 저부하 3블록 재실행

같은 노드 실행 환경에서 아래 패치를 위 스냅샷에 적용한다. 부하를 바꾼 뒤에는 새 stage 이름 `low`로 기록한다. 독립 블록 생성·워밍업·HTTP 전송·출력 검사는 같은 실행기를 사용한다.

```sh
# x는 저장소의 experiments/batchnorm-threeway 절대 경로, 현재 위치는 준비된 campaign 디렉터리
patch -p1 < "$x/runner/low-load/runner.patch"
cp "$x/runner/low-load/low_campaign.py" scripts/
cp "$x/results/20261202-low/protocol.json" low-protocol.json
python3 -u scripts/low_campaign.py
```

원자료를 별도 결과 디렉터리로 export한 뒤 NumPy와 Matplotlib로 집계·그림·보고서를 재생성할 수 있다.

```sh
r=/tmp/bn-low-results
mkdir -p "$r"
cp low-protocol.json "$r/protocol.json"
cp -r "$x/results/20261202-low/preparation" "$r/"
python3 "$x/runner/export.py" "$PWD" "$r" --stage low
python3 "$x/runner/analyze.py" --stage low --raw "$r/raw" --out "$r/tables"
python3 "$x/runner/low-load/summarize.py" "$r"
(cd "$r" && sha256sum --quiet -c SHA256SUMS)
```
