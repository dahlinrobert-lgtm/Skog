"""Synthetic interval tests, no network/clock/ledger authority."""
from dataclasses import replace
import socket
import unittest
from unittest.mock import patch

from scripts import rewetting_pilot_approval_contract as approval
from scripts import rewetting_pilot_clock_rehearsal as clock
from scripts import rewetting_pilot_egress_review as paired
from scripts import rewetting_pilot_plan_only as base
from test_rewetting_pilot_artifact_review import baseline, pack, expected
from test_rewetting_pilot_egress_review import egress

NOW = 1_800_000_000


class ClockTests(unittest.TestCase):
    def setUp(self):
        for name in ("getaddrinfo", "socket", "create_connection"):
            guard = patch.object(socket, name, side_effect=AssertionError("network forbidden"))
            guard.start()
            self.addCleanup(guard.stop)
        self.plan = pack(baseline())
        self.pe = expected(self.plan)
        self.census, self.ce = egress()
        receipt = paired.review(self.plan, self.pe, self.census, self.ce)
        self.decision = approval.DecisionBinding("c"*40, base.sha256(base.canonical_json(receipt)))
        self.activation = approval.ActivationClaim("d"*40, "e"*64, "789", "1", "f"*32)
        self.window = approval.Window(NOW, NOW+100, NOW+200, NOW+300)
        self.raw = approval.proposal(self.plan, self.pe, self.census, self.ce,
                                     decision=self.decision, activation=self.activation, window=self.window)
        self.digest = base.sha256(self.raw)
        self.samples = tuple(clock.SyntheticTimeSample(self.digest, "789", phase,
                                                       NOW+i*10, NOW+i*10+1)
                             for i, phase in enumerate(clock.PHASES))

    def check(self, samples=None, raw=None, digest=None, **changes):
        return clock.rehearse(self.raw if raw is None else raw,
                              self.digest if digest is None else digest,
                              self.plan, self.pe, self.census, self.ce,
                              **{"decision":self.decision,"activation":self.activation,
                                 "window":self.window,
                                 "samples":self.samples if samples is None else samples,
                                 **changes})

    def test_receipt_never_authorizes(self):
        obj = self.check()
        self.assertEqual(obj["status"],"synthetic_timing_only")
        self.assertEqual(obj["observation_budget_seconds"],30)
        for flag in ("clock_source_selected","trusted_clock_verified","sample_freshness_authenticated",
                     "trusted_owner_approval_verified","authoritative_ledger_verified",
                     "reservation_performed","source_contact_authorized","execution_allowed",
                     "live_enabled","publication_allowed"):
            self.assertIs(obj[flag],False)

    def test_request_bound(self):
        with self.assertRaises(approval.ProposalRejected):
            self.check(digest="a"*64)
        with self.assertRaises(approval.ProposalRejected):
            self.check(raw=self.raw+b"\n",digest=base.sha256(self.raw+b"\n"))

    def test_run_and_request_sample_bound(self):
        for kw in ({"request_sha256":"a"*64},{"run_id":"790"}):
            with self.assertRaises(approval.ProposalRejected):
                self.check(samples=(self.samples[0],replace(self.samples[1],**kw),self.samples[2]))

    def test_missing_extra_or_wrong_phase(self):
        for samples in (self.samples[:2],self.samples+(self.samples[2],),
                        tuple(reversed(self.samples)),(self.samples[0],self.samples[0],self.samples[2]),
                        list(self.samples)):
            with self.assertRaises(approval.ProposalRejected):
                self.check(samples=samples)

    def test_before_issue_or_at_exclusive_expiry(self):
        for sample in (replace(self.samples[0],earliest_utc_epoch=NOW-1),
                       replace(self.samples[0],latest_utc_epoch=NOW+100)):
            with self.assertRaises(approval.ProposalRejected):
                self.check(samples=(sample,*self.samples[1:]))

    def test_expiry_after_reservation(self):
        sample=replace(self.samples[1],earliest_utc_epoch=NOW+99,latest_utc_epoch=NOW+100)
        with self.assertRaisesRegex(approval.ProposalRejected,"clock_interval_outside_window"):
            self.check(samples=(self.samples[0],sample,self.samples[2]))

    def test_uncertain_order_and_rollback(self):
        for earliest in (NOW-1,NOW,NOW+1):
            sample=replace(self.samples[1],earliest_utc_epoch=earliest)
            with self.assertRaises(approval.ProposalRejected):
                self.check(samples=(self.samples[0],sample,self.samples[2]))

    def test_full_observation_budget_strictly_inside_expiry(self):
        for latest in (NOW+70,NOW+71,NOW+99):
            sample=replace(self.samples[2],earliest_utc_epoch=NOW+40,latest_utc_epoch=latest)
            with self.assertRaisesRegex(approval.ProposalRejected,"insufficient_full_observation_window"):
                self.check(samples=(*self.samples[:2],sample))
        sample=replace(self.samples[2],earliest_utc_epoch=NOW+40,latest_utc_epoch=NOW+69)
        self.assertEqual(self.check(samples=(*self.samples[:2],sample))["status"],"synthetic_timing_only")

    def test_artifact_retention_and_window_immutable(self):
        with self.assertRaises(approval.ProposalRejected):
            self.check(window=replace(self.window,expires_at_utc_epoch=NOW+101))
        with self.assertRaises(approval.ProposalRejected):
            replace(self.window,plan_artifact_expires_at_utc_epoch=NOW+99)

    def test_malformed_interval_values(self):
        for kw in ({"earliest_utc_epoch":True},{"latest_utc_epoch":NOW-1},
                   {"latest_utc_epoch":float(NOW+1)},{"phase":"authorized"},
                   {"run_id":"０１２"},{"run_id":"0"},{"request_sha256":"0"*64}):
            with self.subTest(kw=kw),self.assertRaises(approval.ProposalRejected):
                replace(self.samples[0],**kw)

    def test_sample_digest_binding(self):
        a=self.check()
        self.assertEqual(a,self.check())
        changed=replace(self.samples[2],latest_utc_epoch=NOW+25)
        b=self.check(samples=(*self.samples[:2],changed))
        self.assertNotEqual(a["sample_sha256"],b["sample_sha256"])
        self.assertEqual(a["request_sha256"],b["request_sha256"])


if __name__ == "__main__":
    unittest.main()
