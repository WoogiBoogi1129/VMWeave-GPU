# GPU 호출·배치·전송 비교

최종 결과와 해석: [RESULTS.md](RESULTS.md)

- A/C 명세: [protocol.json](protocol.json)
- 수정 B 명세: [B-protocol.json](B-protocol.json)
- 최종 원자료 선택·제외 기록: [analysis/main-selection.json](analysis/main-selection.json)
- 실행물·환경: [environment/manifest.json](environment/manifest.json)
- 요약 CSV와 그래프: [analysis/main](analysis/main)
- 원자료: [raw](raw)
- 독립 재계산: [analysis/independent-audit.json](analysis/independent-audit.json)
- 실패·재시도: [analysis/failure-index.json](analysis/failure-index.json)

과거 결과 디렉터리는 수정하지 않았다. 선택한 CUDA 사용자 라이브러리는 build/cuda-libs에 로컬 보존되지만 배포 압축본에서는 제외하며 SHA256은 환경 manifest에 있다. private SSH key와 VM 디스크는 압축본에 포함하지 않는다.
