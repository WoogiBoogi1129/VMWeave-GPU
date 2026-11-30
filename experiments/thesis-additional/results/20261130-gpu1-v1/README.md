# 2026-11-30~12-01 추가 실험 공개 자료

E1/E2/E3/E4/E5a/E5b의 결과·해석과 재현 입력을 공개한다. 실제 장치는 **GPU 3**이며,
`gpu1`은 최초 디렉터리 이름이다. [통합 보고서](REPORT.md)를 먼저 읽는다.

## 자료 안내

- [본 결과 전체와 해석](REPORT.md): 비교군 N/F-SHM/P0/P1 정의, 절대 성능·대응 비율·검산·실패·한계.
- [국문 본문](thesis_handoff/results-ko.txt), [방법·한계와 제 3장 변경 사항](thesis_handoff/methods-and-scope.txt), [주장–근거](thesis_handoff/claims-evidence.json).
- [표](tables/), [그림·캡션](figures/), [독립 블록 및 요약 CSV/JSON](analysis/main/), [원기록](raw/).
- [환경](environment.json), [실행물과 출처](artifacts.json), [동결 프로토콜](protocol.json), [실패 장부](analysis/failure-ledger.csv).
- [공개 manifest](manifest.json), [공개 subset 체크섬](SHA256SUMS), [저장소 재현 검증](publication-verification.json).

저장소 공개는 로컬 인계 후 사용자가 별도로 요청한 작업이다.
`README.txt`, `STATUS.json`, `delivery/` 및 원로그의 “로컬만 보관/외부 업로드 없음”은 **공개 전 시점의 원기록**이다.
이 README와 `manifest.json`이 현재 Git 공개 범위를 설명한다. 원기록의 바이트는 수정하지 않았다.

## 저장소에서 오프라인 재현

Python3.12에서 검증했다. 아래 가상환경 경로는 Git에 포함하지 않는 사용자 경로의 예시다.
의존성 설치 단계에는 패키지 저장소 접근이 필요하고, 그 다음 분석은 GPU·클러스터·네트워크 없이 수행한다.

```sh
# 이 README가 있는 캠페인 디렉터리에서
sha256sum -c SHA256SUMS
python3 -m venv /tmp/thesis-analysis-venv
/tmp/thesis-analysis-venv/bin/pip install -r scripts/analysis-requirements.txt
ANALYSIS_PYTHON=/tmp/thesis-analysis-venv/bin/python bash scripts/reproduce_analysis.sh
```

재생성은 `analysis/`, `tables/`, `figures/`, 국문 결과 초안을 다시 쓴다. 원본 checksum 검사는 재생성 **전에** 수행한다.
PDF에는 생성 시각 metadata가 있어 바이트가 달라질 수 있다. 동일 환경에서 수치·표·PNG·본문의 동일성을 별도로 확인했다.
`scripts/verify_delivery.py`는 로컬 전체 압축본용 검증기이며 이 공개 subset용 명령이 아니다.

[독립 검증 도구](../../runner/verify_publication.py)는 공개 파일의 원본 해시를 확인한 뒤 임시 복사본에서 분석을 실행하고 67개 산출물을 비교한다.
캠페인 디렉터리에서 `python3 ../../runner/verify_publication.py --python /tmp/thesis-analysis-venv/bin/python`으로 실행한다.
이 명령은 검증 기록의 시각을 갱신하므로 체크섬 확인은 실행 전에 수행한다.

Git에는 모든 본 측정 셀·블록 결과, 서비스 요청과 관측/진단 기록, 실행·분석 소스,
작은 NumPy 입력·logits와 E5b의 uint64 작업시간을 포함한다.
전체 출력 tensor의 `.bin`/`.gz`, ELF 실행 바이너리, 원래 사용자 지시문은 제외했다.
각 제외 파일의 해시·길이·이유는 manifest에 있다. 이 subset으로 **통계·표·그림의 재생성**을 검증했으며,
제외한 전체 tensor를 이용한 CPU 정답 재검산이나 실제 GPU 재실행을 수행했다고 주장하지 않는다.

## 전체 원자료 보관

전체 묶음은 당시 노드의 다음 디렉터리에 보존한다.

```text
/home/ubuntu/taeuk/thesis-experiments/deliverables/20261130-gpu1-v1/
```

| 묶음 | 크기(bytes) | 보관 상태 |
|---|---:|---|
| `20261130-gpu1-v1-report.tar.gz` | 33,639,523 | gpu-4 로컬 |
| `20261130-gpu1-v1-raw.tar.gz` | 6,208,948,956 | gpu-4 로컬 |

[압축본 해시](delivery/archives.sha256), [전체 파일 목록](delivery/full-bundle-manifest.json),
[전체 파일 해시](delivery/full-bundle-checksums.sha256), [원 인계 검증](delivery/verification.json)을 제공한다.
전체 묶음의 공개 다운로드 URL은 아직 없다. 로컬 경로를 다른 PC에서 사용할 수 있는 주소로 해석하지 않는다.
전체 원자료가 필요하면 보관 노드에서 두 묶음을 가져와 같은 디렉터리에 풀어 사용한다.
원 인계본에는 VM/컨테이너 이미지·모델 가중치가 포함되지 않으며, 출처·digest와 확보 한계만 기록했다.

## GPU 재실행

`scripts/`는 실제 사용한 실행기와 분석기를 함께 보존한다. GPU 실행기의 절대 경로,
namespace·GPU UUID·이미지·SSH 준비는 당시 환경의 증거이므로 다른 노드에서 그대로 실행하면 안 된다.
현재 환경을 확인하고 새 소유 자원을 구성해야 한다. 이 문서의 분석 명령은 그런 실행기를 호출하지 않는다.
제안 시스템 런타임/Operator는 수정하지 않았고, FLYT 국소 호환성 수정과 실행·관측·분석 코드는 별도로 보존한다.
원 custom PyTorch의 전체 빌드 patch/recipe는 확보하지 못했다.

결과를 인용할 때 이 디렉터리와 공개 커밋, `SHA256SUMS`를 함께 기록한다.
