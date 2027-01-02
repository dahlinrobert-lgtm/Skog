from dataclasses import replace
import os
import unittest
from unittest.mock import patch

import sks_samrad_custody_readiness_f4b as f
import sks_samrad_historical_membership_f4a as f4a
from scripts.samrad_archive_receipt import canonical, decode, sha, validate_payload
import test_sks_samrad_historical_membership_f4a as national_fixture
import test_samrad_committed_history as existing_fixture


class CustodyReadiness(unittest.TestCase):
    def setUp(self):
        # Existing fixture uses local file:// clone/fetch only, explicitly disallow all other protocols.
        guard=patch.dict(os.environ,{"GIT_ALLOW_PROTOCOL":"file","GIT_CONFIG_NOSYSTEM":"1",
                                     "GIT_CONFIG_GLOBAL":os.devnull})
        guard.start();self.addCleanup(guard.stop)
        self.n=national_fixture.HistoricalMembership("test_multiple_products_progress_and_baseline")
        self.addCleanup(self.n.doCleanups)
        self.n.setUp()
        self.l=existing_fixture.CommittedHistoryTests("test_seed_only_no_orphan_and_no_publication_authority")
        self.addCleanup(self.l.doCleanups)
        self.l.setUp()
        self.rule=existing_fixture.RULE

    def pins(self,*,head=None,tail=None,**changes):
        p=f.CustodyPins(self.l.seed,existing_fixture.SCOPE_HASH,tail or self.l.tail,
                        head or self.l.head,self.l.pins["manifest_sha256"],
                        self.l.pins["archive_sha256"],self.l.pins["latest_sha256"],
                        sha(canonical(self.rule)),existing_fixture.NOW,86400)
        return replace(p,**changes)

    def inspect(self,p=None,pin=None,rule=None):
        p=p or self.pins()
        return f.inspect_existing(self.l.ledger,self.l.reader,self.l.baseline_data,p,
                                  pin or f.custody_pin(p),rule or self.rule)

    def review(self,p=None,evidence=True):
        p=p or self.pins()
        r=f.review(self.l.ledger,self.l.reader,self.l.baseline_data,p,f.custody_pin(p),self.rule,
                   self.n.cp,self.n.bp,self.n.sp,self.n.control,self.n.plan,self.n.pin,self.n.current,
                   evidence=self.n.evidence if evidence else None,
                   evidence_pin=self.n.proof if evidence else None)
        self.assertEqual(r.status,"HOLD")
        self.assertFalse(r.production_authorized or r.national_migration_authorized
                         or r.dispatch_authorized or r.publication_authorized)
        return r

    def test_existing_seed_and_orphan_not_admitted(self):
        path,raw,_,_=existing_fixture.observation(4)
        self.l.write(self.l.reader/path,raw)
        r=self.inspect()
        self.assertEqual((r.members,r.receipt_count,r.latest_freshness),(1,0,"stale"))
        self.assertFalse(r.source_total_reconciled or r.publication_authorized)

    def test_existing_daily_monthly_and_separate_complete_national_remain_hold(self):
        previous=self.l.complete(self.l.candidate(2))
        self.l.complete(self.l.candidate(3,previous),"monthly")
        self.n.reserve();self.n.other();self.n.finish()
        r=self.review()
        self.assertEqual((r.existing.members,r.existing.receipt_count),(3,2))
        self.assertEqual(r.national_status,"COMPLETE_FIXTURE_ONLY")
        self.assertIn("native_configured_scope_not_national_reconciliation",r.blockers)
        self.assertIn("national_original_custody_and_scope_adapter_missing",r.blockers)
        self.assertFalse(r.existing.source_total_reconciled)

    def test_missing_national_baseline_is_not_legacy_fallback(self):
        r=self.review(evidence=False)
        self.assertEqual(r.existing.members,1)
        self.assertEqual(r.national_status,"NO_BASELINE_FIXTURE_ONLY")
        self.assertIsNone(r.national_observed_day)
        self.assertIn("national_fixture_not_complete",r.blockers)

    def test_pending_before_and_after_ref_write(self):
        pins=self.l.candidate(2)
        pending=self.l.stage(pins)
        r=self.review(self.pins(tail=pending["tail"]),evidence=False)
        self.assertEqual(r.existing.status,"pending_not_published_hold")
        self.assertIsNone(r.existing.members);self.assertIsNone(r.national_status)
        self.assertIsNone(r.existing.source_total_reconciled)
        self.l.publish(pins)
        r=self.review(self.pins(tail=pending["tail"],head=pins["commit"]),evidence=False)
        self.assertEqual(r.existing.status,"pending_readback_required_hold")
        self.assertIsNone(r.national_status)

    def test_unreceipted_ref_advance(self):
        candidate=self.l.candidate(2)
        self.l.publish(candidate)
        r=self.review(self.pins(head=candidate["commit"]),evidence=False)
        self.assertEqual(r.existing.status,"hold_head_diverged")
        self.assertIsNone(r.existing.members)

    def test_bad_pin_and_wrong_reader_head(self):
        with self.assertRaises(ValueError):
            self.inspect(pin="f"*64)
        with self.assertRaises(ValueError):
            self.inspect(self.pins(head="f"*40))
        with self.assertRaises(ValueError):
            self.inspect(self.pins(tail="f"*64))
        with self.assertRaises(ValueError):
            self.inspect(self.pins(archive_sha256="f"*64))

    def test_ruleset_mismatch_and_unqualified_rules(self):
        bad={**self.rule,"enforcement":"disabled"}
        with self.assertRaises(ValueError):
            self.inspect(rule=bad)
        with self.assertRaises(ValueError):
            self.inspect(self.pins(ruleset_sha256=sha(canonical(bad))),rule=bad)

    def test_existing_native_receipt_rejects_reconciled_national_claim(self):
        path,raw,mraw,_=existing_fixture.observation(1)
        import gzip
        manifest=decode(mraw);payload=decode(gzip.decompress(raw))
        pin={"checked_at":payload["checked_at"],"scope_hash":payload["scope_hash"]}
        validate_payload(manifest,payload,pin)
        with self.assertRaises(ValueError):
            validate_payload({**manifest,"source_total_reconciled":True},payload,pin)

    def test_scope_and_future_observation_hold(self):
        with self.assertRaises(ValueError):
            self.inspect(self.pins(scope_hash="f"*64))
        self.l.complete(self.l.candidate(2))
        with self.assertRaises(ValueError):
            self.inspect(self.pins(observed_at="2000-01-01T12:00:00Z"))

    def test_review_never_updates_existing_head_or_ledger(self):
        self.l.complete(self.l.candidate(2))
        self.n.reserve();self.n.finish()
        before=self.l.ledger.read_bytes()
        from scripts.samrad_archive_custody import git
        head=git(self.l.reader,"rev-parse","HEAD")
        source_head=git(self.l.source,"rev-parse","refs/heads/readback")
        self.review()
        self.assertEqual(self.l.ledger.read_bytes(),before)
        self.assertEqual(git(self.l.reader,"rev-parse","HEAD"),head)
        self.assertEqual(git(self.l.source,"rev-parse","refs/heads/readback"),source_head)

    def test_failed_national_scope_does_not_change_legacy(self):
        self.n.reserve()
        evidence=f4a.Failure("zip",self.n.plan.intent.context,"PARTIAL",national_fixture.NOW,5)
        p=self.pins()
        r=f.review(self.l.ledger,self.l.reader,self.l.baseline_data,p,f.custody_pin(p),self.rule,
                   self.n.cp,self.n.bp,self.n.sp,self.n.control,self.n.plan,self.n.pin,self.n.current,
                   evidence=evidence,evidence_pin=f4a.evidence_pin(self.n.plan,self.n.pin,evidence))
        self.assertEqual(r.national_status,"NO_BASELINE_FIXTURE_ONLY")
        self.assertEqual(self.inspect(p).members,1)
        self.assertIn("national_fixture_not_complete",r.blockers)


if __name__=="__main__":
    unittest.main()
