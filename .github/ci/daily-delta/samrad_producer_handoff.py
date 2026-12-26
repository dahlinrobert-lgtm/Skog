"""Local-only producer handoff. No source requests, refs, pushes or publication.

Caller supplies independently trusted run bounds, scope and latest retained path.
Only the validated three objects are written to a detached local source commit.
The caller must separately ensure custody, remote identity and receipt anchors.
"""
import argparse
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from scripts.samrad_archive_custody import git, valid_path, archive_entries
from scripts.samrad_archive_receipt import (
    MAX_COMPRESSED, MAX_EXPANDED, MAX_MANIFEST, decode, digest, require,
    sha, utc, validate_payload,
)

MANIFEST = 'data/samrad_latest_manifest.json'
LATEST = 'data/samrad_latest.json'
PRODUCERS = ('daily', 'monthly')


def read_local(root, name, limit):
    p = root
    for part in Path(name).parts:
        p = p / part
        require(not p.is_symlink(), 'symlink in producer path')
    require(p.is_file() and 0 < p.stat().st_size <= limit, 'invalid producer file size/type')
    with p.open('rb') as stream:
        data = stream.read(limit + 1)
    require(0 < len(data) <= limit, 'invalid producer file size')
    return data


def blob_id(raw):
    return hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()


def qualify(root, producer, started, finished, expected_scope, previous_path):
    require(producer in PRODUCERS, 'unknown producer route')
    digest(expected_scope)
    valid_path(previous_path)
    require(root.is_dir() and not root.is_symlink(), 'invalid producer directory')
    begin, end = utc(started), utc(finished)
    require(begin <= end, 'invalid observation window')
    manifest_bytes = read_local(root, MANIFEST, MAX_MANIFEST)
    manifest = decode(manifest_bytes)
    checked = utc(manifest.get('checked_at'))
    require(begin <= checked <= end, 'stale or future producer output')
    path = valid_path('data/samrad_snapshots/' + checked.strftime('samrad_%Y%m%dT%H%M%SZ.json.gz'))
    require(path > previous_path, 'observation does not advance retained timestamp')
    info = manifest.get('snapshot')
    require(isinstance(info, dict) and set(info) == {'path', 'bytes', 'sha256'} and info['path'] == path,
            'manifest snapshot path mismatch')
    compressed = read_local(root, path, MAX_COMPRESSED)
    require(type(info['bytes']) is int and info['bytes'] == len(compressed) and info['sha256'] == sha(compressed),
            'manifest snapshot byte count/digest mismatch')
    with gzip.GzipFile(fileobj=io.BytesIO(compressed)) as stream:
        expanded = stream.read(MAX_EXPANDED + 1)
    require(0 < len(expanded) <= MAX_EXPANDED, 'expanded size limit')
    payload = decode(expanded)
    validate_payload(manifest, payload, {'checked_at': manifest['checked_at'], 'scope_hash': expected_scope})
    latest = read_local(root, LATEST, MAX_EXPANDED)
    rendered = (json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False) + '\n').encode()
    require(latest == rendered, 'latest differs from exact collector rendering')
    objects = {path: compressed, MANIFEST: manifest_bytes, LATEST: latest}
    evidence = {'producer': producer, 'checked_at': manifest['checked_at'], 'scope_hash': expected_scope,
                'path': path, 'snapshot_sha256': sha(compressed), 'manifest_sha256': sha(manifest_bytes),
                'source_total_reconciled': False, 'snapshot_bytes': len(compressed),
                'objects': {p: blob_id(data) for p, data in objects.items()}}
    return evidence, objects


def stage(root, repo, producer, started, finished, expected_scope, previous_path):
    evidence, objects = qualify(root, producer, started, finished, expected_scope, previous_path)
    require(git(repo, 'rev-parse', '--show-object-format').strip() == b'sha1', 'expected SHA-1 Git repository')
    # Only local Git object writes, with a temporary index and no parent/ref update.
    with TemporaryDirectory(prefix='samrad-handoff-') as tmp:
        env = dict(os.environ, GIT_INDEX_FILE=str(Path(tmp) / 'index'),
                   GIT_AUTHOR_NAME='Skogssikt handoff candidate', GIT_AUTHOR_EMAIL='handoff@invalid',
                   GIT_COMMITTER_NAME='Skogssikt handoff candidate', GIT_COMMITTER_EMAIL='handoff@invalid',
                   GIT_AUTHOR_DATE=evidence['checked_at'], GIT_COMMITTER_DATE=evidence['checked_at'])
        for path, data in objects.items():
            oid = git(repo, 'hash-object', '-w', '--stdin', env=env, data=data).decode().strip()
            require(oid == evidence['objects'][path], 'local Git blob mismatch')
            git(repo, 'update-index', '--add', '--cacheinfo', '100644', oid, path, env=env)
        tree = git(repo, 'write-tree', env=env).decode().strip()
        commit = git(repo, 'commit-tree', tree, '-m', 'data(samrad): local producer handoff candidate', env=env).decode().strip()
    actual = {}
    for entry in git(repo, 'ls-tree', '-r', '-z', commit).split(b'\0'):
        if entry:
            meta, path = entry.split(b'\t', 1)
            mode, kind, oid = meta.decode().split(' ')
            require(mode == '100644' and kind == 'blob', 'unexpected source object type')
            actual[path.decode()] = oid
    require(actual == evidence['objects'], 'detached source tree readback mismatch')
    require(archive_entries(repo, commit) == {evidence['path']: actual[evidence['path']]}, 'archive allowlist mismatch')
    for path, oid in actual.items():
        require(git(repo, 'cat-file', 'blob', oid) == objects[path], 'detached source bytes mismatch')
    return {**evidence, 'source_commit': commit, 'approved_blobs': {evidence['path']: actual[evidence['path']]},
            'status': 'local_handoff_candidate_only', 'publication_authorized': False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, required=True)
    p.add_argument('--repo', type=Path, required=True)
    p.add_argument('--producer', choices=PRODUCERS, required=True)
    p.add_argument('--started', required=True)
    p.add_argument('--finished', required=True)
    p.add_argument('--expected-scope', required=True)
    p.add_argument('--previous-path', required=True)
    a = p.parse_args()
    print(json.dumps(stage(a.root, a.repo, a.producer, a.started, a.finished, a.expected_scope, a.previous_path), sort_keys=True))


if __name__ == '__main__':
    main()
