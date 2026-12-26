"""Offline-only; fake transport or inert child scripts. No provider or workflow."""
import ast
import base64
import hashlib
import io
import json
import os
from pathlib import Path
import runpy
import stat
import subprocess
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).parent
A = runpy.run_path(str(ROOT / "pm035-private-metadata-runner.py"))
R = runpy.run_path(str(ROOT / "pm035-private-metadata-runner-render.py"))
C = runpy.run_path(str(ROOT / "pm035-private-metadata-custody.py"))
REV = "a" * 40


def context():
    return {**A["SCOPE_ENV"], "PM_HEAD": REV, "PM_WORKFLOW_SHA": REV,
            "PM_CONFIRM": "RUN-METADATA-ONLY:" + REV,
            "RUNNER_OS": "Linux", "RUNNER_ARCH": "X64", "RUNNER_ENVIRONMENT": "github-hosted"}


def host():
    return {"system": "Linux", "machine": "x86_64", "distribution": "ubuntu",
            "release": "24.04", "python": (3, 12)}


def sources():
    return {n: (ROOT / n).read_bytes() for n in A["PINS"]}


def full():
    data = {n: ("SYNTHETIC:" + n).encode() for n in A["LIMITS"]}
    data[A["PREFIX"][0]] = json.dumps({
        "scope": A["SCOPE"], "max_gets": 5, "max_bytes_each": 2097152,
        "outer_deadline_seconds": 120}).encode()
    data["summary.json"] = json.dumps({
        "decision": "CONSISTENT_METADATA_ONLY", "attempts": 5,
        "index_digest": "sha256:" + A["sha"](data["index.json"]),
        "manifest_digest": "sha256:" + A["sha"](data["manifest.json"]),
        "release_tag": "v1.66.0",
        **{k: False for k in ("source_authenticity_verified", "signature_verified",
                             "support_status_verified", "package_bytes_verified",
                             "acquisition_authorized", "browser_authorized")}
    }).encode()
    return data


def write_receipts(path, data):
    path.mkdir(mode=0o700)
    for n, b in data.items():
        (path / n).write_bytes(b)


