"""Offline replay of the exact December 23 retained observation, not a live run."""
import argparse
import gzip
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
from samrad_producer_handoff import stage, qualify, blob_id
from scripts.samrad_archive_custody import git
from scripts.samrad_archive_writer import prepare_append

CHECKED = '2026-12-23T14:05:29.229653Z'
SCOPE = '9c597758897297d34eb6ae733e56c5998587de4ff478fd8e82ae1a510dcfa76a'
PATH = 'data/samrad_snapshots/samrad_20261223T140529Z.json.gz'
PRIOR = 'data/samrad_snapshots/samrad_20261222T142450Z.json.gz'
EXPECTED = {PATH: 'aa7e92d850e868b51147b7a59671c6bceefed4d4',
            'data/samrad_latest_manifest.json': '8f626962713061e24ab882ebdf98db52c06d2526',
            'data/samrad_latest.json': 'f3f1b5b096e0819e23288e52c571fc3015acb3e2'}


def rejected(fn):
    try:
        fn()
    except (ValueError, OSError):
        return
    raise AssertionError('expected rejection')


def replay(manifest, snapshot, previous):
    with TemporaryDirectory(prefix='samrad-real-handoff-') as tmp:
        root = Path(tmp) / 'producer'
        repo = Path(tmp) / 'repo'
        repo.mkdir()
        subprocess.run(['git', 'init', '-q', str(repo)], check=True)
        git(repo, 'config', 'user.name', 'Local replay')
        git(repo, 'config', 'user.email', 'local@invalid')
        (root / PATH).parent.mkdir(parents=True)
        shutil.copyfile(manifest, root / 'data/samrad_latest_manifest.json')
        shutil.copyfile(snapshot, root / PATH)
        latest = (json.dumps(json.loads(gzip.decompress(snapshot.read_bytes())), ensure_ascii=False,
                             indent=2, allow_nan=False) + '\n').encode()
        (root / 'data/samrad_latest.json').write_bytes(latest)
        assert all(blob_id((root / p).read_bytes()) == oid for p, oid in EXPECTED.items())
        (repo / PRIOR).parent.mkdir(parents=True)
        assert blob_id(previous.read_bytes()) == '59bac9c519f56c915a29a9b58fc82351a7603642'
        shutil.copyfile(previous, repo / PRIOR)
        git(repo, 'add', PRIOR)
        git(repo, 'commit', '-qm', 'one retained predecessor for local interface replay')
        seed = git(repo, 'rev-parse', 'HEAD').decode().strip()
        before_refs = git(repo, 'show-ref')
        before_index = (repo / '.git/index').read_bytes()
        args = (CHECKED, CHECKED, SCOPE, PRIOR)
        reports = [stage(root, repo, route, *args) for route in ('daily', 'monthly')]
        for report in reports:
            assert report['objects'] == EXPECTED and report['publication_authorized'] is False
        assert reports[0]['source_commit'] == reports[1]['source_commit']
        # Exercise the actual existing writer, with local-only test rule metadata.
        rules = {'id': 30519055, 'name': 'Protect-samrad-monitor-history', 'enforcement': 'active',
                 'target': 'branch', 'source_type': 'Repository', 'source': 'dahlinrobert-lgtm/Skog',
                 'current_user_can_bypass': 'never',
                 'conditions': {'ref_name': {'include': ['refs/heads/samrad-monitor-history'], 'exclude': []}},
                 'rules': [{'type': 'deletion'}, {'type': 'non_fast_forward'}], 'bypass_actors': []}
        append = prepare_append(repo, seed, seed, reports[0]['source_commit'], reports[0]['approved_blobs'], rules)
        assert append['added'] == [PATH] and append['status'] == 'detached_commit_only'
        assert git(repo, 'show-ref') == before_refs and (repo / '.git/index').read_bytes() == before_index
        rejected(lambda: qualify(root, 'daily', '2026-12-24T00:00:00Z', '2026-12-24T01:00:00Z', SCOPE, PRIOR))
        rejected(lambda: qualify(root, 'daily', CHECKED, CHECKED, '0'*64, PRIOR))
        rejected(lambda: qualify(root, 'daily', CHECKED, CHECKED, SCOPE, PATH))
        rejected(lambda: qualify(root, 'other', *args))
        (root / 'data/samrad_latest.json').write_bytes(latest + b' ')
        rejected(lambda: qualify(root, 'daily', *args))
        (root / 'data/samrad_latest.json').write_bytes(latest)
        (root / PATH).write_bytes(snapshot.read_bytes() + b' ')
        rejected(lambda: qualify(root, 'daily', *args))
        shutil.copyfile(snapshot, root / PATH)
        mp = root / 'data/samrad_latest_manifest.json'
        m = json.loads(mp.read_bytes()); m['completeness_status'] = 'partial_or_unknown'; mp.write_text(json.dumps(m))
        rejected(lambda: qualify(root, 'daily', *args))
        shutil.copyfile(manifest, mp)
        p = root / 'data/samrad_latest.json'; p.unlink(); p.symlink_to(snapshot.resolve())
        rejected(lambda: qualify(root, 'daily', *args))
        print(json.dumps({'status':'PASS', 'routes':2, 'negative_cases':8, 'exact_objects':3,
                          'prior_path':PRIOR, 'local_writer_added':append['added'], 'refs_index_unchanged':True,
                          'publication_authorized':False}, sort_keys=True))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--manifest', type=Path, required=True)
    p.add_argument('--snapshot', type=Path, required=True)
    p.add_argument('--previous', type=Path, required=True)
    a = p.parse_args(); replay(a.manifest, a.snapshot, a.previous)
