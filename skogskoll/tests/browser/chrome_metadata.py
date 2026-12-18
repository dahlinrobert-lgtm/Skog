"""Bounded metadata-only Google Chrome candidate review; never downloads a .deb.
Run capture only on an explicitly authorized host with permitted direct HTTPS.
A successful report is still HOLD (no installation or browser execution).
"""
import argparse
from contextlib import contextmanager
import datetime as dt
import email.utils
import gzip
import hashlib
import io
import json
import os
from pathlib import Path, PureWindowsPath
import re
import subprocess
import tempfile
import time

PIN = 'EB4C1BFD4F042F6DDDCCEC917721F63BD38B4796'
BASE = 'https://dl.google.com'
INDEX = 'main/binary-amd64/Packages.gz'
SOURCES = {
    'key.pub': ('/linux/linux_signing_key.pub', 256 * 1024),
    'InRelease': ('/linux/chrome/deb/dists/stable/InRelease', 2 * 1024 * 1024),
    'Packages.gz': ('/linux/chrome/deb/dists/stable/' + INDEX, 8 * 1024 * 1024),
}
MAX_CLEAR = 32 * 1024 * 1024
FPR = re.compile(r'[A-F0-9]{40}')
HEX = re.compile(r'[0-9a-fA-F]{64}')
VERSION = re.compile(r'[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+-[0-9]+')
UTC = dt.timezone.utc


class Hold(Exception):
    pass


def require(value, message):
    if not value:
        raise Hold(message)


def bounded(path, cap):
    require(path.is_file() and not path.is_symlink(), 'missing or nonregular metadata')
    with path.open('rb') as f:
        data = f.read(cap + 1)
    require(0 < len(data) <= cap, 'metadata size out of bounds')
    return data


def sha(data):
    return hashlib.sha256(data).hexdigest()


def run(cmd, timeout=30):
    try:
        r = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, timeout=timeout, check=False)
    except (OSError, subprocess.TimeoutExpired) as e:
        raise Hold('tool unavailable or timeout') from e
    return r


def gpg_file_arg(gpg, path, *, windows=None):
    """Use MSYS2 absolute drive paths for the reviewed Git for Windows layout only.

    This is not a general Windows GPG adapter. Never translate UNC/device/relative
    paths, or try a fallback home. Python still accesses its native Path objects.
    """
    if windows is None:
        windows = os.name == 'nt'
    if not windows:
        return str(path)
    exe = PureWindowsPath(gpg)
    require(exe.is_absolute() and tuple(p.lower() for p in exe.parts[-4:]) ==
            ('git', 'usr', 'bin', 'gpg.exe'), 'unsupported Windows GPG layout')
    raw = str(path)
    p = PureWindowsPath(raw)
    require(p.is_absolute() and re.fullmatch(r'[A-Za-z]:', p.drive) and p.root == '\\',
            'GPG path must use a local absolute Windows drive')
    # Reject aliases and traversal before passing a path to the MSYS2 runtime.
    require(len(p.parts) > 1 and all(part not in ('.', '..') and not part.endswith((' ', '.')) and
            not any(c in part for c in ':*?<>|"') and all(ord(c) >= 32 for c in part)
            for part in p.parts[1:]), 'ambiguous GPG path component')
    require(not any(part in ('.', '..') for part in re.split(r'[\\/]', raw)),
            'GPG path traversal rejected')
    return '/' + p.drive[0].lower() + '/' + '/'.join(p.parts[1:])


def checked_home_arg(gpg, gpgconf, home, *, windows=None):
    if windows is None:
        windows = os.name == 'nt'
    arg = gpg_file_arg(gpg, home, windows=windows)
    if windows:
        # Read-only exact scope confirmation before any keygen/import or agent kill.
        r = run([str(gpgconf), '--homedir', arg, '--list-dirs', 'homedir'])
        require(r.returncode == 0 and r.stdout.decode('utf-8', 'strict').rstrip('\r\n') == arg,
                'MSYS2 home scope not confirmed')
        r = run([str(gpgconf), '--homedir', arg, '--list-dirs', 'agent-socket'])
        socket = r.stdout.decode('utf-8', 'strict').rstrip('\r\n')
        require(r.returncode == 0 and socket == arg + '/S.gpg-agent',
                'MSYS2 agent socket scope not confirmed')
        require(len(socket.encode('utf-8')) <= 80, 'short socket budget exceeded')
    return arg


