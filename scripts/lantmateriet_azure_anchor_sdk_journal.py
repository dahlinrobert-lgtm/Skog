"""Offline composition: witnessed one-shot admission, exact SDK PUT/readback.

Reuses the cooperating SQLite journal + separate local witness. No live
authority, credentials, network transport, rollback-proof storage, remote
quiescence, release or repair. Fixed public synthetic signing keys.
"""
from dataclasses import asdict, dataclass
import os
import sys
from urllib.parse import parse_qsl, urlsplit

from azure.core import MatchConditions
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from scripts.lantmateriet_pinned_activation import ActivationRejected, _canonical, _hash
from scripts.lantmateriet_signed_activation import _hex
from scripts.lantmateriet_remote_head_anchor import _frame, _open, _own
from scripts.lantmateriet_remote_anchor_supervisor_journal import (
    _provision, _seal, _unseal, _decode, MAX_RECORD, Snapshot,
)
from scripts.lantmateriet_remote_anchor_supervisor_witness import WitnessedSupervisorJournal, _locations
from scripts.lantmateriet_reader_head_anchor import provision_anchor
from scripts.lantmateriet_pinned_sdk_candidate import _etag, _NO_RETRY
from scripts.lantmateriet_azure_anchor_sdk_wire import (
    CONTROL, EVIDENCE, CONTROL_NAME, MAX_BYTES, WriteSpec, PutGate, Receipt,
    WireHold, valid_version, _headers,
)

INTENT = "anchor/9768/0001/intent.json"
OUTCOME = "anchor/9768/0001/outcome.json"
_REQUESTER = Ed25519PrivateKey.from_private_bytes(b"\x81"*32)
_OBSERVER = Ed25519PrivateKey.from_private_bytes(b"\x82"*32)
REQUEST = b"skog/synthetic-azure-sdk-journal/request/v1\x00"
OBSERVATION = b"skog/synthetic-azure-sdk-journal/observation/v1\x00"


def _binding(ledger_id):
    if not _hex(ledger_id, 64):
        raise ActivationRejected("exact fixture ledger identity required")
    return _canonical({"domain":"skog/synthetic-azure-sdk-journal/v1", "ledger":ledger_id,
                       "requester":_own(_REQUESTER).hex(), "observer":_own(_OBSERVER).hex()})


def _anchor_binding(ledger_id, anchor_id):
    if not _hex(anchor_id,64) or ledger_id == anchor_id:
        raise ActivationRejected("distinct fixture anchor identity required")
    return _canonical({"domain":"skog/synthetic-azure-sdk-journal-witness/v1",
                       "head_anchor_id":anchor_id, "supervisor_binding_sha256":_hash(_binding(ledger_id))})


def provision(root, ledger_id, anchor_path, anchor_id):
    if sys.platform != "linux":
        raise ActivationRejected("Linux fixture required")
    binding = _anchor_binding(ledger_id,anchor_id)
    root, anchor_path = _locations(root,anchor_path)
    if os.path.lexists(root) or os.path.lexists(anchor_path):
        raise ActivationRejected("fresh journal and witness required")
    _provision(root,_binding(ledger_id))
    provision_anchor(anchor_path,binding)


def signed_request(ledger_id, nonce, previous, target, etag, version):
    """Public deterministic fixture signer, not an owner authorization."""
    if type(previous) is not bytes or type(target) is not bytes:
        raise ActivationRejected("exact fixture bytes required")
    body = {"binding":_hash(_binding(ledger_id)), "nonce":nonce, "scope":"9768",
            "previous_sha256":_hash(previous),"previous_size":len(previous),
            "previous_etag":etag,"previous_version":version,"target":target.hex()}
    return _frame(body,_REQUESTER,REQUEST)


@dataclass(frozen=True)
class ReadPin:
    name: str
    sha256: str
    size: int
    etag: str
    version_id: str

    def __post_init__(self):
        if (self.name not in (CONTROL_NAME,INTENT,OUTCOME) or not _hex(self.sha256,64)
                or type(self.size) is not int or not 1<=self.size<=MAX_BYTES
                or not _etag(self.etag) or not valid_version(self.version_id)):
            raise ActivationRejected("invalid readback pin")

    @property
    def container_url(self):
        return CONTROL if self.name==CONTROL_NAME else EVIDENCE


