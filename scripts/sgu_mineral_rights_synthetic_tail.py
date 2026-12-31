"""MRR-006a4: synthetic, separately pinned checkpoint-tail recovery."""
from contextlib import closing
import json
from pathlib import Path
import statistics
import tempfile
import time

from scripts import sgu_mineral_rights_synthetic_commit as s

c, d = s.c, s.d
need = c.need
SCHEMA = "mrr006a4-synthetic-tail-v1"
FIELDS = {"schema", "mode", "pins_sha256", "checkpoint", "checkpoint_frame",
          "checkpoint_head", "checkpoint_previous", "checkpoint_accepted",
          "target", "target_head", "target_accepted_index", "target_accepted_sha256"}


def _scope(mode, pins, target):
    s._pins(pins)
    need(mode in s.MODES and type(target) is int and 0 <= target < len(pins),
         "tail scope")


def _rows(db, start, end):
    args = (start, end)
    count, largest = db.execute(
        "SELECT count(*), coalesce(max(length(frame)),0) FROM attempts WHERE seq BETWEEN ? AND ?", args
    ).fetchone()
    need(count == end-start+1 and 0 < largest <= c.MAX_FRAME, "tail bounds")
    return db.execute(
        "SELECT seq,prev,commit_sha,source_pin,frame FROM attempts WHERE seq BETWEEN ? AND ? ORDER BY seq",
        args).fetchall()


def prepare_manifest(path, mode, pins, expected_head, target):
    """Full audit and manifest creation in one read transaction; pin externally.

    The synthetic caller must retain the resulting digest separately from the DB.
    This does not authenticate a custodian or establish durable independent storage.
    """
    _scope(mode, pins, target)
    need(d._sha(expected_head), "full head pin")
    with closing(s._connect(path)) as db:
        db.execute("BEGIN")
        try:
            s._audit(db, mode, pins, expected_head)
            accepted = 0
            checkpoint = last = None
            for i, prev, head, pin, blob in _rows(db, 0, target):
                frame = c._decode(c._unzip(blob))
                if frame["kind"] in ("checkpoint", "delta"):
                    accepted += 1
                    last = i
                if frame["kind"] == "checkpoint":
                    checkpoint = dict(checkpoint=i, checkpoint_frame=c.sha(blob),
                                      checkpoint_head=head, checkpoint_previous=prev,
                                      checkpoint_accepted=accepted)
            need(checkpoint is not None, "no accepted checkpoint")
            return d._raw(dict(schema=SCHEMA, mode=mode,
                               pins_sha256=c.sha(d._raw(list(pins))), **checkpoint,
                               target=target, target_head=head,
                               target_accepted_index=last, target_accepted_sha256=pins[last]))
        finally:
            db.execute("ROLLBACK")


