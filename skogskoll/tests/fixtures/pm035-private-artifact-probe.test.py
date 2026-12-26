"""Offline fixed archive and local worker rehearsal; no GitHub runtime."""
import importlib.util
import pathlib
import shutil
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).parent


def load(name, file, pin=None):
    p = ROOT / file
    if pin and P.sha(p.read_bytes()) != pin:
        raise ValueError('reviewed input changed')
    spec = importlib.util.spec_from_file_location(name, p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


P = load('probe', 'pm035-private-artifact-probe.py')
C = load('custody', 'pm035-private-metadata-custody.py', P.CUSTODY_PIN)
A = load('archive', 'pm035-private-metadata-archive.py', P.ARCHIVE_PIN)


class ProbeTests(unittest.TestCase):
    def test_exact_fixed_payload(self):
        data = P.archive_bytes()
        self.assertEqual(len(data), 1112)
        self.assertEqual(P.sha(data), 'bf225b0a493e2bb41c2e30ef6b0226fb9c643884ea5cc1f5d10316b04bf66595')
        self.assertEqual(data, P.archive_bytes())
        self.assertEqual(tuple(P.members()), (*C.PREFIX, C.SUMMARY))
        self.assertTrue(all(v.startswith(b'SYNTHETIC-ONLY:') for v in P.members().values()))

    def test_exact_readback_remains_hold(self):
        result = P.verify_bytes(C, A, P.archive_bytes())
        self.assertEqual(result['present_count'], 8)
        self.assertFalse(result['actual_artifact_readback_verified'])
        for k, v in C.hold().items():
            self.assertEqual(result[k], v)

    def test_reject_modified_bytes(self):
        body = P.archive_bytes()
        for raw in (b'', body[:-1], body+b'!', bytes([body[0]^1])+body[1:], bytearray(body), 'not bytes'):
            with self.assertRaises(ValueError):
                P.verify_bytes(C, A, raw)

    def test_exact_inert_workflow_text(self):
        raw = (ROOT / 'pm035-private-artifact-probe.yml.txt').read_bytes()
        self.assertEqual(raw, P.workflow_text().encode('utf-8'))
        s = raw.decode()
        self.assertEqual(s.count('uses:'), 1)
        self.assertIn('actions/upload-artifact@'+P.UPLOAD_PIN, s)
        for required in ('workflow_dispatch:', 'permissions: {}', 'timeout-minutes: 3',
                         'archive: false', 'if-no-files-found: error', 'retention-days: 3',
                         'overwrite: false', 'include-hidden-files: false', 'default: DO-NOT-RUN'):
            self.assertIn(required, s)
        for forbidden in ('pull_request:', 'schedule:', 'push:', 'if: ${{', 'actions/checkout',
                          'secrets.', 'curl ', 'wget ', 'pip install', 'docker ', 'npm '):
            self.assertNotIn(forbidden, s)

    def test_worker_shell_syntax(self):
        bash = shutil.which('bash')
        self.assertIsNotNone(bash)
        r = subprocess.run([bash, '-n'], input=P.worker_script(), text=True,
                           capture_output=True, timeout=3, env={'PATH':'/usr/bin:/bin'})
        self.assertEqual(r.returncode, 0, r.stderr)

    def run_worker(self, changes=None):
        with tempfile.TemporaryDirectory() as loc:
            folder = pathlib.Path(loc)
            output = folder / 'output'
            output.touch()
            sha = 'a'*40
            env = {'PATH':'/usr/bin:/bin', 'REPO':P.TARGET, 'REF':'refs/heads/main',
                   'IS_PRIVATE':'true', 'ACTOR':P.OWNER, 'TRIGGER':P.OWNER,
                   'EVENT':'workflow_dispatch', 'RUN_NUMBER':'1', 'RUN_ATTEMPT':'1',
                   'CONFIRM':'RUN-SYNTHETIC-CUSTODY-01', 'REVIEWED_SHA':sha,
                   'HEAD_SHA':sha, 'WORKFLOW_SHA':sha, 'RUNNER_TEMP':loc, 'GITHUB_OUTPUT':str(output)}
            env.update(changes or {})
            r = subprocess.run(['/bin/bash', '-s'], input=P.worker_script(), text=True,
                               capture_output=True, env=env, timeout=3)
            paths = [p for p in folder.iterdir() if p != output]
            if changes:
                self.assertNotEqual(r.returncode, 0)
                self.assertEqual(paths, [])
                self.assertEqual(output.read_bytes(), b'')
            else:
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertEqual(len(paths), 1)
                artifact = paths[0] / P.FILENAME
                self.assertEqual(list(paths[0].iterdir()), [artifact])
                self.assertEqual(artifact.read_bytes(), P.archive_bytes())
                self.assertEqual(artifact.stat().st_mode & 0o777, 0o600)
                self.assertEqual(output.read_text(), 'path='+str(artifact)+'\n')
                self.assertEqual(r.stdout, 'SYNTHETIC_BYTES_PREPARED_ONLY\n')
                self.assertFalse(P.verify_bytes(C,A,artifact.read_bytes())['actual_artifact_readback_verified'])

    def test_local_worker_creates_only_exact_archive(self):
        self.run_worker()

    def test_denies_wrong_identity(self):
        for k,v in {'REPO':'other/repo','REF':'refs/heads/other','IS_PRIVATE':'false',
                    'ACTOR':'other','TRIGGER':'other','EVENT':'push'}.items():
            with self.subTest(field=k):
                self.run_worker({k:v})

    def test_denies_retry_default_and_wrong_revision(self):
        for k,v in {'RUN_NUMBER':'2','RUN_ATTEMPT':'2','CONFIRM':'DO-NOT-RUN',
                    'REVIEWED_SHA':'b'*40,'HEAD_SHA':'b'*40,'WORKFLOW_SHA':'b'*40}.items():
            with self.subTest(field=k):
                self.run_worker({k:v})

    def test_denies_unset_or_malformed_revision(self):
        for v in ('','A'*40,'a'*39,'$(touch bad)'):
            with self.subTest(revision=v):
                self.run_worker({'REVIEWED_SHA':v})


if __name__ == '__main__':
    unittest.main(verbosity=2)
