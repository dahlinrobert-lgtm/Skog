"""Local candidate for a witnessed Git receipt journal. Never pushes or updates refs.

Intent commits retain source and candidate archive commits as extra parents.
First-parent journal is append-only. External witness must authenticate head/tail.
"""
import os
import gzip
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from scripts.samrad_archive_custody import git, identity, archive_entries
from scripts.samrad_archive_writer import verify_transition, archive_only
from scripts.samrad_archive_receipt import (canonical, decode, require, tree_blob, read_blob, digest, sha,
    validate_payload, MAX_MANIFEST, MAX_COMPRESSED, MAX_EXPANDED, PINS)
from scripts.samrad_receipt_ledger import (genesis, initialize, connection, replay, event_digest,
                                           MAX_EVENTS, MAX_EVENT)

GENESIS = 'genesis.json'
MAX_ENVELOPE = MAX_EVENT + 2048


def parents(repo, commit):
    require(git(repo, 'cat-file', '-t', identity(commit)).strip() == b'commit', 'not commit')
    row = git(repo, 'rev-list', '--parents', '-n', '1', commit).decode().split()
    require(row[0] == commit, 'unexpected parent readback')
    return row[1:]


def path_for(seq):
    require(type(seq) is int and 1 <= seq <= MAX_EVENTS, 'journal sequence bound')
    return f'events/{seq:06d}.json'


def create_commit(repo, before, extra, path, raw, *, inherit=True):
    # Local objects only; temporary index. No ref or normal index mutation.
    with TemporaryDirectory(prefix='samrad-receipt-index-') as tmp:
        env = dict(os.environ, GIT_INDEX_FILE=str(Path(tmp) / 'index'))
        if before and inherit:
            git(repo, 'read-tree', before, env=env)
        oid = git(repo, 'hash-object', '-w', '--stdin', env=env, data=raw).decode().strip()
        git(repo, 'update-index', '--add', '--cacheinfo', '100644', oid, path, env=env)
        tree = git(repo, 'write-tree', env=env).decode().strip()
        args = ['commit-tree', tree]
        for p in ([before] if before else []) + extra:
            args += ['-p', identity(p)]
        return git(repo, *args, '-m', 'data(samrad): local receipt journal candidate', env=env).decode().strip()


def bootstrap(repo, seed, scope, *, anchored=False):
    """Detached genesis; optional exact archive-seed parent for connector bootstrap."""
    identity(seed); digest(scope)
    raw = canonical({'schema': 1, 'seed': seed, 'scope_hash': scope, 'tail': genesis(seed, scope)})
    if anchored:
        archive_only(repo, seed)
        return create_commit(repo, seed, [], GENESIS, raw, inherit=False)
    return create_commit(repo, None, [], GENESIS, raw)


def read_event(repo, commit, seq):
    raw = read_blob(repo, tree_blob(repo, commit, path_for(seq)), MAX_ENVELOPE)
    obj = decode(raw)
    require(canonical(obj) == raw and set(obj) == {'seq', 'kind', 'payload', 'prev', 'digest'}
            and type(obj['seq']) is int and obj['seq'] == seq and obj['kind'] in {'intent', 'receipt'}, 'bad event envelope')
    payload = canonical(obj['payload'])
    require(len(payload) <= MAX_EVENT and obj['digest'] == event_digest(seq, obj['kind'], payload, obj['prev']), 'bad event digest')
    return (seq, obj['kind'], payload, obj['prev'], obj['digest']), obj['payload']


def check_intent_objects(repo, value):
    require(set(value) == PINS, 'invalid intent fields')
    source, candidate, path = value['source_commit'], value['commit'], value['path']
    require(not parents(repo, source), 'source handoff must be parentless')
    expected_paths = {path, 'data/samrad_latest.json', 'data/samrad_latest_manifest.json'}
    paths = git(repo, 'ls-tree', '-r', '--name-only', '-z', source).decode().split('\0')[:-1]
    require(set(paths) == expected_paths and len(paths) == 3, 'foreign source handoff paths')
    prior = archive_entries(repo, value['parent'])
    current = verify_transition(repo, value['parent'], candidate)
    require(path > max(prior) and set(current) - set(prior) == {path}, 'unexpected archive append')
    oid = tree_blob(repo, source, path)
    require(current[path] == oid, 'source and archive original differ')
    compressed = read_blob(repo, oid, MAX_COMPRESSED)
    manifest_raw = read_blob(repo, tree_blob(repo, source, 'data/samrad_latest_manifest.json'), MAX_MANIFEST)
    require(sha(compressed) == value['snapshot_sha256'] and sha(manifest_raw) == value['manifest_sha256'], 'intent digest mismatch')
    manifest = decode(manifest_raw)
    require(manifest.get('snapshot') == {'path':path,'bytes':len(compressed),'sha256':sha(compressed)}, 'manifest identity mismatch')
    with gzip.GzipFile(fileobj=io.BytesIO(compressed)) as stream:
        expanded = stream.read(MAX_EXPANDED + 1)
    require(0 < len(expanded) <= MAX_EXPANDED, 'expanded size bound')
    payload = decode(expanded)
    validate_payload(manifest, payload, value)
    latest = read_blob(repo, tree_blob(repo, source, 'data/samrad_latest.json'), MAX_EXPANDED)
    require(latest == (json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False) + '\n').encode(), 'latest rendering mismatch')


