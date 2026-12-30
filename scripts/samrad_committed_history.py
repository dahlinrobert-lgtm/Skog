"""Candidate handoff and history reader for one anchored Samråd archive.

No remote operations or live activation. Both producers must share ONE durable
ledger and an independently retained tail/head; a runner-local copy is not CAS.
The caller supplies immutable Git objects and independently trusted pins.
"""
import gzip
import io

from .samrad_archive_custody import PREFIX, git, identity
from .samrad_archive_receipt import (
    MAX_COMPRESSED, MAX_EXPANDED, decode, digest, read_blob, require, sha,
)
from .samrad_archive_writer import archive_only, verify_transition
from .samrad_receipt_ledger import connection, replay, stage_intent
from .samrad_snapshot_reader import read_legacy_baseline, timestamp_name, validate_complete_payload

MAX_HISTORY_ENTRIES = 512
MAX_HISTORY_EXPANDED = 256 * 1024 * 1024


def stage_producer(ledger, seed, scope, expected_tail, observed_head, producer, pins):
    """Common daily/monthly local CAS entry point; no external ref update.

    The caller must independently obtain observed_head. The ledger transaction
    rejects a stale tail/parent or a prior pending intent. Remote ref CAS and
    independent anchor retention are still separate mandatory gates.
    """
    require(producer in ("daily", "monthly"), "unknown producer")
    identity(observed_head)
    require(isinstance(pins, dict) and pins.get("parent") == observed_head,
            "observed protected head differs from intent parent")
    tail = stage_intent(ledger, seed, scope, expected_tail, pins)
    return {"tail": tail, "head": observed_head, "status": "pending_local_only",
            "publication_authorized": False}


def _expand(raw, remaining):
    try:
        with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:
            expanded = stream.read(min(MAX_EXPANDED, remaining) + 1)
    except (OSError, EOFError) as exc:
        raise ValueError("invalid historical gzip") from exc
    require(len(expanded) <= min(MAX_EXPANDED, remaining), "history expanded byte bound")
    return decode(expanded), len(expanded)


def read_committed_history(ledger, reader_repo, seed, scope, expected_tail, observed_head,
                           baseline_data, baseline_pins, observed_at, max_age_seconds):
    """Return all committed rows or HOLD, never a partial history or directory scan.

    baseline_data is the immutable independently pinned legacy pair, not current
    mutable mirrors. A settled ledger is required even for a historical seed.
    Validate every exact one-observation append against the retained receipt
    chain; authenticate pins/HEAD outside this helper. The local Git/SQLite view
    is not a remote transaction or authority to publish/customer-display.
    """
    seed, observed_head = identity(seed), identity(observed_head)
    digest(scope)
    digest(expected_tail)
    require(git(reader_repo, "rev-parse", "HEAD").decode("ascii").strip() == observed_head,
            "reader HEAD mismatch")
    require(git(reader_repo, "cat-file", "-t", seed).strip() == b"commit", "seed is not a commit")
    baseline = read_legacy_baseline(baseline_data, scope, baseline_pins, observed_at, max_age_seconds)
    with connection(ledger) as db:
        db.execute("BEGIN")
        state = replay(db, seed, scope, expected_tail)
        require(state["pending"] is None, "pending intent; committed membership HOLD")
        require(state["head"] == observed_head, "ledger/protected head mismatch")
        start = archive_only(reader_repo, seed)
        baseline_path = PREFIX + baseline["archive"]["name"]
        require(baseline_path == max(start), "legacy baseline does not match seed tip")
        receipts = {}
        previous = seed
        current = start
        for (raw,) in db.execute("SELECT payload FROM events WHERE kind='receipt' ORDER BY seq"):
            receipt = decode(raw)
            path = receipt["path"]
            require(receipt["parent"] == previous and path not in current,
                    "history receipt order mismatch")
            after = verify_transition(reader_repo, previous, receipt["commit"])
            require(set(after) - set(current) == {path} and after[path] == receipt["blob"],
                    "receipt not exact committed membership")
            receipts[path] = receipt
            previous, current = receipt["commit"], after
        require(previous == observed_head and current == archive_only(reader_repo, observed_head),
                "history head/membership mismatch")
        require(0 < len(current) <= MAX_HISTORY_ENTRIES, "history entry bound")
        rows, remaining = [], MAX_HISTORY_EXPANDED
        for path, oid in sorted(current.items()):
            raw = read_blob(reader_repo, oid, MAX_COMPRESSED)
            receipt = receipts.get(path)
            if receipt is not None:
                require(receipt["bytes"] == len(raw) and receipt["snapshot_sha256"] == sha(raw),
                        "receipt archive digest mismatch")
            if path == baseline_path:
                require(baseline["archive"]["sha256"] == sha(raw)
                        and baseline["archive"]["bytes"] == len(raw), "seed baseline bytes mismatch")
            payload, size = _expand(raw, remaining)
            remaining -= size
            checked = payload.get("checked_at")
            require(path == PREFIX + timestamp_name(checked), "historical path/time mismatch")
            if receipt is not None:
                require(receipt["checked_at"] == checked, "receipt observation mismatch")
            validate_complete_payload(payload, checked, scope)
            rows.append((path, payload))
        require(git(reader_repo, "rev-parse", "HEAD").decode("ascii").strip() == observed_head,
                "reader HEAD changed during read")
        return {"rows": rows, "head": observed_head, "tail": expected_tail,
                "seed_count": len(start), "receipt_count": len(receipts),
                "baseline_only": not receipts, "baseline_freshness": baseline["freshness"],
                "publication_authorized": False}
