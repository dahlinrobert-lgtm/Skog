"""Offline-only signed byte contract for an independent head anchor.

Uses the existing trusted local HeadAnchor as a synthetic service backend.
No sockets/SDK, no production authority, no durable replay ledger, no remote
lease, no restart recovery or hard cancellation. An uncertain client is latched
HOLD and cannot retry. The service nonce cache lasts one service instance.
"""
from secrets import token_hex
from threading import Lock
from time import monotonic_ns

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

from scripts.lantmateriet_pinned_activation import ActivationRejected, _canonical, _hash, _json
from scripts.lantmateriet_signed_activation import _epoch, _hex
from scripts.lantmateriet_reader_head_anchor import MAX_ANCHOR_STEPS, HeadAnchor

MAX_FRAME = 2048
MAX_WINDOW = 30
MAX_CALLS = 32768
DEADLINE_NS = 2_000_000_000
REQUEST = b"skog/synthetic-head-anchor/request/v1\x00"
RESPONSE = b"skog/synthetic-head-anchor/response/v1\x00"


def _pub(key):
    if type(key) is not bytes or len(key) != 32:
        raise ActivationRejected("exact Ed25519 public key required")
    return Ed25519PublicKey.from_public_bytes(key)


def _own(key):
    if not isinstance(key, Ed25519PrivateKey):
        raise ActivationRejected("synthetic signing key required")
    return key.public_key().public_bytes_raw()


def _state(value):
    if (type(value) not in (tuple,list) or len(value)!=2 or type(value[0]) is not int
            or not 0<=value[0]<=MAX_ANCHOR_STEPS or not _hex(value[1],64)):
        raise ActivationRejected("invalid anchor state")
    return tuple(value)


def _next(before,after):
    b,a=_state(before),_state(after)
    if a[0]!=b[0]+1 or a[1]==b[1]:
        raise ActivationRejected("exact successor required")
    return a


def _frame(body,key,domain):
    raw=_canonical({"body":body,"signature":key.sign(domain+_canonical(body)).hex()})
    if len(raw)>MAX_FRAME:
        raise ActivationRejected("anchor frame cap")
    return raw


def _open(raw,key,domain):
    if type(raw) is not bytes or not 0<len(raw)<=MAX_FRAME:
        raise ActivationRejected("anchor frame cap/type")
    try:
        envelope=_json(raw)
        if (set(envelope)!={"body","signature"} or type(envelope["body"]) is not dict
                or not _hex(envelope["signature"],128) or raw!=_canonical(envelope)):
            raise ActivationRejected("noncanonical anchor envelope")
        body=envelope["body"]
        key.verify(bytes.fromhex(envelope["signature"]),domain+_canonical(body))
        return body
    except (InvalidSignature, ValueError, TypeError, KeyError, RecursionError) as exc:
        raise ActivationRejected("invalid authenticated anchor frame") from exc


def _request(body,scope,requester,responder,now):
    if (set(body)!={"scope","issuer","audience","op","nonce","issued","expires","before","after"}
            or body["scope"]!=scope or body["issuer"]!=requester or body["audience"]!=responder
            or not _hex(body["nonce"],32) or not _epoch(body["issued"]) or not _epoch(body["expires"])
            or not 0<body["expires"]-body["issued"]<=MAX_WINDOW
            or not _epoch(now) or not body["issued"]<=now<body["expires"]):
        raise ActivationRejected("request identity or freshness")
    before=_state(body["before"])
    if body["op"]=="VERIFY" and body["after"] is None:
        return before,None
    if body["op"]=="CAS":
        return before,_next(before,body["after"])
    raise ActivationRejected("unknown anchor operation")