class RunnerTests(unittest.TestCase):
    def setUp(self):
        self.mask = os.umask(0o077)
        self.addCleanup(os.umask, self.mask)
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.output = self.root / "output"
        self.output.touch()
        self.env = {**context(), "RUNNER_TEMP": str(self.root),
                    "GITHUB_OUTPUT": str(self.output)}

    def test_exact_reuse(self):
        for key in ("PINS", "PREFIX", "SUMMARY", "LIMITS", "MAX_TOTAL", "TARGET"):
            self.assertEqual(A[key], C[key])
        self.assertEqual(C["plan"](sources())["decision"], "HOLD")
        A["validate_sources"](sources())

    def test_invocation_mutations(self):
        self.assertEqual(A["validate_context"](context()), REV)
        for key in A["SCOPE_ENV"]:
            with self.subTest(key=key):
                bad = context()
                bad[key] = "incorrect"
                with self.assertRaises(ValueError):
                    A["validate_context"](bad)
        for key, value in (("PM_CONFIRM", "DO-NOT-RUN"), ("PM_HEAD", "a" * 39),
                           ("PM_WORKFLOW_SHA", "b" * 40),
                           ("PM_CONFIRM", "RUN-METADATA-ONLY:" + "b" * 40)):
            with self.subTest(key=key, value=value):
                with self.assertRaises(ValueError):
                    A["validate_context"]({**context(), key: value})

    def test_host_mutations(self):
        A["verify_host"](context(), host(), 1)
        for key, value in host().items():
            with self.subTest(key=key):
                with self.assertRaises(ValueError):
                    A["verify_host"](context(), {**host(), key: "wrong"}, 1)
        for key in ("RUNNER_OS", "RUNNER_ARCH", "RUNNER_ENVIRONMENT"):
            with self.assertRaises(ValueError):
                A["verify_host"]({**context(), key: "wrong"}, host(), 1)
        for key in A["BLOCK_ENV"]:
            with self.assertRaises(ValueError):
                A["verify_host"]({**context(), key.upper(): "present"}, host(), 1)
        with self.assertRaises(ValueError):
            A["verify_host"](context(), host(), 0)

    def test_source_pins(self):
        data = sources()
        payload = {n: base64.b64encode(b).decode() for n, b in data.items()}
        self.assertEqual(A["decode_sources"](payload), data)
        for name in data:
            with self.subTest(name=name):
                with self.assertRaises(ValueError):
                    A["validate_sources"]({**data, name: b"!" + data[name][1:]})
                altered = {**payload, name: payload[name][:-1] + "!"}
                with self.assertRaises(ValueError):
                    A["decode_sources"](altered)
        for altered in ({}, {**data, "extra.py": b"x"}):
            with self.assertRaises(ValueError):
                A["validate_sources"](altered)

    def test_full_archive_exact_and_no_authority(self):
        data = full()
        raw, state = A["pack"](data, 0)
        self.assertEqual(state, "CONSISTENT_METADATA_ONLY")
        self.assertEqual(raw, A["pack"](dict(reversed(list(data.items()))), 0)[0])
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            self.assertEqual(set(z.namelist()), {*data, A["MANIFEST"]})
            self.assertTrue(all(z.read(n) == b for n, b in data.items()))
            self.assertIsNone(z.testzip())
            manifest = json.loads(z.read(A["MANIFEST"]))
            self.assertEqual(manifest["decision"], "HOLD")
            self.assertFalse(manifest["acquisition_authorized"])
            self.assertFalse(manifest["browser_authorized"])
            self.assertFalse(manifest["custody_readback_verified"])
            self.assertEqual(manifest["files"], {
                n: {"bytes": len(b), "sha256": hashlib.sha256(b).hexdigest()}
                for n, b in data.items()})

    def test_partial_prefixes_even_fake_success_hold(self):
        data = full()
        for count in range(1, len(A["PREFIX"]) + 1):
            for include in (False, True):
                partial = {n: data[n] for n in A["PREFIX"][:count]}
                if include:
                    partial[A["SUMMARY"]] = b'{"decision":"HOLD"}'
                with self.subTest(count=count, include=include):
                    raw, state = A["pack"](partial, 0)
                    self.assertEqual(state, "HOLD")
                    with zipfile.ZipFile(io.BytesIO(raw)) as z:
                        self.assertTrue(all(z.read(n) == b for n, b in partial.items()))
        for code in (2, None, -9, True):
            self.assertEqual(A["pack"](data, code)[1], "HOLD")

    def test_malformed_summary_no_promotion(self):
        data = full()
        summary = json.loads(data["summary.json"])
        for patch in ({"attempts": 4}, {"attempts": True}, {"browser_authorized": True},
                      {"manifest_digest": "sha256:" + "0" * 64}, {"extra": True},
                      {"release_tag": "v0.0.0"}):
            altered = {**data, "summary.json": json.dumps({**summary, **patch}).encode()}
            self.assertEqual(A["pack"](altered, 0)[1], "HOLD")
        for raw in (b"not json", b'{"decision":"HOLD","decision":"CONSISTENT_METADATA_ONLY"}'):
            self.assertEqual(A["pack"]({**data, "summary.json": raw}, 0)[1], "HOLD")

    def test_inventory_flat_prefix(self):
        path = self.root / "receipt"
        data = {A["PREFIX"][0]: b"opaque", A["PREFIX"][1]: b"opaque2"}
        write_receipts(path, data)
        self.assertEqual(A["inventory"](path), data)
        (path / "extra").write_bytes(b"bad")
        with self.assertRaises(ValueError):
            A["inventory"](path)

    def test_invalid_archive_shapes(self):
        for data in ({}, {"summary.json": b"x"}, {"index.json": b"x"},
                     {A["PREFIX"][0]: b"x", A["PREFIX"][2]: b"x"},
                     {A["PREFIX"][0]: b""},
                     {A["PREFIX"][0]: b"x" * 4097},
                     {A["PREFIX"][0]: b"x", "../x": b"bad"}):
            with self.assertRaises(ValueError):
                A["pack"](data, 2)

    def test_symlink_hardlink_fifo_and_mode_rejected(self):
        d = self.root / "receipt"
        d.mkdir(mode=0o700)
        p = d / A["PREFIX"][0]
        other = self.root / "other"
        other.write_bytes(b"opaque")
        for method in (lambda: p.symlink_to(other), lambda: os.link(other, p),
                       lambda: os.mkfifo(p, 0o600),
                       lambda: (p.write_bytes(b"x"), p.chmod(0o644))):
            method()
            with self.assertRaises((OSError, ValueError)):
                A["inventory"](d)
            p.unlink()
        d.chmod(0o755)
        with self.assertRaises(ValueError):
            A["inventory"](d)

    def test_exact_limit_and_above(self):
        data = {n: b"x" * limit for n, limit in A["LIMITS"].items()}
        raw, state = A["pack"](data, 2)
        self.assertLessEqual(len(raw), A["MAX_ZIP"])
        self.assertEqual(state, "HOLD")
        data["index.json"] += b"x"
        with self.assertRaises(ValueError):
            A["pack"](data, 2)

    def test_stage_fake_transport_preserves_partial(self):
        def fake(src, dest):
            self.assertEqual({p.name: p.read_bytes() for p in src.iterdir()}, sources())
            write_receipts(dest, {A["PREFIX"][0]: b"PARTIAL"})
            return 2
        state = A["stage"](sources(), self.env, lambda e: None, fake)
        self.assertEqual(state, "HOLD")
        outputs = dict(x.split("=", 1) for x in self.output.read_text().splitlines())
        self.assertEqual(outputs["packaged"], "true")
        self.assertEqual(outputs["transport"], "HOLD")
        path = Path(outputs["path"])
        self.assertEqual(path.parent.parent, self.root)
        with zipfile.ZipFile(path) as z:
            self.assertEqual(z.read(A["PREFIX"][0]), b"PARTIAL")

    def test_pretransport_denials(self):
        def forbidden(*args):
            self.fail("transport was called")
        for env, check, data in (
            ({**self.env, "PM_RUN": "2"}, lambda e: None, sources()),
            (self.env, lambda e: A["verify_host"](e, host(), 0), sources()),
            (self.env, lambda e: None, {}),
            ({**self.env, "GITHUB_OUTPUT": str(self.root / "missing")}, lambda e: None, sources()),
        ):
            with self.assertRaises((OSError, ValueError)):
                A["stage"](data, env, check, forbidden)
        self.assertEqual(self.output.read_bytes(), b"")

    def test_unexpected_partial_no_upload_output(self):
        def fake(src, dest):
            write_receipts(dest, {"index.json": b"not a prefix"})
            return 2
        with self.assertRaises(ValueError):
            A["stage"](sources(), self.env, lambda e: None, fake)
        self.assertEqual(self.output.read_bytes(), b"")

    def test_inert_child_and_timeout(self):
        # Deliberately fake child at the fixed name, not real transport.
        d = self.root / "src"
        d.mkdir()
        target = d / "pm035-playwright-metadata-transport.py"
        target.write_text("import os,sys\nassert 'PM_CONFIRM' not in os.environ\n"
                          "assert set(os.environ) <= {'PATH','LANG','HOME','TMPDIR','LC_CTYPE'}\n"
                          "print('not logged')\nsys.exit(2)\n")
        self.assertEqual(A["run_transport"](d, self.root / "unused", 3), 2)
        target.write_text("import time\ntime.sleep(10)\n")
        self.assertIsNone(A["run_transport"](d, self.root / "unused", 0.1))

    def test_rendered_exact_inert_and_bootstrap_pins(self):
        text = R["render"]()
        self.assertEqual(text, (ROOT / R["CANDIDATE"]).read_text())
        self.assertTrue(text.startswith("# INERT REVIEW FIXTURE ONLY."))
        self.assertIn("permissions: {}", text)
        self.assertIn("timeout-minutes: 5", text)
        self.assertIn("archive: false", text)
        self.assertEqual(text.count("uses:"), 1)
        self.assertIn("actions/upload-artifact@" + A["UPLOAD_PIN"], text)
        self.assertNotIn("actions/checkout", text)
        self.assertNotIn("push:", text)
        self.assertNotIn("schedule:", text)
        code = text.split("<<'PM035_SEALED_PY'\n", 1)[1].split(
            "          PM035_SEALED_PY\n", 1)[0]
        body = "\n".join(line[10:] for line in code.splitlines())
        parsed = ast.parse(body)  # parse only; never execute candidate
        raw = base64.b64decode(ast.literal_eval(parsed.body[1].value.args[0]))
        self.assertEqual(raw, (ROOT / R["ADAPTER"]).read_bytes())
        self.assertEqual(ast.literal_eval(parsed.body[2].test.comparators[0]),
                         hashlib.sha256(raw).hexdigest())
        payload = ast.literal_eval(parsed.body[-2].value)
        self.assertEqual(A["decode_sources"](payload), sources())
        run = text.split("        run: |\n", 1)[1].split("      - name: Upload", 1)[0]
        shell = "\n".join(line[10:] for line in run.splitlines())
        subprocess.run(["bash", "-n"], input=shell, text=True, check=True)


if __name__ == "__main__":
    unittest.main(verbosity=2)
