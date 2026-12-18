import datetime as dt
import email.utils
import gzip
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import chrome_metadata as m

NOW = dt.datetime.now(m.UTC).replace(microsecond=0)
VERSION = '159.0.8154.112-1'
PACKAGE = (f'Package: google-chrome-stable\nArchitecture: amd64\nVersion: {VERSION}\n'
           f'Filename: pool/main/g/google-chrome-stable/google-chrome-stable_{VERSION}_amd64.deb\n'
           f'Size: 12345\nSHA256: {"a" * 64}\n')
INDEX = gzip.compress(PACKAGE.encode())

def release(index=INDEX, date=NOW, until=NOW + dt.timedelta(days=1)):
    expiry = '' if until is None else 'Valid-Until: ' + email.utils.format_datetime(until) + '\n'
    return (f'Origin: Synthetic\nLabel: Synthetic\nSuite: stable\nCodename: stable\nArchitectures: amd64\nComponents: main\n'
            f'Date: {email.utils.format_datetime(date)}\n{expiry}SHA256:\n {m.sha(index)} {len(index)} {m.INDEX}\n').encode()


class MetadataTests(unittest.TestCase):
    def test_reference(self):
        ref = m.release_reference(release(), NOW, NOW)
        self.assertEqual(m.package_reference(INDEX, ref)['version'], VERSION)

    def test_freshness_and_scope(self):
        for value in (release(until=None), release(until=NOW), release(date=NOW-dt.timedelta(days=8)),
                      release().replace(b'Codename: stable', b'Codename: beta'), release()+b'Suite: stable\n'):
            with self.subTest(value=value[:40]), self.assertRaises(m.Hold):
                m.release_reference(value, NOW, NOW)

    def test_tampered_index(self):
        with self.assertRaises(m.Hold):
            m.package_reference(INDEX + b'x', m.release_reference(release(), NOW, NOW))

    def test_ambiguous_or_unscoped_package(self):
        for value in (PACKAGE+'\n'+PACKAGE, PACKAGE.replace('pool/main/', '../'), PACKAGE.replace('Size: 12345', 'Size: 0')):
            index = gzip.compress(value.encode())
            with self.assertRaises(m.Hold):
                m.package_reference(index, (m.sha(index), len(index)))

    def test_capture_stops_before_index(self):
        with patch.object(m, 'capture', side_effect=[b'key', b'release']) as cap, patch.object(m, 'verify_release', side_effect=m.Hold('signature failed')):
            r = m.review(Path('.'), 'gpg', 'curl')
        self.assertEqual(cap.call_count, 2)
        self.assertFalse(r['metadata_verified'])
        self.assertFalse(r['browser_execution_allowed'])

    def test_success_still_hold(self):
        with patch.object(m, 'capture', side_effect=[b'key', b'release', INDEX]) as cap, patch.object(m, 'verify_release', return_value=(release(), m.PIN, NOW)):
            r = m.review(Path('.'), 'gpg', 'curl')
        self.assertEqual(cap.call_count, 3)
        self.assertTrue(r['metadata_verified'])
        self.assertEqual(r['decision'], 'HOLD')
        self.assertFalse(r['installation_allowed'])

    def test_reject_extra_or_expired_key(self):
        def row(kind, fpr, expiry='', caps='s'):
            cols = [kind, 'u', '255', '22', '0', '0', expiry, '', '', '', '', caps]
            return ':'.join(cols) + '\n' + 'fpr:::::::::' + fpr + ':\n'
        self.assertEqual(m.parse_keys(row('pub', m.PIN).encode(), m.PIN, int(NOW.timestamp())), {m.PIN})
        for listing in (row('pub', m.PIN)+row('pub', 'A'*40), row('pub', m.PIN, '1')):
            with self.assertRaises(m.Hold):
                m.parse_keys(listing.encode(), m.PIN, int(NOW.timestamp()))

    def test_msys_path_mapping(self):
        gpg = r'C:\Program Files\Git\usr\bin\gpg.exe'
        self.assertEqual(m.gpg_file_arg(gpg, r'C:\Users\Test User\Temp\home', windows=True),
                         '/c/Users/Test User/Temp/home')
        self.assertEqual(m.gpg_file_arg(gpg, r'D:\test\candidate.InRelease', windows=True),
                         '/d/test/candidate.InRelease')
        self.assertEqual(m.gpg_file_arg('/usr/bin/gpg', '/tmp/home', windows=False), '/tmp/home')
        for path in (r'\relative', r'C:relative', r'\\server\share\home', r'\\?\C:\home',
                     r'C:\home\..\elsewhere', r'C:\home\file:stream', r'C:\home\alias.', 'C:\\'):
            with self.subTest(path=path), self.assertRaises(m.Hold):
                m.gpg_file_arg(gpg, path, windows=True)
        with self.assertRaises(m.Hold):
            m.gpg_file_arg(r'C:\Other\gpg.exe', r'C:\home', windows=True)

    def test_msys_home_scope_probe(self):
        gpg = r'C:\Program Files\Git\usr\bin\gpg.exe'
        conf = r'C:\Program Files\Git\usr\bin\gpgconf.exe'
        home = r'C:\Users\Test\home'
        arg = '/c/Users/Test/home'
        def done(value, rc=0):
            return subprocess.CompletedProcess([], rc, value, b'')
        scope = done((arg+'\n').encode())
        socket = done((arg+'/S.gpg-agent\n').encode())
        with patch.object(m, 'run', side_effect=[scope, socket]) as call:
            self.assertEqual(m.checked_home_arg(gpg, conf, home, windows=True), arg)
            self.assertEqual([c.args[0] for c in call.call_args_list], [
                [conf, '--homedir', arg, '--list-dirs', 'homedir'],
                [conf, '--homedir', arg, '--list-dirs', 'agent-socket']])
        for rc, stdout in ((2, b''), (0, b'/home/default\n'), (0, (arg+'\nother\n').encode())):
            with patch.object(m, 'run', return_value=done(stdout, rc)), self.assertRaises(m.Hold):
                m.checked_home_arg(gpg, conf, home, windows=True)
        for wrong in (done(b'/home/default/S.gpg-agent\n'), done(b'', 2), done(b'')):
            with patch.object(m, 'run', side_effect=[scope, wrong]), self.assertRaises(m.Hold):
                m.checked_home_arg(gpg, conf, home, windows=True)
        long_home = 'C:\\' + 'x'*70
        long_arg = '/c/' + 'x'*70
        with patch.object(m, 'run', side_effect=[done((long_arg+'\n').encode()),
                                                done((long_arg+'/S.gpg-agent\n').encode())]), self.assertRaises(m.Hold):
            m.checked_home_arg(gpg, conf, long_home, windows=True)

    def test_explicit_windows_agent_program(self):
        gpg = r'C:\Program Files\Git\usr\bin\gpg.exe'
        base = m.gpg_base(gpg, r'C:\Test\g', windows=True)
        self.assertEqual(base[-2:], ['--agent-program', '/c/Program Files/Git/usr/bin/gpg-agent.exe'])
        self.assertIn('--disable-dirmngr', base)
        self.assertNotIn('--agent-program', m.gpg_base('/usr/bin/gpg', '/tmp/g', windows=False))
        with self.assertRaises(m.Hold):
            m.gpg_base(r'C:\Other\gpg.exe', r'C:\g', windows=True)

    def test_cleanup_uses_only_confirmed_home(self):
        with tempfile.TemporaryDirectory() as tmp:
            gpg = str(Path(tmp) / 'gpg')
            conf = Path(tmp) / 'gpgconf'
            conf.write_bytes(b'fake')
            with patch.object(m, 'checked_home_arg', return_value='/c/confirmed/home'), patch.object(m, 'run', return_value=subprocess.CompletedProcess([], 0, b'', b'')) as call:
                with m.isolated_home(gpg) as home:
                    self.assertTrue(home.is_dir())
                call.assert_called_once_with([str(conf), '--homedir', '/c/confirmed/home', '--kill', 'gpg-agent'])
            with patch.object(m, 'checked_home_arg', side_effect=m.Hold('scope mismatch')), patch.object(m, 'run') as call:
                with self.assertRaises(m.Hold), m.isolated_home(gpg):
                    self.fail('unconfirmed home must not be used')
                call.assert_not_called()

    def test_cleanup_rejects_changed_scope(self):
        with tempfile.TemporaryDirectory() as tmp:
            gpg = str(Path(tmp) / 'gpg')
            (Path(tmp) / 'gpgconf').write_bytes(b'fake')
            with patch.object(m, 'checked_home_arg', side_effect=['/c/confirmed/home', '/c/other/home']), patch.object(m, 'run') as call:
                with self.assertRaises(m.Hold), m.isolated_home(gpg):
                    pass
                call.assert_not_called()

    def test_decompression_limit(self):
        index = gzip.compress(b'x' * 100)
        with patch.object(m, 'MAX_CLEAR', 25), self.assertRaises(m.Hold):
            m.package_reference(index, (m.sha(index), len(index)))

    @unittest.skipIf(os.environ.get('SKOGSSIKT_TEST_SKIP_GPG_AGENT') == '1', 'explicit local socket limitation; CI must run without skip')
    def test_real_synthetic_signature_and_tamper(self):
        gpg = shutil.which('gpg')
        self.assertIsNotNone(gpg, 'GPG required for signature integration test')
        with m.isolated_home(gpg) as home:
            base = m.gpg_base(gpg, home)
            def call(args):
                result = subprocess.run(base + args, stdin=subprocess.DEVNULL, capture_output=True, timeout=30, check=False)
                if result.returncode:
                    # Classify stderr without exposing private paths or generated key material.
                    err = result.stderr.decode('utf-8', 'replace').lower()
                    classes = [label for label, fragment in (
                        ('missing_path', 'no such file or directory'), ('agent_unavailable', 'no agent running'),
                        ('socket', 'socket'), ('pinentry', 'pinentry'), ('permission', 'permission denied'))
                        if fragment in err]
                    self.fail(f'synthetic GPG exit {result.returncode}; diagnostic_classes={classes or ["unclassified"]}')
                return result.stdout
            call(['--pinentry-mode', 'loopback', '--passphrase', '', '--quick-generate-key', 'Synthetic metadata <synthetic@example.invalid>', 'ed25519', 'sign', '1d'])
            listed = call(['--with-colons', '--with-fingerprint', '--list-keys']).decode()
            fp = next(line.split(':')[9] for line in listed.splitlines() if line.startswith('fpr:'))
            key = call(['--armor', '--export', fp])
            clear = home / 'release.txt'; clear.write_bytes(release())
            signed = home / 'signed'; call(['--pinentry-mode', 'loopback', '--passphrase', '', '--digest-algo', 'SHA256', '--output', m.gpg_file_arg(gpg, signed), '--clearsign', m.gpg_file_arg(gpg, clear)])
            raw = signed.read_bytes()
            verified, signer, signed_at = m.verify_release(gpg, key, raw, fp, dt.datetime.now(m.UTC))
            self.assertEqual(signer, fp)
            self.assertEqual(m.release_reference(verified, dt.datetime.now(m.UTC), signed_at), (m.sha(INDEX),len(INDEX)))
            with self.assertRaises(m.Hold):
                m.verify_release(gpg, key, raw.replace(b'Origin: Synthetic', b'Origin: Modified'), fp, dt.datetime.now(m.UTC))
            with self.assertRaises(m.Hold):
                m.verify_release(gpg, key, raw, 'A'*40, dt.datetime.now(m.UTC))

if __name__ == '__main__':
    unittest.main()