def rows_to_db(path, seed, scope, rows, expected_tail):
    initialize(path, seed, scope)  # exclusive, never replaces previous journal
    with connection(path) as db:
        with db:
            db.execute('BEGIN IMMEDIATE')
            db.executemany('INSERT INTO events VALUES (?,?,?,?,?)', rows)
            return replay(db, seed, scope, expected_tail)


def verify(repo, root, head, seed, scope, expected_tail):
    """Verify first-parent path and all event semantics with existing SQLite replay.
    root/head/tail must be independently authenticated; this does not authenticate them.
    """
    identity(root); identity(head); digest(expected_tail)
    root_parents = parents(repo, root)
    require(root_parents in ([], [seed]), 'journal genesis parent not exact archive seed')
    if root_parents:
        archive_only(repo, seed)
    expected = canonical({'schema': 1, 'seed': seed, 'scope_hash': scope, 'tail': genesis(seed, scope)})
    require(read_blob(repo, tree_blob(repo, root, GENESIS), MAX_ENVELOPE) == expected, 'wrong genesis')
    require(git(repo, 'ls-tree', '-r', '--name-only', '-z', root) == b'genesis.json\0', 'foreign genesis paths')
    chain = []; cursor = head
    while cursor != root:
        require(len(chain) < MAX_EVENTS, 'journal history bound')
        p = parents(repo, cursor)
        require(len(p) in (1, 3), 'wrong journal parent count')
        chain.append((cursor, p)); cursor = p[0]
    rows = []
    for seq, (commit, p) in enumerate(reversed(chain), 1):
        row, value = read_event(repo, commit, seq)
        diff = git(repo, 'diff-tree', '--no-commit-id', '-r', '--name-status', '-z', p[0], commit)
        require(diff == b'A\0' + path_for(seq).encode() + b'\0', 'non-append journal transition')
        require(isinstance(value, dict), 'nonobject journal payload')
        if row[1] == 'intent':
            require(len(p) == 3 and p[1:] == [value.get('source_commit'), value.get('commit')], 'intent custody parents mismatch')
            check_intent_objects(repo, value)
        else:
            require(len(p) == 1, 'unexpected receipt custody parents')
            oid = tree_blob(repo, value['commit'], value['path'])
            require(oid == value.get('blob') and int(git(repo, 'cat-file', '-s', oid)) == value.get('bytes'), 'receipt object mismatch')
        rows.append(row)
    with TemporaryDirectory(prefix='samrad-receipt-verify-') as tmp:
        state = rows_to_db(Path(tmp) / 'verify.sqlite', seed, scope, rows, expected_tail)
    return rows, state


def restore(repo, root, head, seed, scope, expected_tail, destination):
    rows, _ = verify(repo, root, head, seed, scope, expected_tail)
    return rows_to_db(destination, seed, scope, rows, expected_tail)


def stage_event(repo, root, prior, seed, scope, witnessed_tail, proposed_tail, journal):
    """Exactly one local event beyond witnessed head; retain its necessary objects."""
    old, _ = verify(repo, root, prior, seed, scope, witnessed_tail)
    with connection(journal) as db:
        db.execute('BEGIN')
        state = replay(db, seed, scope, proposed_tail)
        rows = db.execute('SELECT seq,kind,payload,prev,digest FROM events ORDER BY seq').fetchall()
    require(len(rows) == len(old) + 1 and rows[:-1] == old, 'not exact witnessed prefix plus one event')
    seq, kind, payload, prev, tag = rows[-1]
    obj = decode(payload)
    extra = [obj['source_commit'], obj['commit']] if kind == 'intent' else []
    if kind == 'intent': check_intent_objects(repo, obj)
    require(len(set([prior, *extra])) == len(extra) + 1, 'duplicate journal parents')
    raw = canonical({'seq':seq,'kind':kind,'payload':obj,'prev':prev,'digest':tag})
    require(len(raw) <= MAX_ENVELOPE, 'event envelope bound')
    commit = create_commit(repo, prior, extra, path_for(seq), raw)
    checked, _ = verify(repo, root, commit, seed, scope, proposed_tail)
    require(checked == rows, 'journal candidate readback mismatch')
    return {'journal_commit':commit, 'journal_tail':state['tail'], 'event_seq':seq, 'kind':kind,
            'status':'detached_journal_candidate_only', 'publication_authorized':False}