def gpg_base(gpg, home, *, windows=None):
    if windows is None:
        windows = os.name == 'nt'
    base = [gpg, '--no-options', '--homedir', gpg_file_arg(gpg, home, windows=windows),
            '--batch', '--no-tty', '--no-auto-key-retrieve', '--auto-key-locate', 'clear',
            '--disable-dirmngr', '--no-auto-check-trustdb']
    if windows:
        # Owner runbook must hash-pin this sibling before executing on Windows.
        agent = PureWindowsPath(gpg).with_name('gpg-agent.exe')
        base += ['--agent-program', gpg_file_arg(gpg, agent, windows=True)]
    return base


def parse_keys(raw, pin, now):
    records = []
    pending = None
    for line in raw.decode('utf-8', 'strict').splitlines():
        cols = line.split(':')
        if cols[0] in ('pub', 'sub'):
            require(len(cols) > 11, 'malformed key record')
            pending = cols
        elif cols[0] == 'fpr' and pending is not None:
            require(len(cols) > 9 and FPR.fullmatch(cols[9]), 'malformed fingerprint')
            records.append((pending, cols[9]))
            pending = None
    primaries = [f for row, f in records if row[0] == 'pub']
    require(primaries == [pin], 'unexpected primary key set')
    require(len({f for _, f in records}) == len(records), 'duplicate key fingerprint')
    active = lambda row: row[1] not in ('r', 'e', 'd', 'i') and (not row[6] or int(row[6]) > now)
    primary = next(row for row, fp in records if fp == pin)
    require(active(primary), 'primary key inactive')
    signers = {fp for row, fp in records if active(row) and 's' in row[11]}
    require(signers, 'no active signing key')
    return signers


@contextmanager
def isolated_home(gpg):
    gpgconf = Path(gpg).with_name('gpgconf' + Path(gpg).suffix)
    require(gpgconf.is_file(), 'reviewed sibling gpgconf required for isolated cleanup')
    with tempfile.TemporaryDirectory(prefix='g-' if os.name == 'nt' else 'skog-chrome-gpg-') as tmp:
        home = Path(tmp)
        os.chmod(home, 0o700)
        home_arg = checked_home_arg(gpg, gpgconf, home)
        try:
            yield home
        finally:
            # Only the agent associated with this newly created home; never the default home.
            require(checked_home_arg(gpg, gpgconf, home) == home_arg, 'cleanup scope changed')
            result = run([str(gpgconf), '--homedir', home_arg, '--kill', 'gpg-agent'])
            require(result.returncode == 0, 'isolated GPG agent cleanup not confirmed')


