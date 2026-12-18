import datetime as dt
import email.utils
import gzip
import os
from pathlib import Path
import shutil
import subprocess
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
                return subprocess.run(base + args, check=True, capture_output=True, timeout=30).stdout
            call(['--pinentry-mode', 'loopback', '--passphrase', '', '--quick-generate-key', 'Synthetic metadata <synthetic@example.invalid>', 'ed25519', 'sign', '1d'])
            listed = call(['--with-colons', '--with-fingerprint', '--list-keys']).decode()
            fp = next(line.split(':')[9] for line in listed.splitlines() if line.startswith('fpr:'))
            key = call(['--armor', '--export', fp])
            clear = home / 'release.txt'; clear.write_bytes(release())
            signed = home / 'signed'; call(['--pinentry-mode', 'loopback', '--passphrase', '', '--digest-algo', 'SHA256', '--output', str(signed), '--clearsign', str(clear)])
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
