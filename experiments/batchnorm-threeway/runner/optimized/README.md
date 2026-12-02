# VMWeave 호출 배치·bulk 동시 ON 비교

같은 GPU 3에서 F-SHM, P0(OFF/OFF), Opt(ON/ON)를 독립 블록마다 새로 측정한다. 모델별 요청 간격과 워밍업, 모델 archive, CPU 참조와 TorchServe 설정은 [저부하 실행기](../../README.md)를 사용한다. Native는 이전 결과에서 참조할 수 있다.

## 저장된 요청에서 검산

저장소 루트에서 Python 3, NumPy, Matplotlib를 사용한다.

```sh
x=experiments/batchnorm-threeway
r="$x/results/20261202-optimized"
t=$(mktemp -d)
cp -r "$r"/{protocol.json,environment,qualification,positive,raw} "$t/"
python3 "$x/runner/analyze.py" --stage opt --raw "$t/raw" --out "$t/tables"
python3 "$x/runner/optimized/report.py" "$t"
diff -r "$r/tables" "$t/tables"
cmp "$r/REPORT.md" "$t/REPORT.md"
(cd "$r" && sha256sum --quiet -c SHA256SUMS)
```

## 노드 재실행

이전 저부하 실행기의 `scripts/`와 준비된 `build/` 입력을 새 실험 디렉터리에 복사한다. 모델·실행물은 기존 해시를 유지하고 자기 실험의 상태와 로그는 새 디렉터리에 저장한다. `raw/`가 비어 있는 상태에서 전용 GPU 3과 실험용 VM 두 대가 유휴인지 확인한다. 이전 campaign의 private SSH 키와 kubeconfig 및 로컬 의존성이 필요하다. 아래의 `src`는 이 README의 디렉터리이고 작업 디렉터리는 새 campaign이다.

```sh
patch -p1 < "$src/runner.patch"
cp "$src"/{flags,opt_campaign,qual_opt,probe_handler,diagnostic_source,prepare_opt,positive,check_worker_flags}.py scripts/
cp "$src/verify_flyt.py" build/check_f.py
cp "$src/../../results/20261202-optimized/protocol.json" opt-protocol.json
cp "$src/../../results/20261202-low/protocol.json" low-protocol.json
python3 scripts/diagnostic_source.py
python3 scripts/prepare_opt.py
python3 scripts/qual_opt.py
python3 build/check_f.py &
flyt_hash_job=$!
python3 scripts/check_worker_flags.py &
app_flag_job=$!
python3 scripts/opt_campaign.py
wait "$flyt_hash_job"
wait "$app_flag_job"
python3 scripts/positive.py
```

진단 Broker는 전용 VM의 다음 부팅에서만 사용한다. `qual_opt.py`가 배포본 Broker를 복원한 후 본 측정을 진행한다. 이전 설정 파일은 비교군을 바꿀 때 다음 부팅에 적용하며, 진단·양성 대조·타이밍 실행의 VM과 Worker는 분리한다. 마지막 양성 대조에서 배포본 파일과 원래 OFF/OFF 설정을 복원한 뒤 전용 VM을 정지한다. 노드에서 첫 진단 실행 전에는 opcode 관측기를 수정해 모델을 실행하지 않고 VM을 한 차례 더 재기동했다. 이 문서에는 수정이 끝난 진단 실행기를 포함한다.
