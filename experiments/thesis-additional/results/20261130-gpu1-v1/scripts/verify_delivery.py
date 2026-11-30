"""Verify both archives, extract safely, and reproduce all scientific outputs offline.

Usage: python verify_delivery.py ARCHIVE_DIRECTORY ANALYSIS_PYTHON
The extraction directory must not exist; no GPU/cluster commands are run.
"""
import datetime
import hashlib
import json
import os
import pathlib
import subprocess
import sys
import tarfile

dest = pathlib.Path(sys.argv[1]).resolve()
python = pathlib.Path(sys.argv[2]).absolute()  # Preserve venv executable symlink.
archives = json.loads((dest / 'archives.json').read_text())
extraction = dest / 'verified-extraction'
extraction.mkdir(exist_ok=False)

def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(8 * 1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()

for entry in archives:
    path = dest / entry['file']
    assert path.stat().st_size == entry['bytes']
    assert sha(path) == entry['sha256'], path
    with tarfile.open(path, 'r:gz') as tar:
        tar.extractall(extraction, filter='data')
    print('Archive verified and extracted:', path.name, flush=True)

roots = list(extraction.iterdir())
assert len(roots) == 1 and roots[0].is_dir()
root = roots[0]
count = 0
for line in (root / 'checksums.sha256').read_text().splitlines():
    expected, name = line.split('  ', 1)
    path = root / name
    assert path.resolve().is_relative_to(root)
    assert sha(path) == expected, name
    count += 1
print('All extracted file checksums passed:', count, flush=True)

selected = [p for parent in ['analysis/main', 'tables']
            for p in (root / parent).iterdir() if p.suffix in ['.csv', '.json']]
selected += list((root / 'figures').glob('*.png'))
selected += [root / name for name in [
    'analysis/main-audit.json', 'analysis/cell-counts.json',
    'analysis/cell-inventory.json', 'analysis/model-support.json',
    'analysis/reviewed-failure-groups.json', 'analysis/failure-ledger.json',
    'figures/captions.json', 'thesis_handoff/results-ko.txt',
    'thesis_handoff/claims-evidence.json']]
before = {str(p.relative_to(root)): sha(p) for p in selected}
with (dest / 'reproduction.stdout.txt').open('w') as out, \
        (dest / 'reproduction.stderr.txt').open('w') as err:
    run = subprocess.run(['bash', 'scripts/reproduce_analysis.sh'], cwd=root,
                         env={**os.environ, 'ANALYSIS_PYTHON': str(python)},
                         stdout=out, stderr=err, timeout=600)
assert run.returncode == 0, 'See reproduction stderr/stdout'
different = [name for name, digest in before.items() if sha(root / name) != digest]
assert not different, different
audit = json.loads((root / 'analysis/main-audit.json').read_text())
assert audit['all_passed']
report = {'verified_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
          'archive_sha256_passed': len(archives), 'extracted_file_sha256_passed': count,
          'offline_reproduction_returncode': run.returncode,
          'exactly_reproduced_scientific_files': len(before),
          'compared_files': sorted(before), 'mismatches': different,
          'audit_passed': len(audit['checks']), 'all_passed': True,
          'scope': 'Fresh extraction; no original build directory, GPU or cluster access required. Analysis Python dependencies supplied by the recorded venv. PDF creation timestamps are not byte-compared; corresponding PNGs and source data are exact.',
          'extraction_note': 'Reproduction regenerates PDFs with new timestamps. Verify archive checksums against a fresh extraction, before regeneration.'}
(dest / 'verification.json').write_text(json.dumps(report, indent=2))
(dest / 'delivery-status.json').write_text(json.dumps({
    'completed_utc': report['verified_utc'], 'stage': 'complete',
    'all_frozen_measurements_analysis_validation_cleanup_and_delivery_complete': True,
    'evidence': 'verification.json', 'archives': archives,
    'external_upload_performed': False}, indent=2))
print(json.dumps({k: v for k, v in report.items() if k != 'compared_files'}, indent=2))
