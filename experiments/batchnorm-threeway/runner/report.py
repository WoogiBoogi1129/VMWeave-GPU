"""Append the formal comparison to a report from verified block CSVs."""
import argparse
import csv
import statistics
from collections import defaultdict
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('result', type=Path)
parser.add_argument('--completed-blocks', type=int, required=True)
args = parser.parse_args()
root = args.result
with (root/'tables/summary.csv').open() as f:
    summary = list(csv.DictReader(f))
with (root/'tables/blocks.csv').open() as f:
    blocks = list(csv.DictReader(f))
ratio_file = root/'tables/paired-ratios.csv'
paired = defaultdict(list)
if ratio_file.exists():
    with ratio_file.open() as f:
        for row in csv.DictReader(f):
            if row['numerator']=='P0' and row['denominator']=='F-SHM' and row['all_correct']=='True':
                paired[row['model'],row['rate_rps']].append(float(row['p95_ratio']))

def fmt(value):
    return f'{float(value):,.2f}' if value else '—'

def total(field):
    return sum(int(r[field]) for r in summary)

def p95(row):
    return f"{fmt(row['p95_ms_mean'])} ± {fmt(row['p95_ms_sd'])}"

header = '## 본 측정 결과'
lines = [header, '',
    f"세 구성의 실행이 모두 끝난 블록은 {args.completed_blocks}/10개다. "
    f"현재 보존된 부하 조건 {len(blocks)}개에서 총 {total('requests'):,}건 중 "
    f"{total('correct'):,}건이 전체 logits 검사를 통과했다. "
    f"HTTP·전송 실패 {total('http_errors'):,}건(클라이언트 timeout {total('client_timeouts'):,}건 포함), 반환된 출력의 검산 실패 {total('incorrect'):,}건이다.",
    '',
    '| 모델 | 목표 요청/s | 구성 | 관측 블록 | 정확 응답/요청 | 성공 응답 p95 (ms, 평균 ± SD) | 성공 처리량 (건/s) |',
    '|---|---:|---|---:|---:|---:|---:|']
for row in summary:
    lines.append(f"| {row['model']} | {row['rate_rps']} | {row['group']} | {row['blocks']} | "
                 f"{row['correct']}/{row['requests']} | {p95(row)} | {fmt(row['throughput_rps_mean'])} |")
lines += ['', '표의 표준편차는 독립 블록 간 표본 SD이며 블록이 하나면 생략한다. '
          '실패가 많은 조건의 p95는 60초 이내 응답한 일부만 반영한다. '
          '처리량은 첫 전송에서 마지막 응답 또는 오류까지의 유한 구간에서 검산 성공한 응답 수로 계산했다.', '',
          '| 모델 | 목표 요청/s | 전건 정확한 대응 블록 | P0/F-SHM p95 시간비 평균 |',
          '|---|---:|---:|---:|']
for model, rate in dict.fromkeys((r['model'],r['rate_rps']) for r in summary):
    values=paired[model,rate]
    lines.append(f'| {model} | {rate} | {len(values)} | {fmt(statistics.mean(values)) if values else "—"} |')
lines += ['', '시간비가 1보다 작으면 같은 블록과 부하에서 P0의 성공 응답 p95가 짧았다. '
          '재시도 없이 원래 요청을 집계했다. 개별 요청의 스케줄 대비 전송 지연, '
          '오류 문자열과 HTTP 결과는 원자료에 있다. '
          '[조건별 요약](tables/summary.csv) · [블록별 분포](tables/blocks.csv) · [대응 시간비](tables/paired-ratios.csv)', '']
# A measurement can fail before producing a request log. Preserve that distinction.
lines.extend(['![Block-level latency and success fraction](comparison.png)', ''])
missing = root/'failures.csv'
if missing.is_file():
    lines.extend(['서비스 준비 또는 수집 실패로 요청 자료가 없는 조건은 [실패 목록](failures.csv)에 기록했다.', ''])
report = root/'REPORT.md'
report.write_text(report.read_text().split(header)[0].rstrip()+'\n\n'+'\n'.join(lines))
