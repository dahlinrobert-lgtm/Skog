"""Offline retained-generation pre-handoff gate.

The witness is an explicitly separate in-memory fixture, not a provider,
durable external authority, trusted clock or actual approval. It survives
restoring the five local files *only while this object survives*. A recreated
witness remains a negative control. No DB, network, SDK or source contact.
"""
from dataclasses import dataclass, asdict, replace
import hmac
import threading
import time

from scripts import rewetting_pilot_custody_ack_process_rehearsal as process
from scripts import rewetting_pilot_custody_ack_rehearsal as ack
from scripts import rewetting_pilot_lineage_authority_rehearsal as lineage
from scripts import rewetting_pilot_epoch_review as epoch
from scripts import rewetting_pilot_remote_custody_rehearsal as custody

DOMAIN=b'PM027-RETAINED-GENERATION-PROOF-FIXTURE-V1\0'
MAX_AGE_NS=2_000_000_000


@dataclass(frozen=True)
class Proof:
    pin_sha256: str
    intent_sha256: str
    challenge: str
    generation: int
    stage: str
    receipt_sha256: str | None
    issued_ns: int
    mac: str


def require(ok,reason):
    custody.require(ok,reason)


def pin_digest(pin):
    epoch._pin(pin)
    return epoch._digest(asdict(pin))


def _body(proof):
    require(type(proof) is Proof and custody.hex_value(proof.pin_sha256)
            and custody.hex_value(proof.intent_sha256) and custody.hex_value(proof.challenge,32)
            and custody.integer(proof.issued_ns,0,2**63-1)
            and type(proof.generation) is int
            and ((proof.generation==0 and proof.stage=='enrolled' and proof.receipt_sha256 is None)
                 or (proof.generation==2 and proof.stage=='sealed_held'
                     and custody.hex_value(proof.receipt_sha256))), 'generation_proof_shape')
    return custody.encode({k:v for k,v in asdict(proof).items() if k!='mac'})


def sign_fixture(proof,key):
    ack.key_check(key)
    return replace(proof,mac=hmac.digest(key,DOMAIN+_body(proof),'sha256').hex())


def verify_proof(proof,*,key,expected_pin,expected_intent,challenge,generation,receipt):
    ack.key_check(key)
    expected=hmac.digest(key,DOMAIN+_body(proof),'sha256').hex()
    require(custody.hex_value(proof.mac) and hmac.compare_digest(expected,proof.mac),
            'generation_proof_mac')
    require(proof.pin_sha256==expected_pin and proof.intent_sha256==expected_intent
            and proof.challenge==challenge and proof.generation==generation
            and proof.receipt_sha256==receipt,'generation_proof_binding')
    age=time.monotonic_ns()-proof.issued_ns
    require(0<=age<MAX_AGE_NS,'generation_proof_stale')


class RetainedGenerationFixture:
    """One external fixture enrollment and two irreversible transitions.

    0 enrolled -> 1 reserved/unknown held -> 2 sealed held. No reset or
    enrollment from local state. Lock models fixture CAS, not remote durability.
    A proof of generation 0 alone never reserves or dispatches anything.
    """
    def __init__(self,retained_pin,*,fixture_key):
        ack.key_check(fixture_key)
        self._pin=pin_digest(retained_pin)
        self._key=fixture_key
        self._lock=threading.Lock()
        self._generation=0
        self._intent=None
        self._challenge=None
        self._receipt=None

    def snapshot(self):
        with self._lock:
            return {'generation':self._generation,
                    'stage':('enrolled','reserved_unknown_held','sealed_held')[self._generation],
                    'intent_sha256':self._intent,'receipt_sha256':self._receipt,
                    'successor_held':True,'retry_allowed':False,
                    **dict.fromkeys(custody.FLAGS,False)}

    def issue_enrolled_proof(self,intent_sha256,challenge):
        require(custody.hex_value(intent_sha256) and custody.hex_value(challenge,32),
                'generation_challenge')
        with self._lock:
            require(self._generation==0,'generation_already_consumed')
            return sign_fixture(Proof(self._pin,intent_sha256,challenge,0,'enrolled',
                                      None,time.monotonic_ns(),''),self._key)

    def reserve(self,proof,*,intent_sha256,challenge):
        with self._lock:
            verify_proof(proof,key=self._key,expected_pin=self._pin,
                         expected_intent=intent_sha256,challenge=challenge,generation=0,receipt=None)
            require(self._generation==0,'generation_already_consumed')
            self._intent,self._challenge=intent_sha256,challenge
            self._generation=1  # burn before any local claim or worker handoff

    def seal(self,*,intent_sha256,challenge,receipt_sha256):
        require(custody.hex_value(receipt_sha256),'generation_receipt')
        with self._lock:
            require(self._generation==1 and self._intent==intent_sha256
                    and self._challenge==challenge,'generation_seal_mismatch')
            self._receipt=receipt_sha256
            self._generation=2
            return sign_fixture(Proof(self._pin,intent_sha256,challenge,2,'sealed_held',
                                      receipt_sha256,time.monotonic_ns(),''),self._key)

    def check_sealed(self,proof,*,intent_sha256,challenge,receipt_sha256):
        with self._lock:
            verify_proof(proof,key=self._key,expected_pin=self._pin,expected_intent=intent_sha256,
                         challenge=challenge,generation=2,receipt=receipt_sha256)
            require(self._generation==2 and self._intent==intent_sha256
                    and self._challenge==challenge and self._receipt==receipt_sha256,
                    'generation_sealed_mismatch')


