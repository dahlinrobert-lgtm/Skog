"""MRR-006a5: compose existing synthetic transfer, delta, CAS and recovery.

Only a generated ZIP containing one canonical fictional JSON observation is
accepted, not a real SGU ZIP, GeoPackage, URL, network or production adapter.
Caller pins are fixture evidence, not authenticated owner authorization.
"""
from contextlib import closing
import io
import zipfile

from scripts import sgu_mineral_rights_synthetic_tail as t
from scripts import sgu_mineral_rights_synthetic_transfer as transfer

s, c, d = t.s, t.c, t.d
need = c.need
SCHEMA = "mrr006a5-synthetic-pipeline-v1"


def _identity(observation, day):
    need(type(observation) is bytes and 0 < len(observation) <= d.MAX_BYTES, "observation bound")
    obj = c._decode(observation)
    need(type(obj) is dict and obj.get("schema") == d.SCHEMA and obj.get("scope") == d.SCOPE
         and obj.get("day") == day and d._sha(obj.get("source_sha256")), "observation identity")
    d._day(day)
    return obj


def fixture_response(observation):
    """Fixed stored ZIP, no extractor; exact package regenerated for comparison."""
    need(type(observation) is bytes and 0 < len(observation) <= d.MAX_BYTES, "fixture bound")
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_STORED) as archive:
        entry = zipfile.ZipInfo("synthetic-observation.json", (2026, 1, 1, 0, 0, 0))
        entry.create_system = 3
        entry.external_attr = 0o600 << 16
        archive.writestr(entry, observation)
    body = stream.getvalue()
    need(len(body) <= transfer.MAX_COMPRESSED, "package bound")
    return (b"HTTP/1.1 200 OK\r\nContent-Type: application/zip\r\nContent-Length: "
            + str(len(body)).encode("ascii") + b"\r\n\r\n" + body)


def fixture_approval(mode, prefix, prior_head, day, observation, response, receipt):
    """Build exact bytes for a synthetic caller to pin separately before use."""
    s._pins(prefix)
    need(mode in s.MODES and len(prefix) < c.MAX_ATTEMPTS and d._sha(prior_head), "approval scope")
    obj = _identity(observation, day)
    need(type(response) is bytes and 0 < len(response) <= transfer.HEADER_CAP + transfer.MAX_COMPRESSED
         and type(receipt) is bytes and 0 < len(receipt) <= c.MAX_ANCHOR, "approval input")
    return d._raw(dict(schema=SCHEMA, scope=d.SCOPE, mode=mode, day=day,
                       revision=len(prefix), prior_head=prior_head,
                       prefix_sha256=c.sha(d._raw(list(prefix))), observation_sha256=c.sha(observation),
                       source_token=obj["source_sha256"], response_sha256=c.sha(response),
                       transfer_receipt_sha256=c.sha(receipt), synthetic_only=True))


def _validate(mode, prefix, prior_head, day, observation, response, receipt, approval, approval_pin):
    need(type(approval) is bytes and 0 < len(approval) <= c.MAX_ANCHOR
         and d._sha(approval_pin) and c.sha(approval) == approval_pin, "approval pin")
    expected = fixture_approval(mode, prefix, prior_head, day, observation, response, receipt)
    need(approval == expected, "approval binding")
    # Real generated transfer/staging, independently repeated before any DB write.
    # An asserted PASS or matching length alone is insufficient.
    actual = transfer.rehearse_transfer(response)
    need(actual["result"] == "PASS" and receipt == d._raw(actual), "transfer receipt")
    need(response == fixture_response(observation), "package observation binding")


def _handoff(path, mode, prefix, prior_head, observation, approval_pin, head):
    need(d._sha(head), "handoff head")
    pin = c.sha(observation)
    pins = prefix + (pin,)
    full = s.audit(path, mode, pins, head)
    need(full["restored"][-1] == observation, "attempt readback")
    # Regenerate disposition against last accepted observation before this attempt,
    # even when the exact transaction is being replayed after an uncertain commit.
    previous = None
    for raw in full["restored"][:-1]:
        if d.compare(previous, raw)["result"] in ("BASELINE", "DELTA"):
            previous = raw
    delta = d.compare(previous, observation)
    accepted = observation if delta["result"] in ("BASELINE", "DELTA") else previous
    need(full["latest"] == accepted, "accepted readback")
    # Confirm the approved predecessor even on independent readback.
    with closing(s._connect(path)) as db:
        row = db.execute("SELECT prev FROM attempts WHERE seq=?", (len(prefix),)).fetchone()
        need(row == (prior_head,), "approved predecessor")
    manifest = None
    if accepted is not None:
        manifest = t.prepare_manifest(path, mode, pins, head, len(prefix))
        tail = t.restore_tail(path, mode, pins, manifest, c.sha(manifest))
        need(tail["target_attempt"] == observation and tail["latest"] == accepted
             and tail["accepted_count"] == full["accepted_count"]
             and not tail["full_prefix_verified"] and not tail["current_pointer_verified"],
             "tail readback")
    handoff = d._raw(dict(schema=SCHEMA, mode=mode, scope=d.SCOPE,
                          revision=full["revision"], head=head, prior_head=prior_head,
                          approval_sha256=approval_pin, observation_sha256=pin,
                          disposition=delta["result"], reason=delta["reason"],
                          delta_receipt_sha256=c.sha(d._raw(delta)),
                          change_counts=None if delta["delta"] is None else
                          {k: len(v) for k, v in delta["delta"].items()},
                          accepted_index=full["accepted_index"], accepted_sha256=full["accepted_sha256"],
                          full_audit_verified=True, tail_verified=manifest is not None,
                          tail_manifest_sha256=c.sha(manifest) if manifest else None,
                          actual_source_attempts=0, production_authorized=False,
                          publication_authorized=False, customer_events=[]))
    return handoff, manifest


def advance(path, mode, prefix, prior_head, day, observation, response, receipt, approval, approval_pin):
    """Rehearse move/retry. Preflight errors never append; post-commit errors
    require exact replay and full readback, not unconditional rollback claims.
    """
    _validate(mode, prefix, prior_head, day, observation, response, receipt, approval, approval_pin)
    commit = s.append(path, mode, prefix, prior_head, observation, c.sha(observation))
    handoff, manifest = _handoff(path, mode, prefix, prior_head, observation, approval_pin, commit["head"])
    return dict(transaction=commit["result"], head=commit["head"], handoff=handoff, manifest=manifest)


def verify_handoff(path, mode, prefix, prior_head, day, observation, response, receipt,
                   approval, approval_pin, expected_head, handoff, handoff_pin, manifest):
    """Fresh full audit plus exact anchored restore; not an authority/promotion gate."""
    need(type(handoff) is bytes and 0 < len(handoff) <= c.MAX_ANCHOR
         and d._sha(handoff_pin) and c.sha(handoff) == handoff_pin, "handoff pin")
    _validate(mode, prefix, prior_head, day, observation, response, receipt, approval, approval_pin)
    rebuilt, anchor = _handoff(path, mode, prefix, prior_head, observation, approval_pin, expected_head)
    need(handoff == rebuilt and manifest == anchor, "handoff equivalence")
    return True
