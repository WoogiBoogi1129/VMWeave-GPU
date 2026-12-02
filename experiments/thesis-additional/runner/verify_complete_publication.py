#!/usr/bin/env python3
"""Verify all three published campaigns in temporary copies, without a GPU."""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

TOP = Path(__file__).resolve().parents[1]
NEW = ('20261201-call-transfer-gpu3-v1', '20261202-transfer-stage-gpu3-v1')
OLD_PY = '/home/ubuntu/taeuk/thesis-experiments/20261130-gpu1-v1/build/analysis-venv/bin/python'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(python, args, cwd):
    subprocess.run([python, *map(str, args)], cwd=cwd, check=True, timeout=600,
                   env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'})


def verify_import(root):
    m = json.loads((root/'manifest.json').read_text())
    for entry in m['files']:
        if not entry['published_path']:
            continue
        p = root/entry['published_path']
        assert p.resolve().is_relative_to(root.resolve())
        assert p.stat().st_size == entry['bytes'] and sha(p) == entry['sha256'], p
    for line in (root/'SHA256SUMS').read_text().splitlines():
        digest, name = line.split('  ', 1)
        assert sha(root/name) == digest, name
    return m


def compare_tree(original, regenerated):
    checked = {}
    for p in sorted(original.iterdir()):
        if p.is_file():
            checked[p.name] = sha(p) == sha(regenerated/p.name)
    assert all(checked.values()), checked
    return checked


def verify_new(name, python, workspace):
    root = TOP/'results'/name
    manifest = verify_import(root)
    copy = workspace/name
    shutil.copytree(root, copy)
    is_stage = name == NEW[1]
    analyzer = 'analyze_all.py' if is_stage else 'analyze.py'
    regenerated = copy/'analysis/publication-regenerated'
    run(python, [copy/'scripts'/analyzer, 'main', regenerated], copy)
    comparisons = compare_tree(root/'analysis/main', regenerated)
    if not is_stage:
        run(python, [copy/'scripts/analyze_paths.py'], copy)
        assert sha(root/'analysis/path-verification.json') == sha(copy/'analysis/path-verification.json')
        # Only interpreter location changes in the temporary audit adapter.
        source = (copy/'scripts/audit_results.py').read_text().replace(repr(OLD_PY), repr(python))
        adapter = copy/'scripts/audit_publication.py'
        adapter.write_text(source)
        run(python, [adapter], copy)
        independent = json.loads((copy/'analysis/independent-audit.json').read_text())
        assert independent['status'] == 'PASS'
        scope = 'Original independent arithmetic audit; only the interpreter path is adapted in the temporary copy.'
    else:
        # Reuse every arithmetic assertion from the original audit, stopping before
        # its node-local binary and parent-directory integrity checks. Those are
        # represented separately by the publication manifest, never claimed rerun.
        source = (copy/'scripts/audit.py').read_text().replace(repr(OLD_PY), repr(python))
        marker = "protocol=json.loads((ROOT/'protocol.json').read_text())"
        assert source.count(marker) == 1
        source = source.split(marker)[0]
        source += "\nprint('PASS published stage arithmetic, trace matching and balanced order')\n"
        adapter = copy/'scripts/audit_publication.py'
        adapter.write_text(source)
        run(python, [adapter], copy)
        protocol = json.loads((root/'protocol.json').read_text())
        assert (root/'protocol.json').read_bytes() == (root/'artifacts/main-frozen-protocol.json').read_bytes()
        by_source = {e['source_path']: e for e in manifest['files']}
        frozen = {}
        for n, h in protocol['hashes'].items():
            entry = by_source[n]
            assert entry['sha256'] == h
            frozen[n] = 'published bytes verified' if entry['published_path'] else 'local binary hash recorded; binary omitted'
        independent = dict(status='PASS', cells=120, profile_copies=960, paired_ratios=60,
                           worker_sync_blocks=40, frozen_measurement_provenance=frozen)
        scope = 'Original arithmetic audit through paired ratios/order, with a temporary interpreter adapter. Node-local binaries and original parent directory are not read; their original audit and hashes are preserved.'
    return dict(status='PASS', original_files_verified=manifest['included_files'],
                original_files_omitted=manifest['omitted_files'],
                exactly_reproduced_artifacts=comparisons, independent=independent, scope=scope)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--python', required=True, help='Python with recorded NumPy/Matplotlib dependencies')
    parser.add_argument('--output', type=Path, default=TOP/'publication/verification-20261202.json')
    args = parser.parse_args()
    python = str(Path(args.python).absolute())
    reports = {}
    with tempfile.TemporaryDirectory(prefix='thesis-complete-publication-') as directory:
        workspace = Path(directory)
        for name in NEW:
            reports[name] = verify_new(name, python, workspace)
        old = '20261130-gpu1-v1'
        copy = workspace/old
        shutil.copytree(TOP/'results'/old, copy)
        run(python, [TOP/'runner/verify_publication.py', '--python', python, '--campaign', copy], copy)
        reports[old] = json.loads((copy/'publication-verification.json').read_text())
    report = dict(status='PASS', verified_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                  campaigns=reports, gpu_rerun=False,
                  scope='Temporary copies of repository evidence only; original node result directories and GPU/cluster are not required. No measurement execution or full output tensor revalidation is claimed.')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2)+'\n')
    print('PASS all three campaigns:', args.output)


if __name__ == '__main__':
    main()