def restore_tail(path, mode, pins, manifest_raw, manifest_sha256):
    """Verify anchored suffix only, never assert full-prefix or current-pointer health."""
    need(type(manifest_raw) is bytes and 0 < len(manifest_raw) <= c.MAX_ANCHOR
         and d._sha(manifest_sha256) and c.sha(manifest_raw) == manifest_sha256, "manifest pin")
    m = c._decode(manifest_raw)
    need(type(m) is dict and set(m) == FIELDS and m["schema"] == SCHEMA
         and m["mode"] == mode, "manifest schema")
    _scope(mode, pins, m["target"])
    start, end = m["checkpoint"], m["target"]
    count, last = m["checkpoint_accepted"], m["target_accepted_index"]
    need(type(start) is int and type(count) is int and type(last) is int
         and 0 <= start <= last <= end and 1 <= count <= start+1
         and all(d._sha(m[k]) for k in ("checkpoint_frame", "checkpoint_head",
                 "checkpoint_previous", "target_head", "target_accepted_sha256", "pins_sha256"))
         and m["pins_sha256"] == c.sha(d._raw(list(pins)))
         and m["target_accepted_sha256"] == pins[last], "manifest scope")
    with closing(s._connect(path)) as db:
        db.execute("BEGIN")
        try:
            need(db.execute("SELECT id,mode FROM meta").fetchall() == [(1, mode)], "mode")
            rows = _rows(db, start, end)
            previous_head = m["checkpoint_previous"]
            previous = None
            accepted = count
            latest_index = start
            total = 0
            for expected, (i, prev, head, pin, blob) in enumerate(rows, start):
                need(i == expected and prev == previous_head and pin == pins[i]
                     and type(blob) is bytes and 0 < len(blob) <= c.MAX_FRAME
                     and head == s._head(mode, i, prev, pin, blob), "tail chain")
                total += len(blob)
                frame = c._decode(c._unzip(blob))
                need(type(frame) is dict and set(frame) == {"index", "kind", "receipt", "payload"}
                     and type(frame["index"]) is int and frame["index"] == i, "tail frame")
                kind = frame["kind"]
                if i == start:
                    need(kind == "checkpoint" and c.sha(blob) == m["checkpoint_frame"]
                         and head == m["checkpoint_head"] and type(frame["payload"]) is str,
                         "checkpoint anchor")
                    current = frame["payload"].encode("utf-8")
                    need(c.sha(current) == pin, "checkpoint input pin")
                    # Disposition against the unseen predecessor is established by prior full audit.
                    need(d.compare(None, current)["result"] == "BASELINE", "checkpoint observation")
                    previous = current
                else:
                    if kind in ("hold", "checkpoint"):
                        need(type(frame["payload"]) is str, "tail payload")
                        current = frame["payload"].encode("utf-8")
                    elif kind == "replay":
                        need(frame["payload"] is None, "replay payload")
                        current = previous
                    elif kind == "delta":
                        need(type(frame["receipt"]) is dict, "delta receipt")
                        receipt = {k: v for k, v in frame["receipt"].items() if k != "change_counts"}
                        receipt["delta"] = frame["payload"]
                        current = d.replay(previous, receipt, pin)
                    else:
                        raise ValueError("tail kind")
                    need(type(current) is bytes and 0 < len(current) <= d.MAX_BYTES
                         and c.sha(current) == pin, "tail input pin")
                    receipt = d.compare(previous, current)
                    need(d._raw(c._frame(i, accepted, mode, current, receipt)) == d._raw(frame),
                         "tail equivalence")
                    if receipt["result"] in ("BASELINE", "DELTA"):
                        accepted += 1
                        previous, latest_index = current, i
                previous_head = head
            need(previous_head == m["target_head"] and latest_index == last
                 and c.sha(previous) == m["target_accepted_sha256"], "target anchor")
            return dict(latest=previous, target_attempt=current, head=previous_head,
                        accepted_index=latest_index, accepted_count=accepted,
                        frames_read=len(rows), compressed_bytes_read=total,
                        full_prefix_verified=False, current_pointer_verified=False,
                        production_authorized=False)
        finally:
            db.execute("ROLLBACK")


def benchmark(count=120, days=35, churn_per_mille=40):
    attempts = c.generated(count, days, churn_per_mille)
    pins = tuple(map(c.sha, attempts))
    modes = {}
    for mode in s.MODES:
        with tempfile.TemporaryDirectory(prefix=s.PREFIX) as folder:
            path = s.create(folder, mode)
            journal = Path(str(path)+"-journal")
            samples = []
            def sample(stage):
                if stage == "before_commit":
                    samples.append((path.stat().st_size, journal.stat().st_size if journal.exists() else 0))
            head = s.GENESIS
            for i, current in enumerate(attempts):
                head = s._append(path, mode, pins[:i], head, current, pins[i], sample)["head"]
                sample("before_commit")  # also sample committed size
            manifest = prepare_manifest(path, mode, pins, head, len(pins)-1)
            pin = c.sha(manifest)
            full_ms, tail_ms = [], []
            for _ in range(3):
                start = time.perf_counter()
                full = s.audit(path, mode, pins, head)
                full_ms.append((time.perf_counter()-start)*1000)
                start = time.perf_counter()
                tail = restore_tail(path, mode, pins, manifest, pin)
                tail_ms.append((time.perf_counter()-start)*1000)
                need(full["restored"] == attempts and tail["latest"] == full["latest"]
                     and tail["target_attempt"] == attempts[-1]
                     and tail["accepted_count"] == full["accepted_count"], "exact recovery")
            with closing(s._connect(path)) as db:
                compressed, = db.execute("SELECT sum(length(frame)) FROM attempts").fetchone()
            modes[mode] = dict(db_bytes=path.stat().st_size,
                               sampled_max_journal_bytes=max(j for _, j in samples),
                               sampled_max_db_plus_journal_bytes=max(a+b for a,b in samples),
                               full_frames=len(pins), full_compressed_bytes=compressed,
                               tail_frames=tail["frames_read"], tail_compressed_bytes=tail["compressed_bytes_read"],
                               manifest_bytes=len(manifest), full_median_ms=round(statistics.median(full_ms), 3),
                               tail_median_ms=round(statistics.median(tail_ms), 3), exact_recovery=True)
    return dict(synthetic_initial_rows=count, nominal_days=days, churn_per_mille=churn_per_mille,
                attempts=len(pins), modes=modes, actual_storage_verified=False,
                production_authorized=False, samples_are_not_peak_quota=True)


if __name__ == "__main__":
    print(json.dumps(benchmark(), sort_keys=True))