class ReadGate:
    """Single exact-version bounded GET, independently checked at fixture wire."""
    def __init__(self,pin):
        if type(pin) is not ReadPin:
            raise ActivationRejected("exact read pin required")
        self.pin=pin
        self.started=False
        self.attempted=0
        self.forwarded=0
        self.accepted=False
        self.hook_seen=False

    def before_dispatch(self,method,url,pairs):
        self.attempted+=1
        if not self.started or self.attempted!=1:
            raise WireHold("second or unadmitted read")
        p=self.pin
        u=urlsplit(url)
        h=_headers(pairs)
        if (type(url) is not str or len(url)>1024 or method!="GET"
                or u.scheme+"://"+u.netloc+u.path!=p.container_url+"/"+p.name
                or u.fragment or parse_qsl(u.query,strict_parsing=True,max_num_fields=1)!=[("versionid",p.version_id)]
                or {k:v for k,v in h.items() if k.startswith("if-")}!={"if-match":p.etag}
                or ("range" in h and "x-ms-range" in h)
                or h.get("x-ms-range",h.get("range"))!=f"bytes=0-{p.size-1}"
                or any(k in h for k in ("authorization","cookie","x-ms-copy-source","x-ms-lease-id"))):
            raise WireHold("exact readback wire mismatch")
        self.forwarded+=1

    def accept_response(self,status,pairs,raw):
        p=self.pin
        h=_headers(pairs)
        if (self.forwarded!=1 or self.accepted or status!=206 or type(raw) is not bytes
                or len(raw)!=p.size or _hash(raw)!=p.sha256
                or h.get("content-length")!=str(p.size)
                or h.get("content-range")!=f"bytes 0-{p.size-1}/{p.size}"
                or h.get("etag")!=p.etag or h.get("x-ms-version-id")!=p.version_id
                or h.get("x-ms-error-code") or h.get("content-encoding")):
            raise WireHold("readback response mismatch")
        self.accepted=True

    def _sdk_response(self,response):
        p=self.pin
        http=response.http_response
        h=_headers([(str(k),str(v)) for k,v in http.headers.items()])
        if (self.hook_seen or http.status_code!=206 or h.get("etag")!=p.etag
                or h.get("x-ms-version-id")!=p.version_id
                or h.get("content-length")!=str(p.size)
                or h.get("content-range")!=f"bytes 0-{p.size-1}/{p.size}"):
            raise WireHold("SDK response header mismatch")
        self.hook_seen=True

    def read_once(self,container):
        if self.started or getattr(container,"url",None)!=self.pin.container_url:
            raise WireHold("one-use exact fixture reader required")
        self.started=True
        p=self.pin
        try:
            stream=container.get_blob_client(p.name,version_id=p.version_id).download_blob(
                offset=0,length=p.size,etag=p.etag,match_condition=MatchConditions.IfNotModified,
                max_concurrency=1,raw_response_hook=self._sdk_response,**_NO_RETRY)
            raw=stream.readall()
            if (self.attempted!=1 or self.forwarded!=1 or not self.accepted or not self.hook_seen
                    or stream.properties.etag!=p.etag or stream.properties.version_id!=p.version_id
                    or type(raw) is not bytes or len(raw)!=p.size or _hash(raw)!=p.sha256):
                raise WireHold("SDK readback mismatch")
        except Exception as exc:
            raise WireHold("unverified exact readback; HOLD") from exc


class SdkFixtureSession:
    """Separate injected writer/read client objects; trusted local transport."""
    def __init__(self,control,evidence,control_reader,evidence_reader,bind_gate):
        self.writers={CONTROL:control,EVIDENCE:evidence}
        self.readers={CONTROL:control_reader,EVIDENCE:evidence_reader}
        if (len({id(c) for c in (*self.writers.values(),*self.readers.values())})!=4
                or any(getattr(c,"url",None)!=url for group in (self.writers,self.readers)
                       for url,c in group.items())):
            raise ActivationRejected("distinct exact fixture clients required")
        self.bind_gate=bind_gate

    def put(self,spec):
        gate=PutGate(spec)
        self.bind_gate(gate)
        return gate.put_once(self.writers[spec.container_url])

    def verify(self,pin):
        gate=ReadGate(pin)
        self.bind_gate(gate)
        gate.read_once(self.readers[pin.container_url])


def _receipt(value,spec):
    if type(value) is not dict or set(value)!={"name","sha256","etag","version_id"}:
        raise ActivationRejected("receipt shape")
    r=Receipt(**value)
    if (r.name!=spec.name or r.sha256!=_hash(spec.raw) or not _etag(r.etag)
            or not valid_version(r.version_id) or r.etag==spec.expected_etag
            or r.version_id==spec.previous_version):
        raise ActivationRejected("receipt binding")
    return r


def _pin(r,spec):
    return ReadPin(r.name,r.sha256,len(spec.raw),r.etag,r.version_id)


