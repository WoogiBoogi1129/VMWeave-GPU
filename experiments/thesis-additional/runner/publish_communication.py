#!/usr/bin/env python3
"""Copy completed campaigns verbatim, recording every inclusion and omission."""
import argparse
import hashlib
import json
import shutil
from pathlib import Path

CAMPAIGNS = ('20261201-call-transfer-gpu3-v1', '20261202-transfer-stage-gpu3-v1')
TOP = Path(__file__).resolve().parents[1]


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def publish(source, name):
    root = source / name
    dest = TOP / 'results' / name
    dest.mkdir()  # Never overwrite an existing publication.
    entries = []
    for path in sorted(root.rglob('*')):
        if not path.is_file():
            continue
        rel = path.relative_to(root)
        with path.open('rb') as stream:
            magic = stream.read(4)
        reason = None
        if '__pycache__' in rel.parts:
            reason = 'Python cache; not evidence'
        elif str(rel).startswith('analysis/recreated/'):
            reason = 'Duplicate regeneration; original analysis and audit retained'
        elif str(rel).startswith('build/cuda-libs/'):
            reason = 'CUDA runtime binary; retained locally with hash'
        elif magic == b'\x7fELF':
            reason = 'ELF executable/library/object/cubin; source and runtime identity retained'
        entry = dict(source_path=str(rel), bytes=path.stat().st_size, sha256=digest(path))
        if reason:
            entry.update(published_path=None, omission_reason=reason)
        else:
            mapped = {'README.md': 'ORIGINAL-README.md', 'SHA256SUMS': 'ORIGINAL-SHA256SUMS'}.get(str(rel), str(rel))
            target = dest / mapped
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, target)
            entry['published_path'] = mapped
        entries.append(entry)
    included = [e for e in entries if e['published_path']]
    archive = source / 'deliverables' / name / (name + '-results.tar.gz')
    manifest = dict(
        campaign=name, source_directory=str(root), sourceRevision='5279132f254041bc287889fc1245198d8dc451de',
        prior_public_commit='c3f32463fa7fe6487978f00d68402cf40db8407c',
        source_files_unchanged=True, included_files=len(included), omitted_files=len(entries)-len(included),
        published_original_bytes=sum(e['bytes'] for e in included), files=entries,
        storage_review='Raw evidence is included as individually addressable files for offline analysis. Largest included file is below 10 MiB. Executable/CUDA archives stay local; no download URL is claimed.',
        local_full_archive=dict(path=str(archive), bytes=archive.stat().st_size, sha256=digest(archive), url=None),
        scope='All measurement records, failed/excluded attempts, timings, traces, source and numerical figures; no GPU rerun implied by publication verification.',
    )
    (dest/'manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
    print(name, len(included), 'files;', manifest['published_original_bytes'], 'bytes')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('source', type=Path)
    args = parser.parse_args()
    for campaign in CAMPAIGNS:
        publish(args.source, campaign)
