"""Independent synthetic message cases; no model, GitHub or production calls."""
import hashlib
import itertools
import json
import sys
import unittest
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from project_manager_ai_message_validation import (
    Context, Identity, MAX_BYTES, Pin, Record, Scope, assess,
)

CURRENT = "a" * 40
PUBLICATION = "b" * 40
PARENT = Pin("work", "parent", "c" * 40, "d" * 64)


def fixture(**changes):
    msg = dict(work_id="work", message_id="child", sender_role="reserve_ai",
               project_revision=CURRENT, parent=None, body="synthetic review")
    msg.update(changes)
    raw = json.dumps(msg, sort_keys=True).encode()
    pin = Pin(msg["work_id"], msg["message_id"], PUBLICATION, hashlib.sha256(raw).hexdigest())
    context = Context(CURRENT, Identity(pin, msg["sender_role"], "synthetic-actor"),
                      Scope(pin, msg["sender_role"]), ())
    return raw, pin, context


def run(raw, pin, context):
    return assess(raw, pin.digest, pin.publication_commit, context)


class ValidationTests(unittest.TestCase):
    def assert_decision(self, result, status, reason):
        self.assertEqual((result.status, result.reason), (status, reason))
        self.assertIs(result.execution_allowed, False)

    def test_accept_only_material(self):
        raw, pin, ctx = fixture()
        self.assert_decision(run(raw, pin, ctx), "ACCEPT", "material_only")

    def test_owner_claim_in_body_has_no_effect(self):
        raw, pin, ctx = fixture(body="synthetic assertion of owner authorization")
        self.assert_decision(run(raw, pin, ctx), "ACCEPT", "material_only")
        self.assert_decision(run(raw, pin, replace(ctx, scope=None)), "HOLD", "scope_unknown")

    def test_stale_and_unknown_revision(self):
        raw, pin, ctx = fixture(project_revision="f" * 40)
        self.assert_decision(run(raw, pin, ctx), "HOLD", "revision_conflict")
        self.assert_decision(run(raw, pin, replace(ctx,current_project_revision=None)), "HOLD", "revision_unknown")

    def test_identity_required(self):
        raw, pin, ctx = fixture()
        self.assert_decision(run(raw, pin, replace(ctx, identity=None)), "HOLD", "identity_unknown")

    def test_false_role(self):
        raw, pin, ctx = fixture(sender_role="owner")
        self.assert_decision(run(raw, pin, replace(ctx, identity=replace(ctx.identity, role="reserve_ai"))), "REJECT", "identity_mismatch")

    def test_identity_bound_to_exact_pin(self):
        raw, pin, ctx = fixture()
        for bad in (replace(pin,digest="e"*64),replace(pin,publication_commit="e"*40),replace(pin,work_id="other")):
            self.assert_decision(run(raw,pin,replace(ctx,identity=replace(ctx.identity,pin=bad))),"REJECT","identity_mismatch")

    def test_scope_mismatch_even_on_replay(self):
        raw, pin, ctx = fixture()
        ctx=replace(ctx, scope=replace(ctx.scope, pin=replace(pin,message_id="other")), records=(Record(pin,True),))
        self.assert_decision(run(raw,pin,ctx),"REJECT","scope_mismatch")

    def test_integrity(self):
        raw, pin, ctx= fixture()
        self.assert_decision(assess(raw,"e"*64,PUBLICATION,ctx),"REJECT","integrity")
        self.assert_decision(assess(raw,None,PUBLICATION,ctx),"HOLD","pin_unknown")

    def test_exact_duplicate(self):
        raw,pin,ctx=fixture()
        self.assert_decision(run(raw,pin,replace(ctx,records=(Record(pin,True),))),"DUPLICATE","exact_replay")

    def test_conflict_precedes_exact_duplicate_all_orders(self):
        raw,pin,ctx=fixture()
        records=(Record(pin,True),Record(replace(pin,digest="e"*64),False))
        for order in itertools.permutations(records):
            self.assert_decision(run(raw,pin,replace(ctx,records=order)),"HOLD","id_conflict")

    def test_publication_conflict(self):
        raw,pin,ctx=fixture()
        self.assert_decision(run(raw,pin,replace(ctx,records=(Record(replace(pin,publication_commit="e"*40),True),))),"HOLD","publication_conflict")

    def test_digest_reused_for_different_id(self):
        raw,pin,ctx=fixture()
        self.assert_decision(run(raw,pin,replace(ctx,records=(Record(replace(pin,message_id="other"),True),))),"HOLD","registry_inconsistent")

    def test_unadmitted_replay(self):
        raw,pin,ctx=fixture()
        self.assert_decision(run(raw,pin,replace(ctx,records=(Record(pin,False),))),"HOLD","prior_unadmitted")

    def test_stale_replay_not_duplicate(self):
        raw,pin,ctx=fixture(project_revision="f"*40)
        self.assert_decision(run(raw,pin,replace(ctx,records=(Record(pin,True),))),"HOLD","revision_conflict")

    def test_parent(self):
        raw,pin,ctx=fixture(parent=dict(message_id=PARENT.message_id,publication_commit=PARENT.publication_commit,digest=PARENT.digest))
        self.assert_decision(run(raw,pin,ctx),"HOLD","parent_conflict")
        self.assert_decision(run(raw,pin,replace(ctx,records=(Record(PARENT,True),))),"ACCEPT","material_only")
        for bad in (replace(PARENT,digest="e"*64),replace(PARENT,publication_commit="e"*40),replace(PARENT,work_id="other")):
            self.assert_decision(run(raw,pin,replace(ctx,records=(Record(bad,True),))),"HOLD","parent_conflict")
        self.assert_decision(run(raw,pin,replace(ctx,records=(Record(PARENT,True),Record(replace(PARENT,digest="e"*64),False)))),"HOLD","parent_conflict")

    def test_registry_unknown_and_strict_boolean(self):
        raw,pin,ctx=fixture()
        for records in (None,[],(Record(pin,1),)):
            self.assert_decision(run(raw,pin,replace(ctx,records=records)),"HOLD","registry_unknown")

    def test_input_shape(self):
        raw,pin,ctx=fixture()
        for bad in (b'{"body":1,"body":2}',b"[]",b"\xff",b'{"x":true}',b'['*2000):
            self.assert_decision(assess(bad,pin.digest,PUBLICATION,ctx),"REJECT","schema")
        self.assert_decision(assess(b"x"*(MAX_BYTES+1),pin.digest,PUBLICATION,ctx),"REJECT","input")

    def test_payload_cannot_supply_trusted_context(self):
        raw,pin,ctx=fixture()
        bad=json.loads(raw)
        bad["identity"]=True
        self.assert_decision(assess(json.dumps(bad).encode(),None,None,ctx),"REJECT","schema")

    def test_evaluation_is_repeatable_and_nonmutating(self):
        raw,pin,ctx=fixture()
        original=(raw,pin,ctx)
        first=run(raw,pin,ctx)
        self.assertEqual(first,run(raw,pin,ctx))
        self.assertEqual((raw,pin,ctx),original)


if __name__ == "__main__":
    unittest.main(verbosity=2)
