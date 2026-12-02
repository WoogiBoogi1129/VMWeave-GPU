# VMWeave BatchNorm2d 추론 수정과 GPU 검증

2026-12-02에 기존 E2에서 종료됐던 세 모델의 단일 forward를 재검증했다.
검증 단위는 새 Guest shim과 실제 HAMi GPU Worker다. 모델 구조, 가중치,
전처리, 기존 판정 코드는 그대로 사용했다.

## 진단과 설계 검토

기존 P0에서는 Torch의 `cudnnCreate`와 tensor descriptor 생성이 Guest
shim으로 연결됐고 `cudnnBatchNormalizationForwardInference`는 Guest의
`libcudnn.so.9`로 연결됐다. 기존 shim에는 마지막 심벌이 없었다.
Guest에서 Worker 소유 객체를 사용하게 되는 이 연결은 세 모델이
`functional.batch_norm`에서 종료된 기록과 일치한다. 당시 fault 주소는
확보되지 않았다.

수정 순서는 누락된 ABI 중계, Worker 인자 검증, 단독 수치 검사, 원본 모델
검사로 정했다. 기존 RPC 형식과 세션의 allocation 및 descriptor 테이블을
재사용하면 모델 수정이나 연산 대체 없이 동일한 cuDNN을 호출할 수 있다.
직렬화 과정에서 의미가 바뀔 수 있는 항목은 다음과 같이 검토했다.

- Guest의 alpha·beta는 FP32 값, epsilon은 FP64 값으로 복사한다. 여섯
  GPU 주소는 allocation ID와 offset으로 변환한다.
- Worker에서 handle과 descriptor 종류, packed FP32 NCHW, 입력·출력
  shape, 채널별 파라미터 shape, epsilon과 각 allocation의 전체 유효 범위를
  확인한다. 길이가 1인 축은 주소 계산에 영향을 주지 않으므로 양의 stride를 허용한다.
- 동일한 cuDNN handle에 연결된 stream에서 실행한다. 새 동기화나 임시
  GPU 버퍼를 추가하지 않는다. 잘못된 인자 및 미지원 조건의 반환값, native
  오류 전달은 RPC 테스트로 검사했다. 훈련·역전파와 혼합정밀도는 별도 범위다.

## 수치 검증

이미지 한 장, FP32, eval 모드에서 모델별 1,000개 logits를 CPU 기준으로
검산했다. `rtol=atol=1e-4`를 사용했다. 각 GPU 출력 파일은 기존 GPU 3
Native 실행의 같은 파일과 SHA-256까지 일치했다.

| 모델 | 성공한 Worker BN 호출 | CPU 대비 최대 절대 오차 | CPU/GPU Top-1 인덱스 |
|---|---:|---:|---:|
| ResNet18 | 20 | 4.7684e-6 | 107 / 107 |
| DenseNet121 | 121 | 6.6757e-6 | 539 / 539 |
| EfficientNet-B0 | 49 | 2.1011e-6 | 21 / 21 |
| VGG11 회귀 대조 | 0 | 4.0531e-6 | 904 / 904 |

32·64채널 단독 검사와 다른 seed 및 명시적 CUDA stream을 사용한 32채널
검사에서 FP64 CPU 수식 기준을 FP32로 반올림한 출력과의 최대 절대 오차는
모두 9.5367e-7이었다. 모델 해시, 호출 수, 원래 Native 파일 경로, 새 실행물
해시는 [검산 기록](validation.json)에 있다.

## 실행 조건과 재현

GPU 장치가 없는 클라이언트 컨테이너의 shim을 테스트 브리지로 전용 HAMi
Pod의 session Worker에 연결했다. 최종 모델 네 개는 모두 노드 내부 Unix
소켓을 사용했다. Worker 이미지의 GPU 라이브러리, HAMi 8192 MiB·50%,
기존 E2의 custom Torch 및 torchvision 로더를 사용했다. Worker trace의
`library api=13116 result=0` 건수를 클라이언트 요청 수와 대조했다.
실제 VM의 ivshmem Broker, TorchServe 서비스, 성능 측정은 후속 검증 범위다.

초기 단일 컨테이너 Worker에서는 cuDNN handle 초기화가 실패해 실제 HAMi
Worker 환경에서 검사했다. 포트 포워딩으로 처음 실행한 DenseNet121은 240초
제한에 걸렸다. 같은 실행물로 연결을 Unix 소켓으로 바꿔 새 세션에서 통과했다.

저장소 루트에서 CUDA 12.8·cuDNN 9 개발 환경으로 빌드한다.

```sh
cmake -S runtime/shm -B build/bn -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_EXE_LINKER_FLAGS=-Wl,-rpath-link,/usr/local/cuda/lib64/stubs
cmake --build build/bn -j
bash tests/library_rpc/run.sh build/bn
```

대상 Worker에 같은 빌드의 `vmweave-shm-session-worker`를 사용한다. Guest에서는
새 `libvmweave_guest.so`와 같은 빌드의 CUDA driver shim을 기존 E2 위치에 준비하고,
아래처럼 원래 모델 환경에서 실행한다. `CAMPAIGN_ROOT`는 기존 결과와 분리된
쓰기 가능한 경로다. 체크포인트를 미리 두거나 최초 다운로드가 가능해야 한다.

```sh
export VMWEAVE_BROKER_SOCKET=/run/vmweave/gpu.sock VMWEAVE_MIRROR_DEVICE_VA=1
export LD_PRELOAD=/opt/vmweave/lib/libvmweave_guest.so
export LD_LIBRARY_PATH=/opt/vmweave/lib:/opt/thesis-campaign/build/model-extra/cudnn:/opt/flyt-cuda-libs
export PYTHONPATH=/opt/thesis-campaign/build/model-extra/python
export VISION_ROOT="$PYTHONPATH/torchvision"
export TORCH_CUDNN_V8_API_DISABLED=1 DISABLE_ADDMM_CUDA_LT=1
export VMWEAVE_KERNEL_BATCH=0 VMWEAVE_STATE_CACHE=0 GROUP=P0
export CAMPAIGN_ROOT="$(mktemp -d)" RESULT_PREFIX=bn-
mkdir -p "$CAMPAIGN_ROOT/build" "$CAMPAIGN_ROOT/raw"
for model in resnet18 densenet121 efficientnet_b0 vgg11; do
  MODEL_ONLY="$model" /opt/torch-venv/bin/python /opt/thesis-campaign/scripts/model_qualification.py
  /opt/torch-venv/bin/python -c 'import json, sys; assert json.load(open(sys.argv[1]))["status"] == "PASS"' \
    "$CAMPAIGN_ROOT/raw/bn-$model/result.json" || exit 1
done
```