class SyntheticAnchorService:
    """Trusted cooperating single service instance, existing SQLite backend.

    Requests are authenticated before writes, cached nonces are never evicted,
    and CAS is committed durably by HeadAnchor before signing a receipt.
    The nonce cache and clock watermark themselves are not restart-durable.
    """
    def __init__(self,backend,*,client_key,server_key,clock):
        if type(backend) is not HeadAnchor:
            raise ActivationRejected("existing local anchor fixture required")
        own=_own(server_key)
        self.client=_pub(client_key)
        if client_key==own:
            raise ActivationRejected("independent requester and service keys required")
        self.scope=_hash(backend.binding)
        self.issuer,self.audience=_hash(client_key),_hash(own)
        self.backend,self.key,self.clock=backend,server_key,clock
        self.nonces=set()
        self.last=0
        self.lock=Lock()

    def _before_action(self,raw,now):
        pass  # volatile fixture; durable specialization records intent

    def _after_action(self,receipt,now):
        pass

    def dispatch(self,raw):
        body=_open(raw,self.client,REQUEST)
        with self.lock:
            now=self.clock()
            before,after=_request(body,self.scope,self.issuer,self.audience,now)
            if now<self.last or body["nonce"] in self.nonces or len(self.nonces)>=MAX_CALLS:
                raise ActivationRejected("service clock, replay or capacity")
            self.last=now
            self.nonces.add(body["nonce"])
            self._before_action(raw,now)
            with self.backend.transaction() as db:
                current=self.backend.scan(db)
            result="CONFLICT"
            if current==before:
                if after is None:
                    result="MATCH"
                else:
                    self.backend.advance(before,after)
                    self.backend.verify(after)
                    current,result=after,"APPLIED"
            now=self.clock()
            if not _epoch(now) or not self.last<=now<body["expires"]:
                raise ActivationRejected("service receipt expired or clock regressed")
            self.last=now
            receipt=_frame({"scope":self.scope,"issuer":self.audience,"audience":self.issuer,
                           "request_sha256":_hash(raw),"nonce":body["nonce"],
                           "op":body["op"],"result":result,"state":list(current),"issued":now},
                          self.key,RESPONSE)
            self._after_action(receipt,now)
            return receipt


class AnchorClient:
    """Exact-state-only caller. A dispatched uncertainty is sticky HOLD.

    A new instance is NOT authorized reconciliation of a previous uncertain
    write. Callers must never instantiate a replacement to clear a HOLD.
    This is a cooperative elapsed-time check, not a blocking I/O supervisor.
    """
    def __init__(self,*,scope,client_key,server_key,transport,clock,monotonic=monotonic_ns,
                 nonce=lambda:token_hex(16)):
        own=_own(client_key)
        self.server=_pub(server_key)
        if not _hex(scope,64) or own==server_key:
            raise ActivationRejected("independent pinned scope and keys required")
        self.scope,self.issuer,self.audience=scope,_hash(own),_hash(server_key)
        self.key,self.transport,self.clock,self.monotonic,self.nonce=client_key,transport,clock,monotonic,nonce
        self.held=False
        self.last=0
        self.nonces=set()
        self.lock=Lock()

    def verify(self,before):
        self._call("VERIFY",before,None)

    def advance(self,before,after):
        self._call("CAS",before,after)

    def _before_dispatch(self,raw,now):
        pass  # volatile fixture; durable specialization records intent

    def _after_receipt(self,response,observed):
        pass

    def _call(self,op,before,after):
        with self.lock:
            if self.held:
                raise ActivationRejected("anchor client HOLD; no automatic retry")
            self.held=True
            try:
                now,n=self.clock(),self.nonce()
                if (not _epoch(now) or now<self.last or not _hex(n,32) or n in self.nonces
                        or len(self.nonces)>=MAX_CALLS):
                    raise ActivationRejected("client clock, nonce or capacity")
                before=_state(before)
                after=None if op=="VERIFY" else _next(before,after)
                body={"scope":self.scope,"issuer":self.issuer,"audience":self.audience,
                      "op":op,"nonce":n,"issued":now,"expires":now+MAX_WINDOW,
                      "before":list(before),"after":None if after is None else list(after)}
                _request(body,self.scope,self.issuer,self.audience,now)
                raw=_frame(body,self.key,REQUEST)
                self.nonces.add(n)
                self.last=now
                start=self.monotonic()
                if type(start) is not int or start<0:
                    raise ActivationRejected("invalid monotonic time")
                self._before_dispatch(raw,now)
                response=self.transport(raw)
                end=self.monotonic()
                observed=self.clock()
                if (type(end) is not int or not 0<=end-start<DEADLINE_NS
                        or not _epoch(observed) or not now<=observed<body["expires"]):
                    raise ActivationRejected("anchor response deadline or clock")
                receipt=_open(response,self.server,RESPONSE)
                if (set(receipt)!={"scope","issuer","audience","request_sha256","nonce","op",
                                   "result","state","issued"}
                        or receipt["scope"]!=self.scope or receipt["issuer"]!=self.audience
                        or receipt["audience"]!=self.issuer or receipt["request_sha256"]!=_hash(raw)
                        or receipt["nonce"]!=n or receipt["op"]!=op
                        or not _epoch(receipt["issued"]) or not now<=receipt["issued"]<=observed
                        or receipt["result"]!=("MATCH" if after is None else "APPLIED")
                        or _state(receipt["state"])!=(before if after is None else after)):
                    raise ActivationRejected("anchor receipt not exact success")
                self._after_receipt(response,observed)
                self.last=observed
            except Exception as exc:
                raise ActivationRejected("anchor HOLD: unverified outcome") from exc
            self.held=False
