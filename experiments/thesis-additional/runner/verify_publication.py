#!/usr/bin/env python3
"""Check original imported hashes and reproduce scientific outputs in a temporary copy."""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--python', required=True, help='Analysis venv executable; preserve its symlink path')
p.add_argument('--campaign', type=Path, default=Path(__file__).resolve().parents[1] / 'results/20261130-gpu1-v1')
args = p.parse_args()
root = args.campaign.resolve()
python = str(Path(args.python).absolute())

def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()

manifest = json.loads((root / 'manifest.json').read_text())
for entry in manifest['included_original_files']:
    path = root / entry['path']
    assert path.resolve().is_relative_to(root)
    assert path.stat().st_size == entry['bytes'] and sha(path) == entry['sha256'], entry['path']
for entry in manifest['omitted_original_files']:
    assert not (root / entry['path']).exists(), entry['path']
original_verification = json.loads((root / 'delivery/verification.json').read_text())
compared = original_verification['compared_files']
expected = {name: sha(root / name) for name in compared}
logs = root / 'publication-validation'
logs.mkdir(exist_ok=True)
with tempfile.TemporaryDirectory(prefix='thesis-publication-') as tmp:
    copy = Path(tmp) / root.name
    shutil.copytree(root, copy, ignore=shutil.ignore_patterns('__pycache__', 'publication-validation'))
    with (logs / 'reproduction-stdout.txt').open('w') as out, (logs / 'reproduction-stderr.txt').open('w') as err:
        run = subprocess.run(['bash', 'scripts/reproduce_analysis.sh'], cwd=copy,
                             env={**os.environ, 'ANALYSIS_PYTHON': python},
                             stdout=out, stderr=err, timeout=600)
    assert run.returncode == 0, 'See publication-validation/reproduction-stderr.txt'
    differences = [name for name, digest in expected.items() if sha(copy / name) != digest]
    assert not differences, differences
    audit = json.loads((copy / 'analysis/main-audit.json').read_text())
    assert audit['all_passed']
report = {'verified_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
          'all_passed': True, 'original_files_verified': len(manifest['included_original_files']),
          'omitted_original_files': len(manifest['omitted_original_files']),
          'exactly_reproduced_scientific_files': len(compared), 'compared_files': compared,
          'mismatches': differences, 'offline_reproduction_returncode': run.returncode,
          'audit_checks_passed': len(audit['checks']),
          'scope': 'Temporary copy of Git publication subset only; no original campaign files, build directory, GPU or cluster accessed by analysis. External venv supplies recorded dependencies. PDFs have time-dependent metadata; PNGs and numerical outputs compared exactly.',
          'full_binary_revalidation_performed': False,
          'source_measurement_revision': manifest['sourceRevision']}
(root / 'publication-verification.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps({k: v for k, v in report.items() if k != 'compared_files'}, indent=2))