def verify_release(gpg, key, signed, pin, now):
    # Isolated home and copies: no existing system keyring/trustdb or automatic lookup.
    with isolated_home(gpg) as home:
        base = gpg_base(gpg, home)
        key_file, sig_file, clear = [home / n for n in ('candidate.pub', 'candidate.InRelease', 'verified.txt')]
        key_file.write_bytes(key)
        sig_file.write_bytes(signed)
        r = run(base + ['--import', gpg_file_arg(gpg, key_file)])
        require(r.returncode == 0, 'key import failed in isolated home')
        r = run(base + ['--with-colons', '--with-fingerprint', '--with-subkey-fingerprint', '--list-keys'])
        require(r.returncode == 0, 'key listing failed')
        signers = parse_keys(r.stdout, pin, int(now.timestamp()))
        r = run(base + ['--status-fd', '1', '--output', gpg_file_arg(gpg, clear), '--verify', gpg_file_arg(gpg, sig_file)])
        require(r.returncode == 0, 'InRelease signature failed')
        status = [line.split()[1:] for line in r.stdout.decode('ascii', 'strict').splitlines() if line.startswith('[GNUPG:] ')]
        forbidden = {'BADSIG', 'ERRSIG', 'EXPSIG', 'EXPKEYSIG', 'REVKEYSIG', 'KEYEXPIRED', 'SIGEXPIRED', 'NO_PUBKEY', 'NODATA', 'FAILURE', 'ERROR', 'BADARMOR'}
        require(not any(s and s[0] in forbidden for s in status), 'signature status rejected')
        valid = [s for s in status if s and s[0] == 'VALIDSIG']
        require(len(valid) == 1 and len(valid[0]) == 11, 'ambiguous signature status')
        s = valid[0]
        require(s[1] in signers and s[10] == pin and s[9] == '01', 'signer or signature class rejected')
        require(s[8] in ('8', '9', '10'), 'weak or unknown signature digest')
        signed_at = dt.datetime.fromtimestamp(int(s[3]), UTC)
        require(now - dt.timedelta(days=7) <= signed_at <= now + dt.timedelta(minutes=5), 'signature time outside policy')
        return bounded(clear, SOURCES['InRelease'][1]), s[1], signed_at


def fields(text):
    result = {}
    last = None
    for line in text.splitlines():
        if line.startswith((' ', '\t')):
            require(last is not None, 'orphan continuation')
            result[last] += '\n' + line.strip()
        else:
            name, sep, value = line.partition(':')
            require(sep and re.fullmatch(r'[A-Za-z0-9-]+', name) and name not in result, 'invalid or duplicate field')
            result[name] = value.strip()
            last = name
    return result


def date_field(value):
    try:
        result = email.utils.parsedate_to_datetime(value)
        require(result.tzinfo is not None, 'timezone missing')
        return result.astimezone(UTC)
    except (TypeError, ValueError, OverflowError) as e:
        raise Hold('invalid Release date') from e


def release_reference(clear, now, signed_at):
    r = fields(clear.decode('utf-8', 'strict').strip())
    require(r.get('Suite') == 'stable' and r.get('Codename') == 'stable', 'unexpected distribution')
    require('amd64' in r.get('Architectures', '').split() and 'main' in r.get('Components', '').split(), 'scope missing')
    require(r.get('Origin') and r.get('Label'), 'origin or label missing')
    require('Date' in r and 'Valid-Until' in r, 'Release freshness fields missing')
    date, until = date_field(r['Date']), date_field(r['Valid-Until'])
    require(now - dt.timedelta(days=7) <= date <= now + dt.timedelta(minutes=5), 'Release date outside policy')
    require(date <= until and now < until and date <= signed_at + dt.timedelta(minutes=5), 'Release expired or inconsistent')
    refs = []
    for line in r.get('SHA256', '').splitlines():
        if not line.strip():
            continue
        columns = line.split()
        require(len(columns) == 3 and HEX.fullmatch(columns[0]) and columns[1].isdigit(), 'malformed SHA256 entry')
        if columns[2] == INDEX:
            refs.append((columns[0].lower(), int(columns[1])))
    require(len(refs) == 1 and 0 < refs[0][1] <= SOURCES['Packages.gz'][1], 'index reference missing, ambiguous or oversized')
    return refs[0]


def package_reference(compressed, ref):
    require((sha(compressed), len(compressed)) == ref, 'index hash or size mismatch')
    with gzip.GzipFile(fileobj=io.BytesIO(compressed)) as f:
        raw = f.read(MAX_CLEAR + 1)
    require(len(raw) <= MAX_CLEAR, 'index decompression limit')
    matches = []
    for stanza in re.split(r'\n[ \t]*\n', raw.decode('utf-8', 'strict').strip()):
        r = fields(stanza)
        if r.get('Package') == 'google-chrome-stable' and r.get('Architecture') == 'amd64':
            matches.append(r)
    require(len(matches) == 1, 'candidate missing or ambiguous')
    p = matches[0]
    version = p.get('Version', '')
    require(VERSION.fullmatch(version), 'candidate version invalid')
    expected = 'pool/main/g/google-chrome-stable/google-chrome-stable_' + version + '_amd64.deb'
    require(p.get('Filename') == expected, 'candidate filename outside scope')
    require(HEX.fullmatch(p.get('SHA256', '')) and p.get('Size', '').isdigit() and 0 < int(p['Size']) <= 512 * 1024 * 1024, 'candidate identity invalid')
    return {'version': version, 'filename': expected, 'sha256': p['SHA256'].lower(), 'bytes': int(p['Size'])}


