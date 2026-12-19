"""Opt-in Linux local journal for the cooperating municipal retention fixture.

Append-only SQLite reader reservations precede delivery reads. A crashed
reader remains protected indefinitely; only its own live session may append
release unless the separately opted-in signed orphan disposition is verified.
flock excludes cooperating instances on the same trusted local inode.
No automatic expiry/recovery, cloud fence, delete API, authenticated ownership,
rollback/replacement resistance or durable activation inventory. Reopen needs
an independently supplied fresh coherent census, not reconstructed pointers.
"""
from contextlib import closing, contextmanager
from dataclasses import asdict, replace
try:
    import fcntl
except ImportError:  # no alternate lock semantics
    fcntl = None
import os
from pathlib import Path
import sqlite3
import sys

from scripts.lantmateriet_active_version_reader import (
    ActiveReadPin, VerifiedActiveSnapshot, _read_approved_delivery,
)
from scripts.lantmateriet_local_retention_fence import LocalRetentionFence, MAX_READERS
from scripts.lantmateriet_pinned_activation import ActivationRejected, _canonical, _hash, _json
from scripts.lantmateriet_signed_activation import _authority, _hex, _transaction
from scripts.lantmateriet_pinned_version_custody import _ETAG, _match
from scripts.lantmateriet_reader_head_witness import HeadWitness, genesis, extend, provision_head
from scripts.lantmateriet_reader_head_anchor import provision_anchor, require_distinct
from scripts.lantmateriet_reader_orphan_resolution import (
    OrphanReceipt, encode_resolution, verify_record, resolution_bytes,
)
from scripts.lantmateriet_version_retention_plan import (
    Plan, Protection, _pointer_hash, plan_retention, recheck_retention,
)

MAX_EVENTS = 4096
MAX_PAYLOAD = 16384
_META = "CREATE TABLE identity (binding BLOB NOT NULL)"
_EVENTS = ("CREATE TABLE event (seq INTEGER PRIMARY KEY, session INTEGER NOT NULL, "
           "kind TEXT NOT NULL, token INTEGER NOT NULL, payload BLOB NOT NULL)")
_SCHEMA = {"identity": _META, "event": _EVENTS}


def _identity(census, registry_id, ledger_id, trusted_key, orphan_resolution_key=None, head_witness_id=None,
              head_recovery_key=None,head_anchor_id=None):
    if not _hex(registry_id,64) or registry_id == ledger_id:
        raise ActivationRejected("invalid independent journal identity")
    identity = {"registry_id":registry_id, "ledger_id":ledger_id,
        "activation_authority":_authority(ledger_id,trusted_key),
        "scope":asdict(census.scope), "municipality":census.municipality_code}
    if orphan_resolution_key is not None:
        _authority(ledger_id,orphan_resolution_key)
        if orphan_resolution_key == trusted_key:
            raise ActivationRejected("independent orphan key required")
        identity["orphan_resolution_key"] = orphan_resolution_key.hex()
    if head_witness_id is not None:
        if not _hex(head_witness_id,64) or head_witness_id in (registry_id,ledger_id):
            raise ActivationRejected("invalid independent head witness identity")
        identity["head_witness_id"] = head_witness_id
    if head_recovery_key is not None:
        _authority(ledger_id,head_recovery_key)
        if head_witness_id is None or head_recovery_key in (trusted_key,orphan_resolution_key):
            raise ActivationRejected("independent head recovery authority required")
        identity["head_recovery_key"]=head_recovery_key.hex()
    if head_anchor_id is not None:
        if (head_witness_id is None or not _hex(head_anchor_id,64)
                or head_anchor_id in (registry_id,ledger_id,head_witness_id)):
            raise ActivationRejected("independent anchor identity required")
        identity["head_anchor_id"]=head_anchor_id
    return _canonical(identity)


def provision_reader_journal(path, census, *, registry_id, ledger_id, trusted_key, orphan_resolution_key=None,
                             head_witness_id=None,head_recovery_key=None,head_anchor_id=None):
    """Explicit test-only provisioning; opening an existing journal never creates it."""
    binding = _identity(census,registry_id,ledger_id,trusted_key,orphan_resolution_key,head_witness_id,head_recovery_key,head_anchor_id)
    with Path(path).open("xb"):
        pass
    with closing(sqlite3.connect(path)) as db:
        db.execute("PRAGMA journal_mode=DELETE")
        db.execute("PRAGMA synchronous=FULL")
        with db:
            for sql in _SCHEMA.values():
                db.execute(sql)
            db.execute("INSERT INTO identity VALUES (?)",(binding,))


