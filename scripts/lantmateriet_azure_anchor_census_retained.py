"""Offline retained mirror of ARM owner reservation markers; never an authority.

Trusted pre-existing synthetic roots and independently supplied expected head.
No catch-up, repair, provision, delete, cloud access or physical independence.
Legacy synthetic entry points are not protected by this explicit composition.
"""
from contextlib import contextmanager, ExitStack
from hashlib import sha256
import fcntl
import os
from pathlib import Path
import re
import stat

from scripts import lantmateriet_azure_anchor_census_owner as owner
from scripts.lantmateriet_azure_anchor_census_execution import _reserve_marker
from scripts.lantmateriet_azure_anchor_census_plan import Rejected, _canonical, plan_digest

MAX_MARKERS = 128
_NAME = re.compile(r"[a-f0-9]{32}\.(?:hold|challenge-hold)")
_DIGEST = re.compile(rb"[a-f0-9]{64}")


def _head(markers):
    return sha256(_canonical({"domain":"skog/synthetic-arm-census-retained/v1",
        "markers":[[name,raw.decode("ascii")] for name,raw in sorted(markers.items())]})).hexdigest()


EMPTY_FIXTURE_HEAD = _head({})


def _identity(st):
    return st.st_dev, st.st_ino


def _check_root(path, fd):
    if (path.resolve(strict=True) != path
            or _identity(path.stat()) != _identity(os.fstat(fd))):
        raise Rejected("fixture root changed; HOLD")


@contextmanager
def _directory(root):
    path = Path(root)
    if not path.is_absolute() or path.resolve(strict=True) != path:
        raise Rejected("canonical existing fixture root required")
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        _check_root(path, fd)
        yield path, fd
    finally:
        os.close(fd)


def _read_marker(fd, name):
    marker = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
    try:
        before = os.fstat(marker)
        if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or before.st_size != 64:
            raise Rejected("invalid retained fixture marker")
        raw = os.read(marker, 65)
        after = os.fstat(marker)
        current = os.stat(name, dir_fd=fd, follow_symlinks=False)
        def identity(st):
            return (_identity(st),st.st_mode,st.st_nlink,st.st_size,st.st_mtime_ns,st.st_ctime_ns)
        if (len(raw) != 64 or not _DIGEST.fullmatch(raw)
                or identity(before) != identity(after) or identity(after) != identity(current)):
            raise Rejected("retained fixture marker changed or invalid")
        return raw
    finally:
        os.close(marker)


def _inventory(path, fd):
    _check_root(path, fd)
    before = os.fstat(fd)
    result = {}
    with os.scandir(fd) as entries:
        for entry in entries:
            if len(result) >= MAX_MARKERS or not _NAME.fullmatch(entry.name) or entry.name in result:
                raise Rejected("unexpected or excess fixture markers")
            result[entry.name] = _read_marker(fd, entry.name)
    after = os.fstat(fd)
    if (before.st_mtime_ns,before.st_ctime_ns) != (after.st_mtime_ns,after.st_ctime_ns):
        raise Rejected("fixture directory changed during scan")
    _check_root(path, fd)
    return result


def execute_retained_owner_fixture(scope, disposition, expected, proof, reservation_root,
                                 retained_root, expected_head, replies):
    """Retained exact successor is durable before invoking existing owner fixture.

    Independent fixture expectation is mandatory; no deriving it from the
    stores at reopen. A retained-ahead or partial state never resumes dispatch.
    A nonblocking cooperative lock serializes retained candidates only.
    """
    if type(expected_head) is not str or re.fullmatch(r"[a-f0-9]{64}",expected_head) is None:
        raise Rejected("independent fixture head required")
    owner.verify_fixture_owner(scope, disposition, expected, proof)
    try:
        with ExitStack() as stack:
            local,lfd = stack.enter_context(_directory(reservation_root))
            retained,rfd = stack.enter_context(_directory(retained_root))
            if (local == retained or local in retained.parents or retained in local.parents
                    or _identity(os.fstat(lfd)) == _identity(os.fstat(rfd))):
                raise Rejected("distinct non-nested fixture roots required")
            fcntl.flock(rfd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            prior = _inventory(local,lfd)
            if (prior != _inventory(retained,rfd) or _head(prior) != expected_head
                    or len(prior) > MAX_MARKERS-2):
                raise Rejected("retained fixture head mismatch or capacity; HOLD")
            challenge = expected.challenge + ".challenge-hold"
            nonce = scope.nonce + ".hold"
            if challenge in prior or nonce in prior:
                raise Rejected("retained fixture challenge or nonce consumed")
            successor = {**prior, challenge:owner._challenge_marker_bytes(scope,disposition,expected,proof),
                         nonce:plan_digest(scope).encode("ascii")}
            # Existing create-only/fsync marker primitive; retain both markers
            # before any local preparation or transport. Partial writes HOLD.
            for name in (challenge,nonce):
                _check_root(retained,rfd)
                _reserve_marker(retained,name,successor[name])
            if _inventory(retained,rfd) != successor or _inventory(local,lfd) != prior:
                raise Rejected("retained successor mismatch; HOLD")
            report = owner.execute_owner_fixture(scope,disposition,expected,proof,local,replies)
            if _inventory(retained,rfd) != successor or _inventory(local,lfd) != successor:
                raise Rejected("fixture checkpoint incomplete; HOLD")
            return {**report,"retained_fixture_head_sha256":_head(successor),
                    "retained_fixture_checkpoint_matched":True,
                    "authoritative_reservation_verified":False,
                    "independent_retention_verified":False,"decision":"HOLD"}
    except (OSError,ValueError,TypeError,RuntimeError) as exc:
        # Rejected is a ValueError subclass; preserve explicit policy errors.
        if isinstance(exc,Rejected):
            raise
        raise Rejected("retained fixture unavailable; HOLD") from None