class SdkJournal(WitnessedSupervisorJournal):
    _binding_for=staticmethod(_binding)
    _anchor_binding_for=staticmethod(_anchor_binding)

    def _plan(self,request):
        b=_open(request,_REQUESTER.public_key(),REQUEST)
        if (set(b)!={"binding","nonce","scope","previous_sha256","previous_size","previous_etag",
                    "previous_version","target"} or b["binding"]!=_hash(self.binding)
                or b["scope"]!="9768" or not _hex(b["nonce"],32)):
            raise ActivationRejected("signed request scope/identity")
        prev=ReadPin(CONTROL_NAME,b["previous_sha256"],b["previous_size"],
                     b["previous_etag"],b["previous_version"])
        target=_decode(b["target"],512)
        if _hash(target)==prev.sha256:
            raise ActivationRejected("distinct target required")
        return prev,WriteSpec(INTENT,request),WriteSpec(CONTROL_NAME,target,prev.etag,prev.version_id)

    def _admission(self,request):
        self._plan(request)
        return {"binding":_hash(self.binding),"phase":"ADMISSION","request":request.hex(),
                "request_sha256":_hash(request),"hold":True,"release":False}

    def _evidence(self,request,intent,commit):
        return _frame({"binding":_hash(self.binding),"request_sha256":_hash(request),
                       "intent":asdict(intent),"control":asdict(commit),
                       "state":"READBACK_VERIFIED_FIXTURE_ONLY","hold":True},
                      _OBSERVER,OBSERVATION)

    def _outcome(self,admission_raw,request,ri,rc,ro):
        _,intent,control=self._plan(request)
        ri=_receipt(asdict(ri),intent)
        rc=_receipt(asdict(rc),control)
        evidence=self._evidence(request,ri,rc)
        ro=_receipt(asdict(ro),WriteSpec(OUTCOME,evidence))
        return {"binding":_hash(self.binding),"phase":"OUTCOME","admission_sha256":_hash(admission_raw),
                "intent":asdict(ri),"control":asdict(rc),"outcome":asdict(ro),
                "observation_sha256":_hash(evidence),"state":"READBACK_VERIFIED_KEEP_HOLD",
                "hold":True,"release":False}

    def _request_bytes(self,a):
        return _decode(a["request"],2048)

    def _scan(self,db):
        rows=db.execute("SELECT seq,CASE WHEN length(payload)<=? THEN payload END "
                        "FROM event ORDER BY seq LIMIT 3",(MAX_RECORD,)).fetchall()
        if len(rows)>2 or [r[0] for r in rows]!=list(range(1,len(rows)+1)):
            raise ActivationRejected("journal transition")
        if not rows:
            return Snapshot("EMPTY_KEEP_HOLD"),None
        raw=rows[0][1]
        a=_unseal(raw)
        try:
            request=self._request_bytes(a)
            if _canonical(a)!=_canonical(self._admission(request)):
                raise ActivationRejected("admission mismatch")
            if len(rows)==1:
                return Snapshot("PENDING_KEEP_HOLD",_hash(request)),raw
            o=_unseal(rows[1][1])
            expected=self._outcome(raw,request,Receipt(**o["intent"]),Receipt(**o["control"]),
                                   Receipt(**o["outcome"]))
            if _canonical(o)!=_canonical(expected):
                raise ActivationRejected("outcome mismatch")
            return Snapshot(o["state"],_hash(request),_hash(rows[1][1])),raw
        except (KeyError,TypeError,ValueError) as exc:
            raise ActivationRejected("invalid SDK journal") from exc

    def _perform(self,request,session,admission_raw,*,before_control=None):
        prev,intent,control=self._plan(request)
        session.verify(prev)
        ri=session.put(intent)
        session.verify(_pin(ri,intent))
        if before_control is not None:
            before_control()
        rc=session.put(control)
        session.verify(_pin(rc,control))
        evidence=WriteSpec(OUTCOME,self._evidence(request,ri,rc))
        ro=session.put(evidence)
        session.verify(_pin(ro,evidence))
        return self._outcome(admission_raw,request,ri,rc,ro)

    def run(self,request,session):
        if type(session) is not SdkFixtureSession:
            raise ActivationRejected("exact SDK fixture session required")
        admission=self._admission(request)
        with self.lock:
            with self._transaction() as db:
                self._verify(db)
                if self._scan(db)[0].state!="EMPTY_KEEP_HOLD":
                    raise ActivationRejected("admission consumed; HOLD")
                self._append(db,1,admission)
            # No SDK action, even read, before paired admission is committed.
            admission_raw=_seal(admission)
            outcome=self._perform(request,session,admission_raw)
            with self._transaction() as db:
                self._verify(db)
                snapshot,stored=self._scan(db)
                if snapshot.state!="PENDING_KEEP_HOLD" or stored!=admission_raw:
                    raise ActivationRejected("pending admission changed")
                self._append(db,2,outcome)
                return self._scan(db)[0]
