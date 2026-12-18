"""Integrated offline claim-before-handoff; no live writer or authority.

The same existing fifth local fixture file consumes the ACK intent once.
All five local files remain in one restorable domain. A matching claim is
not an approval, remote commit, or independent custody proof.
"""
from scripts import rewetting_pilot_custody_ack_process_rehearsal as process
from scripts import rewetting_pilot_lineage_authority_rehearsal as lineage
from scripts import rewetting_pilot_custody_ack_rehearsal as ack
from scripts import rewetting_pilot_remote_custody_rehearsal as custody


def run_bound_worker(worker,intent,authority,*,old_policy,old_custody_epoch):
    custody.require(type(worker) is process.FixtureWorker and
                    type(authority) is lineage.DurableAckAuthority,
                    "ack_lineage_fixture_required")
    a=worker._attempt
    try:
        with a._lock:
            custody.require(a._state=="intent_retained" and not a._fixture_worker_claimed
                            and type(intent) is ack.Intent and intent==a._intent,
                            "ack_lineage_intent_required")
            custody.require(len(set((*authority._keys,a._reader_key,a._writer_key)))==6,
                            "ack_lineage_distinct_fixture_keys")
            a._check()
            # Exact durable claim and readback before worker sees the envelope.
            claim=authority.claim(intent,old_policy=old_policy,old_custody_epoch=old_custody_epoch)
            a._check()
        result=worker.run(intent)
        return {**result,"fixture_lineage_claim_receipt_sha256":claim["receipt_sha256"],
                "fixture_lineage_intent_sha256":claim["intent_sha256"]}
    except BaseException:
        a.restart_hold()
        raise