def provision_reader_head_witness(path,census,*,registry_id,ledger_id,trusted_key,
                                  head_witness_id,orphan_resolution_key=None,head_recovery_key=None,head_anchor_id=None):
    """Explicit independent empty witness; not a migration or catch-up path."""
    if head_witness_id is None:
        raise ActivationRejected("explicit head witness identity required")
    provision_head(path,_identity(census,registry_id,ledger_id,trusted_key,
                                  orphan_resolution_key,head_witness_id,head_recovery_key,head_anchor_id))


def provision_reader_head_anchor(path,census,*,registry_id,ledger_id,trusted_key,
                                 head_witness_id,head_anchor_id,orphan_resolution_key=None,head_recovery_key=None):
    """Provision empty trusted synthetic anchor, never materialize from witness."""
    binding=_identity(census,registry_id,ledger_id,trusted_key,orphan_resolution_key,
                      head_witness_id,head_recovery_key,head_anchor_id)
    provision_anchor(path,binding)


class _Journal:
    def __init__(self,path,binding,witness=None,*,recovery_only=False):
        if sys.platform != "linux" or fcntl is None:
            raise ActivationRejected("Linux flock required")
        self.path, self.binding, self.witness = Path(path), binding, witness
        self.recovery_only = recovery_only
        if recovery_only and witness is None:
            raise ActivationRejected("recovery requires witness")
        if ("head_witness_id" in _json(binding)) != (witness is not None):
            raise ActivationRejected("required head witness unavailable")
        self.file = self.path.open("r+b")
        try:
            fcntl.flock(self.file.fileno(),fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.session = None
            if not recovery_only:
                self.session = self.append("START")
        except BaseException:
            self.file.close()
            raise

    def close(self):
        self.file.close()

    @contextmanager
    def transaction(self):
        if self.file.closed:
            raise ActivationRejected("journal closed")
        st = self.path.stat()
        opened = os.fstat(self.file.fileno())
        if (st.st_dev,st.st_ino) != (opened.st_dev,opened.st_ino):
            raise ActivationRejected("journal inode changed")
        uri = self.path.resolve().as_uri() + "?mode=rw"
        with closing(sqlite3.connect(uri,uri=True,timeout=5,isolation_level=None)) as db:
            if db.execute("PRAGMA journal_mode").fetchone() != ("delete",):
                raise ActivationRejected("unexpected journal mode")
            db.execute("PRAGMA synchronous=FULL")
            db.execute("BEGIN IMMEDIATE")
            try:
                actual = {name:(kind,sql) for name,kind,sql in db.execute(
                    "SELECT name,type,sql FROM sqlite_master WHERE name NOT GLOB 'sqlite_*'")}
                if (actual != {k:("table",v) for k,v in _SCHEMA.items()}
                        or db.execute("SELECT binding FROM identity LIMIT 2").fetchall() != [(self.binding,)]
                        or db.execute("PRAGMA quick_check(1)").fetchone() != ("ok",)):
                    raise ActivationRejected("invalid journal identity or schema")
                yield db
                db.execute("COMMIT")
            except BaseException:
                if db.in_transaction:
                    db.execute("ROLLBACK")
                raise

    def scan(self,db):
        # Bound row count and read only bounded payloads (including corrupt rows).
        rows = db.execute("""SELECT seq,session,kind,token,
                        CASE WHEN length(payload)<=? THEN payload ELSE NULL END
                        FROM event ORDER BY seq LIMIT ?""",(MAX_PAYLOAD,MAX_EVENTS+1)).fetchall()
        if len(rows)>MAX_EVENTS:
            raise ActivationRejected("journal event cap")
        active, session, held = {}, 0, False
        nonces = set()
        for expected,(seq,owner,kind,token,raw) in enumerate(rows,1):
            if (seq != expected or type(owner) is not int or type(token) is not int
                    or type(raw) is not bytes):
                raise ActivationRejected("invalid journal event")
            if kind == "START" and owner == seq and token == 0 and not raw:
                session = seq
            elif owner != session or session == 0:
                raise ActivationRejected("invalid journal session")
            elif kind == "ADMIT" and token == seq and raw and not held:
                obj = _json(raw)
                if (set(obj) != {"approval","pointer_sha256","pointer_etag"}
                        or raw != _canonical(obj)):
                    raise ActivationRejected("malformed reader event")
                # Exact inventory matching is required for every open row.
                active[token] = (owner,raw)
            elif (kind == "RELEASE" and not raw and not held and token in active
                    and active[token][0] == owner):
                del active[token]
            elif kind == "ORPHAN_ACK" and not held:
                intent = verify_record(raw,binding=self.binding,session=session,revision=seq-1,
                                       token=token,open_rows=active)
                if intent.decision_nonce in nonces:
                    raise ActivationRejected("duplicate orphan decision nonce")
                nonces.add(intent.decision_nonce)
                del active[token]
            elif kind == "CHANGE" and token == 0 and not raw and not held:
                pass
            elif kind == "HOLD" and token == 0 and not raw:
                held = True
            else:
                raise ActivationRejected("invalid journal event transition")
        return len(rows),session,held,active

    def _head(self,db,limit=None):
        head,rev = genesis(self.binding),0
        for seq,owner,kind,token,raw in db.execute(
                "SELECT seq,session,kind,token,payload FROM event ORDER BY seq LIMIT ?",
                (MAX_EVENTS if limit is None else limit,)):
            head,rev = extend(head,seq,owner,kind,token,raw),seq
        return rev,head

    def inspect(self):
        with self.transaction() as db:
            state = self.scan(db)
            if self.witness is not None:
                self.witness.verify(self._head(db))
            if state[1] != self.session:
                raise ActivationRejected("journal session changed")
            return state

    def append(self,kind,token=0,raw=b""):
        if self.recovery_only:
            raise ActivationRejected("recovery-only journal cannot append")
        with self.transaction() as db:
            rev,session,held,active = self.scan(db)
            if self.witness is not None:
                before = self._head(db)
                self.witness.verify(before)
            if rev >= MAX_EVENTS or (held and kind not in ("START","HOLD")):
                raise ActivationRejected("journal HOLD or capacity")
            seq = rev+1
            if kind == "START":
                owner = seq
            else:
                if self.session != session:
                    raise ActivationRejected("stale journal session")
                owner = session
            if kind == "ADMIT":
                token = seq
            if kind == "RELEASE" and (token not in active or active[token][0] != owner):
                raise ActivationRejected("not this session's open reservation")
            db.execute("INSERT INTO event VALUES (?,?,?,?,?)",(seq,owner,kind,token,raw))
            self.scan(db)  # validate all transitions before durable commit
            if self.witness is not None:
                after = self._head(db)
                # Journal insert is still uncommitted. PREPARE is independently
                # durable before journal commit. Any uncertainty remains pending.
                self.witness.prepare(before,after)
        if self.witness is not None:
            self.witness.confirm(before,after)
            self.witness.verify(after)
        return seq


class DurableReaderFence(LocalRetentionFence):
    """Same local coordinator, explicitly opted into a persistent journal."""

    def __init__(self,transport,census,*,reader_path,registry_id,path,ledger_id,trusted_key,clock,grace_seconds,
                 orphan_resolution_key=None,head_witness_path=None,head_witness_id=None,head_recovery_key=None,
                 head_anchor_path=None,head_anchor_id=None):
        super().__init__(transport,census,path=path,ledger_id=ledger_id,trusted_key=trusted_key,
                         clock=clock,grace_seconds=grace_seconds)
        if Path(reader_path).resolve() == Path(path).resolve():
            raise ActivationRejected("reader and activation journals must be distinct")
        if (head_witness_path is None)!=(head_witness_id is None):
            raise ActivationRejected("head witness identity/path must be paired")
        if (head_anchor_path is None)!=(head_anchor_id is None):
            raise ActivationRejected("anchor identity/path must be paired")
        if head_anchor_path is not None:
            if head_witness_path is None:
                raise ActivationRejected("anchor requires witness")
            require_distinct(reader_path,path,head_witness_path,head_anchor_path)
        binding = _identity(census,registry_id,ledger_id,trusted_key,orphan_resolution_key,
                            head_witness_id,head_recovery_key,head_anchor_id)
        self._witness = None
        if head_witness_path is not None:
            if Path(head_witness_path).resolve() in (Path(reader_path).resolve(),Path(path).resolve()):
                raise ActivationRejected("head witness must be distinct")
            self._witness = HeadWitness(head_witness_path,binding,anchor_path=head_anchor_path)
        try:
            self._journal = _Journal(reader_path,binding,self._witness)
        except BaseException:
            if self._witness is not None:
                self._witness.close()
            raise
        try:
            self._census = replace(self._census,revision=self._journal.session)
            self._held = self._journal.inspect()[2]
            # Unknown references in the supplied inventory do not disappear.
            self._journal_protections()
        except BaseException:
            self._journal.close()
            if self._witness is not None:
                self._witness.close()
            raise

    def close(self):
        with self._lock:
            if self._readers:
                raise ActivationRejected("live reader contexts remain")
            self._journal.close()
            if self._witness is not None:
                self._witness.close()

    def _record(self,kind,token=0,raw=b""):
        rev = self._journal.append(kind,token,raw)
        self._census = replace(self._census,revision=rev)
        return rev

    def _advance(self):
        self._record("CHANGE")

    def _hold(self):
        self._held = True
        try:
            self._record("HOLD")
        except Exception:
            # Local HOLD remains even if persist failed. No release on this
            # instance; loss/rollback of durable evidence is not protected.
            pass

    def _journal_protections(self):
        rev,_,held,active = self._journal.inspect()
        if rev != self._census.revision or held != self._held:
            raise ActivationRejected("journal state changed")
        approvals = {_canonical(asdict(d.approval)):d.approval for d in self._census.deliveries}
        found = {}
        for _,raw in active.values():
            obj = _json(raw)
            if set(obj) != {"approval","pointer_sha256","pointer_etag"}:
                raise ActivationRejected("invalid reader pin envelope")
            a = approvals.get(_canonical(obj["approval"]))
            if (a is None or obj["pointer_sha256"] != _pointer_hash(a)
                    or not _match(_ETAG,obj["pointer_etag"])
                    or raw != _canonical(asdict(ActiveReadPin(a,obj["pointer_sha256"],obj["pointer_etag"])))):
                raise ActivationRejected("open reader not in exact inventory")
            found[a] = Protection("reader",a)
        return tuple(found.values()),len(active)

    def _guard(self):
        self._journal_protections()
        return super()._guard()

    def _fresh(self):
        self._guard()
        refs,_ = self._journal_protections()
        return replace(self._census,protections=self._census.protections+refs)

    def _bind_plan(self,plan):
        if plan.status != "CANDIDATE_ONLY":
            return plan
        return replace(plan,evidence_sha256=_hash(_canonical({
            "journal":_hash(self._journal.binding),"session":self._journal.session,
            "census":plan.evidence_sha256})))

    def plan(self):
        with self._lock:
            try:
                return self._bind_plan(plan_retention(self._fresh(),grace_seconds=self._grace))
            except Exception:
                self._hold()
                return Plan("HOLD","durable fence observation unavailable")

    def recheck(self,original):
        with self._lock:
            try:
                fresh = self._fresh()
                base = plan_retention(fresh,grace_seconds=self._grace)
                bound = self._bind_plan(base)
                if (type(original) is not Plan or bound.status != "CANDIDATE_ONLY"
                        or original.evidence_sha256 != bound.evidence_sha256):
                    return Plan("HOLD","journal session or census changed")
                return self._bind_plan(recheck_retention(
                    replace(original,evidence_sha256=base.evidence_sha256),fresh,grace_seconds=self._grace))
            except Exception:
                self._hold()
                return Plan("HOLD","durable fence observation unavailable")

    def resolve_local_orphan(self,intent,signature):
        """One signed, supervised previous-session ACK, never a delete grant.

        Only the exact START/ADMIT/START sequence is eligible in this initial
        fixture; no legacy migration, other session, TTL, or generic PID proof.
        The independent signer attests the trusted supervisor's exit witness.
        """
        with self._lock:
            message = resolution_bytes(intent)
            self._guard()
            authority = _json(self._journal.binding).get("orphan_resolution_key")
            if not _hex(authority,64):
                raise ActivationRejected("orphan resolution not provisioned")
            with _transaction(self._path,self._ledger_id,self._key) as (db,extended):
                if (not extended or db.execute("SELECT fingerprint FROM resolution_authority").fetchone()
                        == (_hash(bytes.fromhex(authority)),)):
                    raise ActivationRejected("independent orphan signer required")
            now = self._tick()
            raw = encode_resolution(intent,signature,now)
            rev,session,held,active = self._journal.inspect()
            # Prevalidate before dispatch; append scan rechecks atomically.
            checked = verify_record(raw,binding=self._journal.binding,session=session,
                     revision=rev,token=intent.witness.token,open_rows=active)
            if checked != intent or held or self._readers:
                raise ActivationRejected("not a quiescent local fixture")
            try:
                new_rev = self._record("ORPHAN_ACK",token=intent.witness.token,raw=raw)
            except Exception:
                self._hold()
                raise
            return OrphanReceipt(_hash(message),intent.witness.reservation_sha256,
                                 intent.witness.token,new_rev)

    @contextmanager
    def read(self,pin):
        with self._lock:
            if type(pin) is not ActiveReadPin or pin != self._census.active:
                raise ActivationRejected("stale reader pin")
            try:
                adapter = self._guard()
                _,count = self._journal_protections()
                if count >= MAX_READERS:
                    raise ActivationRejected("durable reader capacity")
                raw = _canonical(asdict(pin))
                if len(raw)>MAX_PAYLOAD:
                    raise ActivationRejected("reader pin cap")
                token = self._record("ADMIT",raw=raw)
                # ADMIT committed before releasing the lock or reading any
                # package/manifest body. No TTL/clock-based release.
                self._readers[token] = pin.approval
            except Exception:
                self._hold()
                raise
        try:
            try:
                package,manifest = _read_approved_delivery(adapter,pin.approval)
            except Exception:
                with self._lock:
                    self._hold()
                raise
            yield VerifiedActiveSnapshot(pin,package,manifest)
        finally:
            with self._lock:
                try:
                    if not self._held:
                        self._record("RELEASE",token=token)
                except Exception:
                    self._hold()
                    raise
                finally:
                    del self._readers[token]
