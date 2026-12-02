# 같은 노드에서 내부 구간 재측정

GPU3 전용 사용권, 보존된 네 VM/PVC/tmpfs 디스크와 기존 private SSH key가 필요하다. 다른 campaign이 실행 중이면 동시에 실행하지 않는다. 새 경로를 사용하며 기존 결과를 덮어쓰지 않는다. 노드가 재부팅되어 tmpfs가 사라졌으면 이 절차만으로 VM을 복원할 수 없다.

```bash
cd /home/ubuntu/taeuk/thesis-experiments/20261202-transfer-stage-gpu3-v1
python3 scripts/prepare_rerun.py /home/ubuntu/taeuk/thesis-experiments/transfer-stage-repeat-01
cd /home/ubuntu/taeuk/thesis-experiments/transfer-stage-repeat-01
python3 scripts/prepare_profile_guest.py
sudo -v
sudo -b python3 scripts/root_collector.py > environment/root-collector.log 2>&1
systemd-run --user --unit=transfer-stage-repeat-01 --working-directory="$PWD" /usr/bin/python3 scripts/repeat_pipeline.py
```

예비3블록 뒤 실행물 해시를 확인하고 본10블록을 실행한다. 완료 시 원래 Broker 파일을 복원하고 VM·Worker·root 추적기를 종료한다. 상태는 STATUS.json, 로그는 `journalctl --user -u transfer-stage-repeat-01.service`에서 확인한다. 실패 시 원자료를 보존하며 `analysis/*failure.json`을 확인한다. 실패 상태에서 재시작해 기존 prefix에 덮어쓰지 않는다.

계측기 빌드 명령:

```bash
gcc -shared -fPIC -O2 -Wall build/client_stage.c -ldl -o build/guest/client-stage.so
python3 scripts/make_broker_profile.py
```

빌드 후 해시가 달라지면 별도 실행물 조건으로 명세를 갱신하고 예비 검증을 다시 해야 한다. `make_broker_profile.py`는 현재 노드의 검증된 소스 worktree 경로를 사용한다. 계측 OFF의 Broker 처리 함수 본문이 원래 소스와 같다는 근거는 environment/baseline-code-equivalence.json에 있다.

분석 환경은 이전 실험의 analysis-venv를 재사용한다. NumPy/Matplotlib 버전과 전체 실행 환경은 environment에 기록한다. 압축본에서 제외한 CUDA 사용자 라이브러리는 로컬 build/cuda-libs와 원래 실험 경로에 보존되어 있다.
