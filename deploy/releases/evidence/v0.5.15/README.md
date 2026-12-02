# gpu-4 운영 VM 배포 검증

vmweave-test-b/dp-dev-20261105에서 GPU 사용 클라이언트가 없는 것을 확인한 후 정상 종료했다. 루트 PVC `dp-dev-20261105-root`를 유지하고 VMI, Channel, Worker를 새로 생성했다. 새 VMI는 Running이며 Broker는 Ready다.

|대상|배포 결과|
|---|---|
|vmweave|vmweave-operator-0.5.15 · Helm revision 25 · deployed|
|vmweave-device-plugin|vmweave-device-plugin-0.1.6 · Helm revision 7 · deployed|
|GPU 2 예약|GPU-7d708c42-8d4a-16d5-0746-474567157aa3 · compute 25% · 1024 MiB · 1 슬롯|
|Guest 라이브러리 SHA-256|`55101f22fd7623d7685f6ffd23470c59349cba2d5a558d7797e71afd32f25936`|

내부 Kubernetes의 PTX 복사와 SGEMM Pod가 통과했고 두 세션이 회수됐다. 64채널 기본 스트림 및 32채널 명시적 스트림의 BatchNorm 결과가 CPU 기준을 충족했다. 세 모델의 전체 출력은 보관된 GPU 3 Native 출력과 바이트 단위로 일치했다.

|모델|운영 VM 최대 절대 오차|
|---|---:|
|resnet18|4.77e-06|
|densenet121|6.68e-06|
|efficientnet_b0|2.1e-06|

HAMi 이미지의 첫 레지스트리 업로드는 실패했다. 원래 릴리스 태그 소스에서 재빌드·검사·게시했고 소스 레이블과 digest를 검증했다. 두 작업의 URL은 validation.json에 기록했다.

[검증 원자료](validation.json) · [VMI 재생성 및 PVC](vm-recreation.json) · [이미지와 Helm digest](../../v0.5.15.json)

```bash
python3 deploy/releases/evidence/v0.5.15/validate.py
```
