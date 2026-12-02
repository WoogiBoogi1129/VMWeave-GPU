# F-SHM BatchNorm 추론 RPC

기존 F-SHM에서 같은 Guest 실행물로 64채널 BatchNorm2d를 실행하면 입력 준비 후
`libcudarto.so: undefined symbol: cudnnBatchNormalizationForwardInference`와
`CUDNN_UNKNOWN_STATUS`를 기록했다. 기존 `DEF_FN`이 호출을 Guest에서
해석했고 GPU 메모리와 cuDNN 객체는 서버에 있었다.

두 패치는 기존 채택 실행물의 **서로 다른 client/server 소스**에 적용한다.
[기존 호환 패치·빌드 절차](../../thesis-additional/results/20261130-gpu1-v1/artifacts/flyt-compat-20261026/BUILD.md)와
[기존 최종 수정 목록](../../thesis-additional/results/20261130-gpu1-v1/artifacts/flyt-cudnn-adoption.json)을 먼저 적용한다.
[원본·수정 실행물 SHA-256](../results/20261202/qualification/artifacts.json)을 함께 확인한다.

```sh
git -C "$FLYT_CLIENT" apply --check "$PATCH_DIR/client-batchnorm.patch"
git -C "$FLYT_CLIENT" apply "$PATCH_DIR/client-batchnorm.patch"
git -C "$FLYT_SERVER" apply --check "$PATCH_DIR/server-batchnorm.patch"
git -C "$FLYT_SERVER" apply "$PATCH_DIR/server-batchnorm.patch"
make -C "$FLYT_CLIENT/cpu" -j4 cricket-client.so TARGET_LIBCUDART_MAJOR_VERS=12 LOG=ERROR
make -C "$FLYT_SERVER/cpu" -j4 cricket-rpc-server TARGET_LIBCUDART_MAJOR_VERS=12 LOG=ERROR
```

두 실행물을 함께 사용한다. XDR procedure 5071이 FP32 alpha·beta와 FP64 epsilon,
handle·descriptor·GPU 주소를 전달한다. 서버는 호환 패치의 client별 allocation
map에 대해 offset부터 마지막 바이트까지 검증한 뒤 기존 cuDNN handle과 stream으로
공간 모드 추론을 수행한다. 통신 오류는 `CUDNN_STATUS_INTERNAL_ERROR`로 반환한다.
지원 범위는 packed NCHW FP32 입력·출력과 채널별 저장 통계다. 학습·역전파 또는
FLYT의 체크포인트·마이그레이션 기능은 이 시험에서 검증하지 않았다.

`FLYT_TRACE_BATCHNORM=1`은 서버의 별도 경로 확인 실행에 사용했다.
FLYT의 기존 cuDNN convolution 후보 시도 중 workspace 조회 오류와 재시도는
[단일 추론](../results/20261202/qualification/)과 별도로 해석해야 한다.
RPC 수정은 BatchNorm에 한정된다. 기존 GPU 할당 정책과 다른 연산은 유지한다.
