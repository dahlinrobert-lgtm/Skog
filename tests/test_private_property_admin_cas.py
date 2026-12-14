import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from scripts.private_property_admin_intent import body, issue
from scripts.private_property_admin_cas import apply
from scripts.private_property_issuer_lifecycle import fingerprint, change_issuer
from scripts.private_property_ed25519_ledger import provision, accept
from scripts.private_property_ed25519_pin import issue as sign_pin


def public(key):
    return key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)


class AdminCASTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "ledger"
        self.admin = Ed25519PrivateKey.generate()
        self.old = Ed25519PrivateKey.generate()
        self.new = Ed25519PrivateKey.generate()
        self.id = "a"*64
        provision(self.path, trusted_key=public(self.old), admin_key=public(self.admin), ledger_id=self.id)

    def signed(self, epoch, current, replacement, action, generation=0):
        return issue(body(self.id, epoch, generation,
                          fingerprint(public(current)) if current else None,
                          fingerprint(public(replacement)) if replacement else None,
                          action), private_key=self.admin)

    def apply(self, envelope, replacement=None):
        return apply(self.path, envelope, trusted_admin=public(self.admin),
                     ledger_id=self.id, replacement=public(replacement) if replacement else None)

    def state(self):
        with sqlite3.connect(self.path) as db:
            return tuple(db.execute(q).fetchall() for q in (
                "SELECT * FROM admin_state", "SELECT * FROM issuer",
                "SELECT * FROM revoked ORDER BY fingerprint", "SELECT * FROM rotation_floor",
                "SELECT * FROM state"))

    def test_replay_and_legacy_denied(self):
        intent = self.signed(0, self.old, self.new, "rotate")
        self.assertEqual(self.apply(intent, self.new), 1)
        state = self.state()
        with self.assertRaises(ValueError):
            self.apply(intent, self.new)
        with self.assertRaises(ValueError):
            change_issuer(self.path, expected_current=public(self.new))
        self.assertEqual(self.state(), state)

    def test_revoke_recover_and_permanent_denial(self):
        self.apply(self.signed(0, self.old, None, "revoke"))
        state = self.state()
        with self.assertRaises(ValueError):
            self.apply(self.signed(1, None, self.old, "recover"), self.old)
        self.assertEqual(self.state(), state)
        self.assertEqual(self.apply(self.signed(1, None, self.new, "recover"), self.new), 2)
        pin = ("a"*64, "b"*64, "c"*64, "d"*64, "v1")
        self.assertEqual(accept(self.path, sign_pin(pin, 1, private_key=self.new),
                                trusted_key=public(self.new), expected_generation=1), pin)

    def test_generation_change_invalidates_intent(self):
        intent = self.signed(0, self.old, self.new, "rotate")
        pin = ("a"*64, "b"*64, "c"*64, "d"*64, "v1")
        accept(self.path, sign_pin(pin, 1, private_key=self.old),
               trusted_key=public(self.old), expected_generation=1)
        state = self.state()
        with self.assertRaises(ValueError):
            self.apply(intent, self.new)
        self.assertEqual(self.state(), state)

    def test_concurrent_same_intent_only_one_commit(self):
        intent = self.signed(0, self.old, self.new, "rotate")
        def attempt(_):
            try:
                return self.apply(intent, self.new)
            except ValueError:
                return None
        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertCountEqual(list(pool.map(attempt, range(2))), [1, None])

    def test_wrong_admin_or_ledger_preserves_state(self):
        intent = self.signed(0, self.old, self.new, "rotate")
        state = self.state()
        for key, identity in ((public(self.old), self.id), (public(self.admin), "b"*64)):
            with self.assertRaises(ValueError):
                apply(self.path, intent, trusted_admin=key, ledger_id=identity,
                      replacement=public(self.new))
        self.assertEqual(self.state(), state)

    def test_transaction_rolls_back_on_epoch_update_failure(self):
        with sqlite3.connect(self.path) as db:
            db.execute("CREATE TRIGGER reject_epoch BEFORE UPDATE ON admin_state BEGIN SELECT RAISE(ABORT, 'fixture'); END")
        state = self.state()
        with self.assertRaises(sqlite3.IntegrityError):
            self.apply(self.signed(0, self.old, self.new, "rotate"), self.new)
        self.assertEqual(self.state(), state)

    def test_process_exit_before_and_after_admin_commit(self):
        import subprocess
        import sys
        import json
        child = """
import os,sys,json,sqlite3
from scripts.private_property_admin_cas import apply
class ExitConnection(sqlite3.Connection):
    def __exit__(self, kind, value, tb):
        if kind is None and sys.argv[5] == 'before':
            os._exit(73)
        result = super().__exit__(kind,value,tb)
        if kind is None:
            os._exit(73)
        return result
original = sqlite3.connect
def connect(*args, **kwargs):
    kwargs['factory'] = ExitConnection
    return original(*args, **kwargs)
sqlite3.connect = connect
apply(sys.argv[1], json.loads(sys.argv[2]), trusted_admin=bytes.fromhex(sys.argv[3]),
      ledger_id='a'*64, replacement=bytes.fromhex(sys.argv[4]))
"""
        intent = self.signed(0, self.old, self.new, "rotate")
        state = self.state()
        for phase in ("before", "after"):
            result = subprocess.run([sys.executable, "-c", child, str(self.path),
                                     json.dumps(intent), public(self.admin).hex(),
                                     public(self.new).hex(), phase],
                                    capture_output=True, timeout=20)
            self.assertEqual(result.returncode, 73, result.stderr.decode(errors="replace"))
            if phase == "before":
                self.assertEqual(self.state(), state)
        self.assertEqual(self.state()[0][0][1], 1)
        self.assertEqual(self.state()[1], [(fingerprint(public(self.new)),)])
        self.assertEqual(self.state()[2], [(fingerprint(public(self.old)),)])
        with self.assertRaises(ValueError):
            self.apply(intent, self.new)

    def test_managed_serving_rotation_revocation_recovery(self):
        from tests.test_private_property_versioned_index import VersionedIndexTests
        from tests.test_private_property_reference_catalog import query
        from scripts.private_property_streaming_probe import freeze
        from scripts.private_property_sqlite_selective_probe import create_projection
        from scripts.private_property_ed25519_reader import GenerationReader
        fixture = VersionedIndexTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        fixture.publish()
        create_projection(fixture.store)
        pin = freeze(fixture.store)
        def reader(key, generation, admit=False):
            envelope = sign_pin(pin, generation, private_key=key)
            if admit:
                accept(self.path, envelope, trusted_key=public(key), expected_generation=generation)
            result = GenerationReader(self.path, fixture.store, envelope,
                                      trusted_key=public(key), expected_generation=generation)
            self.addCleanup(result.close)
            return result
        old = reader(self.old, 2, True)
        expected = old.search(query(), authorized=True)
        self.assertNotEqual(expected["status"], "blocked")
        self.apply(self.signed(0, self.old, self.new, "rotate", 2), self.new)
        self.assertEqual(old.search(query(), authorized=True)["status"], "blocked")
        self.assertEqual(reader(self.new, 2).search(query(), authorized=True)["status"], "blocked")
        new = reader(self.new, 3, True)
        self.assertEqual(new.search(query(), authorized=True), expected)
        self.apply(self.signed(1, self.new, None, "revoke", 3))
        self.assertEqual(new.search(query(), authorized=True)["status"], "blocked")
        third = Ed25519PrivateKey.generate()
        self.apply(self.signed(2, None, third, "recover", 3), third)
        self.assertEqual(reader(third, 3).search(query(), authorized=True)["status"], "blocked")
        self.assertEqual(reader(third, 4, True).search(query(), authorized=True), expected)
        self.assertEqual(old.search(query(), authorized=True)["status"], "blocked")
        self.assertEqual(new.search(query(), authorized=True)["status"], "blocked")

    def test_inflight_read_holds_ledger_lock_until_lookup_finishes(self):
        from threading import Event
        from unittest.mock import patch
        from tests.test_private_property_versioned_index import VersionedIndexTests
        from tests.test_private_property_reference_catalog import query
        from scripts.private_property_streaming_probe import freeze
        from scripts.private_property_sqlite_selective_probe import create_projection
        from scripts.private_property_ed25519_reader import GenerationReader
        fixture = VersionedIndexTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        fixture.publish()
        create_projection(fixture.store)
        pin = freeze(fixture.store)
        envelope = sign_pin(pin, 2, private_key=self.old)
        accept(self.path, envelope, trusted_key=public(self.old), expected_generation=2)
        entered, release, attempted = Event(), Event(), Event()
        intent = self.signed(0, self.old, None, "revoke", 2)
        original = sqlite3.connect
        class ObservedConnection(sqlite3.Connection):
            def execute(connection, sql, *args):
                if sql == "BEGIN IMMEDIATE":
                    attempted.set()
                return super().execute(sql, *args)
        def revoke():
            def connect(*args, **kwargs):
                kwargs["factory"] = ObservedConnection
                return original(*args, **kwargs)
            with patch("scripts.private_property_admin_cas.sqlite3.connect", side_effect=connect):
                return self.apply(intent)
        def read():
            reader = GenerationReader(self.path, fixture.store, envelope,
                                      trusted_key=public(self.old), expected_generation=2)
            try:
                search = reader.reader.search
                def paused(*args, **kwargs):
                    entered.set()
                    if not release.wait(4):
                        raise AssertionError("lookup release timeout")
                    return search(*args, **kwargs)
                with patch.object(reader.reader, "search", side_effect=paused):
                    return reader.search(query(), authorized=True)
            finally:
                reader.close()
        with ThreadPoolExecutor(max_workers=2) as pool:
            reading = pool.submit(read)
            try:
                self.assertTrue(entered.wait(4))
                # Independent zero-timeout writer proves the actual SQLite lock.
                with original(self.path, timeout=0) as probe:
                    with self.assertRaisesRegex(sqlite3.OperationalError, "locked"):
                        probe.execute("BEGIN IMMEDIATE")
                revoking = pool.submit(revoke)
                self.assertTrue(attempted.wait(4))
                self.assertFalse(revoking.done())
            finally:
                release.set()
            self.assertNotEqual(reading.result(timeout=8)["status"], "blocked")
            self.assertEqual(revoking.result(timeout=8), 1)
        reader = GenerationReader(self.path, fixture.store, envelope,
                                  trusted_key=public(self.old), expected_generation=2)
        self.addCleanup(reader.close)
        self.assertEqual(reader.search(query(), authorized=True)["status"], "blocked")

    def test_manipulated_signed_revocation_preserves_all_state(self):
        intent = self.signed(0, self.old, None, "revoke")
        signature = intent["signature"]
        intent["signature"] = ("0" if signature[0] != "0" else "1") + signature[1:]
        before = self.state()
        with self.assertRaises(ValueError):
            self.apply(intent)
        self.assertEqual(self.state(), before)

    def test_revoke_first_cross_process_and_reader_timeout(self):
        import json
        import subprocess
        import sys
        from contextlib import closing
        from unittest.mock import patch
        from tests.test_private_property_versioned_index import VersionedIndexTests
        from tests.test_private_property_reference_catalog import query
        from scripts.private_property_streaming_probe import freeze
        from scripts.private_property_sqlite_selective_probe import create_projection
        from scripts.private_property_ed25519_reader import GenerationReader
        fixture = VersionedIndexTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        fixture.publish()
        create_projection(fixture.store)
        pin = freeze(fixture.store)
        envelope = sign_pin(pin, 2, private_key=self.old)
        accept(self.path, envelope, trusted_key=public(self.old), expected_generation=2)
        def reader():
            result = GenerationReader(self.path, fixture.store, envelope,
                                      trusted_key=public(self.old), expected_generation=2)
            self.addCleanup(result.close)
            return result
        self.assertNotEqual(reader().search(query(), authorized=True)["status"], "blocked")
        intent = self.signed(0, self.old, None, "revoke", 2)
        child = """
import json,sqlite3,sys
from scripts.private_property_admin_cas import apply
class Paused(sqlite3.Connection):
    def __exit__(self, kind, value, tb):
        if kind is None:
            print("ready", flush=True)
            if sys.stdin.readline().strip() != "commit":
                raise RuntimeError("abort fixture")
        return super().__exit__(kind,value,tb)
original=sqlite3.connect
def connect(*args, **kwargs):
    kwargs["factory"]=Paused
    return original(*args, **kwargs)
sqlite3.connect=connect
print(apply(sys.argv[1],json.loads(sys.argv[2]),trusted_admin=bytes.fromhex(sys.argv[3]),
            ledger_id="a"*64),flush=True)
"""
        import queue
        import threading
        proc = subprocess.Popen([sys.executable, "-c", child, str(self.path),
                                 json.dumps(intent), public(self.admin).hex()],
                                stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, text=True)
        lines = queue.Queue()
        def collect():
            for line in proc.stdout:
                lines.put(line.strip())
        thread = threading.Thread(target=collect, daemon=True)
        thread.start()
        original = sqlite3.connect
        try:
            self.assertEqual(lines.get(timeout=10), "ready")
            with closing(original(self.path, timeout=0)) as probe:
                with self.assertRaisesRegex(sqlite3.OperationalError, "locked"):
                    probe.execute("BEGIN IMMEDIATE")
            timed = reader()
            def short_connect(*args, **kwargs):
                kwargs["timeout"] = 0.05
                return original(*args, **kwargs)
            with patch("scripts.private_property_ed25519_reader.sqlite3.connect", side_effect=short_connect):
                with patch.object(timed.reader, "search", side_effect=AssertionError("lookup must not run")):
                    self.assertEqual(timed.search(query(), authorized=True)["status"], "blocked")
            proc.stdin.write("commit\n")
            proc.stdin.flush()
            self.assertEqual(lines.get(timeout=10), "1")
            self.assertEqual(proc.wait(timeout=10), 0)
            self.assertEqual(reader().search(query(), authorized=True)["status"], "blocked")
            self.assertEqual(self.state()[1], [])
        finally:
            if proc.poll() is None:
                proc.kill()
            proc.wait(timeout=10)
            thread.join(timeout=5)
            for stream in (proc.stdin, proc.stdout, proc.stderr):
                stream.close()

    def test_admin_lock_timeout_does_not_consume_intent(self):
        from contextlib import closing
        from unittest.mock import patch
        intent = self.signed(0, self.old, None, "revoke")
        before = self.state()
        original = sqlite3.connect
        def short_connect(*args, **kwargs):
            kwargs["timeout"] = 0.05
            return original(*args, **kwargs)
        with closing(original(self.path)) as holder:
            holder.execute("BEGIN IMMEDIATE")
            with patch("scripts.private_property_admin_cas.sqlite3.connect", side_effect=short_connect):
                with self.assertRaisesRegex(sqlite3.OperationalError, "locked"):
                    self.apply(intent)
        self.assertEqual(self.state(), before)
        self.assertEqual(self.apply(intent), 1)

    def test_managed_multiprocess_load_matrix(self):
        import json
        import multiprocessing as mp
        import time
        from tests.test_private_property_versioned_index import VersionedIndexTests
        from tests.test_private_property_reference_catalog import query
        from scripts.private_property_streaming_probe import freeze
        from scripts.private_property_sqlite_selective_probe import create_projection
        from scripts.private_property_ed25519_reader import GenerationReader
        fixture = VersionedIndexTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        fixture.publish()
        create_projection(fixture.store)
        pin = freeze(fixture.store)
        ctx = mp.get_context("spawn")
        for count in (1, 2, 4, 8):
            with self.subTest(readers=count):
                path = self.path.with_name("load-" + str(count))
                provision(path, trusted_key=public(self.old), admin_key=public(self.admin), ledger_id=self.id)
                envelope = sign_pin(pin, 2, private_key=self.old)
                accept(path, envelope, trusted_key=public(self.old), expected_generation=2)
                reference = GenerationReader(path, fixture.store, envelope,
                                             trusted_key=public(self.old), expected_generation=2)
                try:
                    expected = reference.search(query(), authorized=True)
                    self.assertNotEqual(expected["status"], "blocked")
                finally:
                    reference.close()
                start, committed = ctx.Event(), ctx.Event()
                ready, results = ctx.Queue(), ctx.Queue()
                workers = [ctx.Process(target=_managed_load_worker,
                    args=(path, fixture.root, envelope, public(self.old), expected,
                          start, committed, ready, results)) for _ in range(count)]
                try:
                    for worker in workers:
                        worker.start()
                    for _ in workers:
                        self.assertEqual(ready.get(timeout=30), "ready")
                    t0 = time.monotonic()
                    start.set()
                    for _ in workers:
                        self.assertEqual(ready.get(timeout=30), "active")
                    admin_start = time.monotonic()
                    self.assertEqual(apply(path, self.signed(0, self.old, None, "revoke", 2),
                                           trusted_admin=public(self.admin), ledger_id=self.id), 1)
                    admin_ms = (time.monotonic() - admin_start) * 1000
                    committed.set()
                    reports = [results.get(timeout=30) for _ in workers]
                    elapsed = time.monotonic() - t0
                    for report in reports:
                        self.assertEqual(report["unexpected"], 0, report)
                        self.assertEqual(report["post_commit_blocked"], 5, report)
                        self.assertGreater(report["successful"], 0, report)
                    samples = sorted(x for report in reports for x in report["latencies_ms"])
                    waits = sorted(x for report in reports for x in report["lock_wait_ms"])
                    def p95(values):
                        return values[max(0, (95 * len(values) + 99)//100 - 1)] if values else None
                    print("MANAGED_LOAD " + json.dumps(dict(
                        readers=count, elapsed_s=elapsed, revoke_ms=admin_ms,
                        attempts_per_s=len(samples)/elapsed, p95_ms=p95(samples),
                        lock_wait_p95_ms=p95(waits),
                        successful=sum(x["successful"] for x in reports),
                        blocked=sum(x["blocked"] for x in reports),
                        lock_timeouts=sum(x["lock_timeouts"] for x in reports),
                        post_commit_blocked=5*count)), flush=True)
                finally:
                    start.set()
                    committed.set()
                    for worker in workers:
                        if worker.pid is not None:
                            worker.join(timeout=10)
                            if worker.is_alive():
                                worker.kill()
                                worker.join(timeout=5)
                    ready.close()
                    results.close()
                self.assertTrue(all(w.exitcode == 0 for w in workers))


def _managed_load_worker(path, root, envelope, key, expected, start, committed, ready, results):
    import time
    from unittest.mock import patch
    from scripts.private_property_versioned_index import SyntheticIndexStore
    from scripts.private_property_ed25519_reader import GenerationReader
    from scripts.private_property_reusable_snapshot_probe import blocked
    from tests.test_private_property_reference_catalog import query
    reader = GenerationReader(path, SyntheticIndexStore(root), envelope,
                              trusted_key=key, expected_generation=2)
    report = dict(successful=0, blocked=0, unexpected=0, post_commit_blocked=0,
                  latencies_ms=[], lock_wait_ms=[], lock_timeouts=0)
    original = sqlite3.connect
    class Measured(sqlite3.Connection):
        def execute(self, sql, *args):
            if sql != "BEGIN IMMEDIATE":
                return super().execute(sql, *args)
            t = time.monotonic()
            try:
                return super().execute(sql, *args)
            except sqlite3.OperationalError as exc:
                if "locked" in str(exc):
                    report["lock_timeouts"] += 1
                raise
            finally:
                report["lock_wait_ms"].append((time.monotonic()-t)*1000)
    def connect(*args, **kwargs):
        kwargs["factory"] = Measured
        return original(*args, **kwargs)
    def attempt():
        t = time.monotonic()
        value = reader.search(query(), authorized=True)
        report["latencies_ms"].append((time.monotonic()-t)*1000)
        if value == expected:
            report["successful"] += 1
        elif value == blocked():
            report["blocked"] += 1
        else:
            report["unexpected"] += 1
        return value
    try:
        with patch("scripts.private_property_ed25519_reader.sqlite3.connect", side_effect=connect):
            ready.put("ready")
            if not start.wait(30):
                raise RuntimeError("start timeout")
            attempt()
            ready.put("active")
            deadline = time.monotonic()+15
            while not committed.is_set() and time.monotonic() < deadline:
                attempt()
            if not committed.wait(20):
                raise RuntimeError("commit timeout")
            for _ in range(5):
                if attempt() == blocked():
                    report["post_commit_blocked"] += 1
            results.put(report)
    finally:
        reader.close()
