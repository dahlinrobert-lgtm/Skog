"""Synthetic order binding and denial tests. No provider or network."""
import hashlib
import json
import unittest
from unittest.mock import patch

from delegation_order_rehearsal import prepare, MODELS, PINS, BUDGET
from test_delegation_selection_rehearsal import task


def spec(**changes):
    v = dict(work_id="mock-work-001", input_sha256="b"*64,
             source_commit="a"*40, reviewer="mock-chatgpt",
             parent_prompt_sha256="c"*64, rubric_sha256="d"*64,
             data_release_sha256="e"*64, terms_sha256="f"*64,
             owner_scope_sha256="1"*64, subtask_slot=1,
             provider="mock-mistral", model="mock-mistral-general",
             currency="EUR", model_tokens=100, review_tokens=50,
             model_cost_micros=100, review_cost_micros=50,
             total_token_cap=150, total_cost_cap_micros=150,
             issued_at=1040, expires_at=1200)
    v.update(changes)
    return v


def empty():
    return {"work_ids": [], "message_ids": []}


class OrderTests(unittest.TestCase):
    def run_order(self, s=None, tasks=None, history=None, now=1050):
        with patch("socket.socket", side_effect=AssertionError("network")), \
             patch("subprocess.Popen", side_effect=AssertionError("process")):
            r = prepare([task()] if tasks is None else tasks,
                        spec() if s is None else s, now=now,
                        history=empty() if history is None else history)
        self.assertTrue(r.owner_review_required)
        for k in ("dispatch_allowed", "execution_allowed", "budget_reserved",
                  "grant_allowed", "promotion_evidence", "transport_qualified",
                  "provider_contacted"):
            self.assertIs(getattr(r, k), False)
        return r

    def denied(self, reason, **kw):
        r = self.run_order(**kw)
        self.assertEqual((r.disposition, r.reason), ("HOLD", reason))
        self.assertIsNone(r.message_id)
        self.assertIsNone(r.canonical_metadata)

    def test_exact_draft(self):
        r = self.run_order()
        self.assertEqual(r.disposition, "UTKAST")
        self.assertEqual(r.work_id, spec()["work_id"])
        packet = json.loads(r.canonical_metadata)
        self.assertEqual(packet["task"], task())
        self.assertEqual(packet["order"], spec())
        self.assertEqual(packet["authority"], "none")
        self.assertEqual(r.message_id, "mock-msg-" + hashlib.sha256(
            r.canonical_metadata.encode("ascii")).hexdigest())

    def test_stable_canonical(self):
        reverse = dict(reversed(list(spec().items())))
        self.assertEqual(self.run_order(), self.run_order(s=reverse, now=1060))

    def test_revision_of_order_new_message_same_work(self):
        first = self.run_order()
        for change in (dict(model="mock-mistral-code"), dict(subtask_slot=2),
                       dict(total_token_cap=151), dict(rubric_sha256="9"*64)):
            second = self.run_order(s=spec(**change))
            self.assertEqual(second.work_id, first.work_id)
            self.assertNotEqual(second.message_id, first.message_id)

    def test_not_eligible(self):
        for changes in (dict(risk="high"), dict(owner="pending"),
                        dict(data="public_cleared"), dict(stop_clear="no"),
                        dict(reviewer="mock-mistral"), dict(cost_known="unknown"),
                        dict(main_commit="9"*40)):
            self.denied("candidate_not_eligible", tasks=[task(**changes)])

    def test_duplicates_and_malformed_batch(self):
        for tasks in ([task(), task()], [task(), {}], [task(work_id="mock-work-002")]):
            self.denied("candidate_not_eligible", tasks=tasks)

    def test_single_candidate_from_mixed_batch(self):
        r = self.run_order(tasks=[task(kind="implementation", work_id="mock-work-002",
                                       input_sha256="9"*64), task()])
        self.assertEqual(r.disposition, "UTKAST")

    def test_fixture_approval_not_authority(self):
        self.assertEqual(self.run_order(tasks=[task(owner="fixture_approved")]).disposition,
                         "UTKAST")

    def test_exact_binding(self):
        for k,v in (("source_commit","9"*40), ("input_sha256","9"*64),
                    ("reviewer","mock-owner"), ("reviewer","mock-mistral")):
            self.denied("candidate_binding", s=spec(**{k:v}))

    def test_pin_validation(self):
        for k in PINS:
            for v in ("unknown", "0"*64, "A"*64, None):
                self.denied("unknown_or_invalid_pin", s=spec(**{k:v}))

    def test_mock_models_only(self):
        for m in MODELS:
            self.assertEqual(self.run_order(s=spec(model=m)).disposition, "UTKAST")
        for change in (dict(model="real-model"), dict(provider="unknown"),
                       dict(currency="USD"), dict(model=[])):
            self.denied("unknown_model_or_currency", s=spec(**change))

    def test_slot_bounds(self):
        for v in (0, 33, True, "1"):
            self.denied("invalid_slot", s=spec(subtask_slot=v))

    def test_numeric_and_budget_bounds(self):
        for k in BUDGET:
            for v in (None, True, -1, 1.5, 10**9+1):
                self.denied("unknown_or_excess_budget", s=spec(**{k:v}))
        for change in (dict(model_tokens=0), dict(review_tokens=0),
                       dict(total_token_cap=149), dict(total_cost_cap_micros=149)):
            self.denied("unknown_or_excess_budget", s=spec(**change))

    def test_expiry_and_staleness(self):
        for change in (dict(issued_at=999), dict(issued_at=1051),
                       dict(expires_at=1050), dict(expires_at=1301),
                       dict(issued_at=True), dict(expires_at=None)):
            self.denied("stale_or_invalid_window", s=spec(**change))
        self.denied("candidate_not_eligible", now=1301)

    def test_valid_boundary(self):
        self.assertEqual(self.run_order(s=spec(expires_at=1300), now=1299).disposition,
                         "UTKAST")

    def test_duplicate_history_including_revised_order(self):
        first = self.run_order()
        self.denied("duplicate_or_unresolved_work", history={
            "work_ids": [], "message_ids": [first.message_id]})
        self.denied("duplicate_or_unresolved_work", s=spec(model="mock-mistral-code"),
                    history={"work_ids": [first.work_id], "message_ids": []})

    def test_unknown_history(self):
        for h in ({}, {"work_ids": ["unknown"], "message_ids": []},
                  {"work_ids": ["mock-work-001"]*2, "message_ids": []},
                  {"work_ids": [], "message_ids": ["bad"]}):
            self.denied("unknown_history", history=h)
        self.assertEqual(prepare([task()], spec(), now=1050, history=None).reason,
                         "unknown_history")

    def test_no_extra_fields_or_raw_prompt(self):
        for key in ("raw_prompt", "credential", "approval", "provider_url"):
            self.denied("invalid_spec", s=spec(**{key:"fixture"}))
        s = spec()
        del s["reviewer"]
        self.denied("invalid_spec", s=s)

    def test_invalid_work_id(self):
        self.denied("invalid_work_id", s=spec(work_id="real-123"))


if __name__ == "__main__":
    unittest.main()
