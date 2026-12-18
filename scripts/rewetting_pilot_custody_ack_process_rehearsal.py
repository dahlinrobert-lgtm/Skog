"""POSIX offline ACK child rehearsal. No source, network, SDK or real writer.

One child, one anonymous shared memory fixture slot. Only the parent survives
child exit; no durability of this slot or ACK intent across parent exit.
Existing retained witness census is independently checked for restart hold,
never used to issue an envelope or infer a committed remote record.
"""
import mmap
import os
import threading
import time

from scripts import rewetting_pilot_custody_ack_rehearsal as ack
from scripts import rewetting_pilot_custody_wire_rehearsal as wire
from scripts import rewetting_pilot_remote_custody_rehearsal as custody
from scripts import rewetting_pilot_supervisor_rehearsal as supervisor
from scripts import rewetting_pilot_epoch_review as epoch


def require(ok, reason):
    custody.require(ok, reason)


def _fault(phase):
    """Private test seam for real child exits/stalls; no runtime configuration."""


def _write_all(fd, raw):
    offset = 0
    while offset < len(raw):
        n = os.write(fd, raw[offset:])
        require(n > 0, 'ack_pipe_write')
        offset += n


def _child(fd, slot, intent, key):
    try:
        _fault('before_fixture_commit')
        require(slot[:4] == b'\0'*4, 'ack_fixture_slot_not_empty')
        raw = intent.raw
        slot[4:4+len(raw)] = raw
        slot[:4] = len(raw).to_bytes(4, 'big')
        _fault('after_fixture_commit')
        body = ack.sign_ack_fixture(ack.ack_body(intent, 'created'), key)
        require(0 < len(body) <= ack.MAX_ACK_BYTES, 'ack_pipe_size')
        frame = len(body).to_bytes(4, 'big')+body
        _write_all(fd, frame[:4])
        _fault('after_ack_header')
        _write_all(fd, frame[4:])
        _fault('after_ack_body')
        os.close(fd)
        _fault('after_ack_eof')
        os._exit(0)
    except BaseException:
        os._exit(74)


class FixtureWorker:
    """One direct local child. A fresh worker cannot reissue an existing intent.

    Claim is serialized in the retained parent attempt. Only this fixture
    worker uses the anonymous slot. Do not fork outside a single-threaded main
    process; no claim about descendants or external interruption guarantees.
    """
    def __init__(self, attempt):
        require(type(attempt) is ack.RetainedAttempt, 'ack_process_attempt')
        self._attempt = attempt
        self._slot = None
        self._reaped = False
        self._dispatched = False
        self._worker_exit = None

    def snapshot(self):
        require(self._slot is not None and self._reaped, 'ack_process_readback_unavailable')
        n = int.from_bytes(self._slot[:4], 'big')
        require(0 <= n <= custody.MAX_RECORD_BYTES, 'ack_process_slot_size')
        return bytes(self._slot[4:4+n]) if n else None

    def close(self):
        if self._slot is not None:
            self._slot.close()
            self._slot = None

    def run(self, intent):
        a = self._attempt
        require(os.name == 'posix' and hasattr(os,'fork')
                and threading.current_thread() is threading.main_thread()
                and threading.active_count() == 1, 'ack_process_posix_required')
        with a._lock:
            require(not self._dispatched and not a._fixture_worker_claimed
                    and a._state == 'intent_retained' and type(intent) is ack.Intent
                    and intent == a._intent, 'ack_process_claim_held')
            a._fixture_worker_claimed = True
            self._dispatched = True
        read_fd = write_fd = pid = None
        status = None
        try:
            a._check()
            self._slot = mmap.mmap(-1,4+custody.MAX_RECORD_BYTES)
            read_fd,write_fd = os.pipe()
            pid = os.fork()
            if pid == 0:
                try:
                    os.close(read_fd)
                    _child(write_fd,self._slot,intent,a._writer_key)
                finally:
                    os._exit(75)
            os.close(write_fd)
            write_fd = None
            # Reuse existing bounded frame parser, with smaller ACK cap.
            raw = wire._read_frame(read_fd,a._deadline,max_bytes=ack.MAX_ACK_BYTES)
            # EOF alone is insufficient: require clean, reaped child within SAME deadline.
            while status is None:
                a._check()
                status = supervisor._poll_exit(pid)
                if status is None:
                    time.sleep(min(.005,wire._remaining(a._deadline)))
            self._reaped = True
            self._worker_exit = os.waitstatus_to_exitcode(status)
            require(self._worker_exit == 0,'ack_process_exit_not_clean')
            a._check()
            return a.accept_ack(raw)
        except BaseException as exc:
            a.restart_hold()
            if isinstance(exc,(KeyboardInterrupt,SystemExit,custody.Rejected)):
                raise
            raise custody.Rejected('ack_process_unknown_hold') from None
        finally:
            for fd in (read_fd,write_fd):
                if fd is not None:
                    try:
                        os.close(fd)
                    except OSError:
                        pass
            if pid is not None and pid > 0 and not self._reaped:
                try:
                    self._reaped = supervisor._kill_and_reap(pid)
                except OSError:
                    self._reaped = False


def retained_restart_review(journal,checkpoint,state,witness,*,retained_pin,
                            policy,custody_epoch,witness_test_key,
                            request_sha256,approval_id):
    """Read-only existing four-domain census against EXTERNALLY retained fixture pin.

    Does not store the ACK protocol intent, assert actual remote outcome, or
    repair/clear state. Even complete consumption and matching pin remain held.
    """
    epoch._pin(retained_pin)
    require(custody.hex_value(request_sha256) and custody.hex_value(approval_id,32),
            'ack_restart_identity')
    with epoch._observe_locked(journal,checkpoint,state,witness,policy=policy,
                               custody_epoch=custody_epoch,witness_test_key=witness_test_key) as seen:
        require(seen.pin == retained_pin,'ack_restart_pin_mismatch')
        blocked = dict(seen.consumption)
        require(request_sha256 in blocked['request'] and approval_id in blocked['approval'],
                'ack_restart_consumption_unknown')
        # Membership alone does not establish that the identifiers belong to one row.
        # This is solely a conservative refusal to retry, not a positive matching grant.
        return {'schema':'pm027-ack-retained-restart-hold-fixture-v1',
                'status':'retained_consumption_hold','retained_event_sha256':seen.pin.event_sha256,
                'nonce_census_complete':seen.nonce_census_complete,
                'existing_supervisor_held':seen.held,'successor_held':True,
                'retry_allowed':False,'fixture_remote_commit_verified':False,
                **dict.fromkeys(custody.FLAGS,False)}