def run_guarded_worker(worker,intent,authority,witness,*,proof,challenge,proof_key,
                       old_policy,old_custody_epoch):
    """External fixture CAS -> local durable claim -> exact seal -> single handoff.

    All failures remain held. Prior standalone offline fixtures remain negative
    controls, never a production entry. No cross-domain atomicity is claimed;
    the conservative order can burn an attempt before a local record exists.
    """
    require(type(worker) is process.FixtureWorker and
            type(authority) is lineage.DurableAckAuthority,'generation_fixture_required')
    a=worker._attempt
    try:
        require(type(witness) is RetainedGenerationFixture,'generation_witness_required')
        ack.key_check(proof_key)
        require(custody.hex_value(challenge,32),'generation_challenge')
        with a._lock:
            require(a._state=='intent_retained' and not a._fixture_worker_claimed
                    and type(intent) is ack.Intent and intent==a._intent,
                    'generation_intent_required')
            require(len(set((*authority._keys,a._reader_key,a._writer_key,proof_key)))==7,
                    'generation_distinct_keys')
            require(challenge not in (intent.pre_challenge,intent.post_challenge,intent.ack_challenge),
                    'generation_challenge_reuse')
            a._check()
            # Exact local genesis must be read from already enrolled authority;
            # never create/repair it or infer enrollment from its bytes.
            current=authority.snapshot()
            require(current['generation']==0 and current['receipt_sha256'] is None,
                    'generation_local_not_genesis')
            p=pin_digest(authority._pin)
            verify_proof(proof,key=proof_key,expected_pin=p,expected_intent=intent.sha256,
                         challenge=challenge,generation=0,receipt=None)
            witness.reserve(proof,intent_sha256=intent.sha256,challenge=challenge)
            a._check()
            result=authority.claim(intent,old_policy=old_policy,old_custody_epoch=old_custody_epoch)
            receipt=result['receipt_sha256']
            require(result['intent_sha256']==intent.sha256,'generation_claim_mismatch')
            a._check()
            held=authority.inspect_hold(old_policy=old_policy,old_custody_epoch=old_custody_epoch,
                                        expected_receipt_sha256=receipt)
            require(held['intent_sha256']==intent.sha256 and held['receipt_sha256']==receipt,
                    'generation_readback_mismatch')
            sealed=witness.seal(intent_sha256=intent.sha256,challenge=challenge,
                                receipt_sha256=receipt)
            verify_proof(sealed,key=proof_key,expected_pin=p,expected_intent=intent.sha256,
                         challenge=challenge,generation=2,receipt=receipt)
            witness.check_sealed(sealed,intent_sha256=intent.sha256,challenge=challenge,
                                 receipt_sha256=receipt)
            # Re-read after the external seal; no claim that filesystem
            # restoration cannot race the final handoff outside this fixture.
            final=authority.inspect_hold(old_policy=old_policy,old_custody_epoch=old_custody_epoch,
                                         expected_receipt_sha256=receipt)
            require(final['intent_sha256']==intent.sha256 and final['receipt_sha256']==receipt,
                    'generation_final_readback_mismatch')
            a._check()
        outcome=worker.run(intent)
        return {**outcome,'fixture_generation':2,'fixture_generation_receipt_sha256':receipt,
                'fixture_generation_intent_sha256':intent.sha256,
                'external_generation_authority_verified':False}
    except BaseException:
        a.restart_hold()
        raise