def capture(curl, root, name, deadline):
    path, cap = SOURCES[name]
    remaining = min(30, int(deadline - time.monotonic()))
    require(remaining > 0, 'aggregate transfer budget exceeded')
    out = root / name
    require(not out.exists(), 'capture destination exists')
    # No config, proxy, redirect, retry, insecure TLS or credentials. Curl checks max file size.
    r = run([curl, '--disable', '--proto', '=https', '--proto-redir', '=https', '--max-redirs', '0',
             '--noproxy', '*', '--retry', '0', '--max-time', str(remaining), '--max-filesize', str(cap), '--fail',
             '--silent', '--show-error', '--output', str(out), '--write-out', '%{http_code}', BASE + path], remaining + 1)
    require(r.returncode == 0 and r.stdout == b'200', 'metadata GET failed; no retry')
    return bounded(out, cap)


def review(root, gpg, curl=None):
    deadline = time.monotonic() + 90
    evidence = {}
    def get(name):
        data = capture(curl, root, name, deadline) if curl else bounded(root / name, SOURCES[name][1])
        evidence[name] = {'bytes': len(data), 'sha256': sha(data)}
        return data
    report = {'decision': 'HOLD', 'installation_allowed': False, 'browser_execution_allowed': False,
              'metadata_verified': False, 'evidence': evidence}
    try:
        key = get('key.pub')
        signed = get('InRelease')
        now = dt.datetime.now(UTC)
        clear, signer, signed_at = verify_release(gpg, key, signed, PIN, now)
        ref = release_reference(clear, now, signed_at)
        candidate = package_reference(get('Packages.gz'), ref)
        report.update(metadata_verified=True, signer_fingerprint=signer, candidate=candidate,
                      reason='candidate reference only; current security and runtime not verified')
    except (Hold, OSError, UnicodeError, ValueError, OverflowError, EOFError) as e:
        report['reason'] = str(e) if isinstance(e, Hold) else 'metadata or tool validation failed'
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--gpg', required=True, help='Absolute path to previously reviewed GPG executable')
    p.add_argument('--directory', type=Path, required=True)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument('--offline', action='store_true')
    mode.add_argument('--capture', action='store_true')
    p.add_argument('--curl', help='Absolute path to previously reviewed curl, required for capture')
    a = p.parse_args()
    require(Path(a.gpg).is_absolute() and Path(a.gpg).is_file(), 'explicit GPG path required')
    require(Path(a.gpg).with_name('gpgconf' + Path(a.gpg).suffix).is_file(), 'reviewed sibling gpgconf required')
    if a.capture:
        require(a.curl and Path(a.curl).is_absolute() and Path(a.curl).is_file(), 'explicit curl path required')
        version = run([a.curl, '--disable', '--version'])
        match = re.match(rb'curl ([0-9]+)\.([0-9]+)\.([0-9]+) ', version.stdout)
        require(version.returncode == 0 and match and tuple(map(int, match.groups())) >= (8, 4, 0),
                'curl >= 8.4.0 required for unknown-length transfer limit')
        a.directory.mkdir(mode=0o700, parents=False, exist_ok=False)
    else:
        require(not a.curl, 'offline mode prohibits curl argument')
    report = review(a.directory, a.gpg, a.curl if a.capture else None)
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report['metadata_verified'] else 2


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (Hold, OSError):
        raise SystemExit('HOLD: precondition failed; no execution authorized')
