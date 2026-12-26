"""Integrated synthetic rehearsal; never a model call or actual parallel execution."""
import unittest
from unittest.mock import patch
from delegation_joint_rehearsal import rehearse
from delegation_order_rehearsal import prepare
from delegation_receipt_rehearsal import digest
from test_delegation_selection_rehearsal import task
from test_delegation_order_rehearsal import spec, empty


def packet():
    ts = [task(kind="implementation"),
          task(work_id="mock-work-002", input_sha256="7"*64)]
    p = dict(parent_prompt_sha256="c"*64, token_cap=300, cost_cap_micros=300)
    a = dict(work_id=ts[0]["work_id"], input_sha256=ts[0]["input_sha256"],
             source_commit=ts[0]["source_commit"], parent_prompt_sha256=p["parent_prompt_sha256"],
             output_sha256="6"*64, reviewer="mock-independent", decision="pass",
             tokens=100, cost_micros=100)
    s = spec(work_id=ts[1]["work_id"], input_sha256=ts[1]["input_sha256"], subtask_slot=2)
    order = prepare(ts, s, now=1050, history=empty())
    attempt = dict(work_id=order.work_id, message_id=order.message_id,
                   attempt_at=1051, ordinal=1, mode="fixture_only")
    response = dict(attempt_sha256=digest("pm036-mock-attempt-v1", attempt),
                    work_id=order.work_id, message_id=order.message_id,
                    provider=s["provider"], model=s["model"], input_sha256=s["input_sha256"],
                    source_commit=s["source_commit"], status="returned", observed_at=1060,
                    output_sha256="9"*64, tokens=70, cost_micros=80, currency="EUR")
    review = dict(response_sha256=digest("pm036-mock-response-v1", response),
                  reviewer=s["reviewer"], rubric_sha256=s["rubric_sha256"],
                  reviewed_at=1070, decision="pass", tokens=30, cost_micros=40, currency="EUR")
    c = dict(primary_sha256=digest("pm036-mock-primary-v1", a),
             response_sha256=review["response_sha256"], parent_prompt_sha256=p["parent_prompt_sha256"],
             reviewer="mock-independent", decision="compatible", tokens=10, cost_micros=10)
    e = dict(spec=s, order_history=empty(), attempt=attempt, response=response,
             review=review, consumed_messages=[])
    return dict(tasks=ts, parent=p, primary=a, external=e, comparison=c, prepared_at=1050, now=1071)


class JointTests(unittest.TestCase):
    def run_case(self, change=None):
        f = packet()
        if change:
            change(f)
        with patch("socket.socket", side_effect=AssertionError("network")), \
             patch("subprocess.Popen", side_effect=AssertionError("process")):
            r = rehearse(**f)
        for k in ("actual_usage_verified", "provider_contacted", "dispatch_allowed",
                  "retry_allowed", "integration_allowed", "execution_allowed", "promotion_evidence"):
            self.assertIs(getattr(r, k), False)
        return r

    def hold(self, reason, change):
        r = self.run_case(change)
        self.assertEqual((r.disposition, r.reason), ("HOLD", reason))
        return r

    def test_both_contribute(self):
        r = self.run_case()
        self.assertEqual(r.disposition, "JOINT_FIXTURE_DRAFT")
        self.assertEqual((r.known_tokens, r.known_cost_micros), (210, 230))
        self.assertTrue(r.usage_complete)
        self.assertEqual(len(r.contributions), 2)

    def test_external_preferred_is_advisory_only(self):
        r = self.run_case(lambda f: f["comparison"].update(decision="prefer_external"))
        self.assertEqual((r.disposition, r.reason), ("JOINT_FIXTURE_DRAFT", "prefer_external"))

    def test_conflict_or_outside_scope(self):
        for d in ("conflict", "out_of_scope", "unknown"):
            self.hold("comparison_"+d, lambda f: f["comparison"].update(decision=d))

    def test_comparison_binding(self):
        for k, v in (("primary_sha256","5"*64), ("response_sha256","5"*64),
                     ("parent_prompt_sha256","5"*64), ("reviewer","mock-mistral"),
                     ("decision","approved"), ("tokens",True)):
            self.hold("comparison_not_bound", lambda f: f["comparison"].update({k:v}))

    def test_timeout_preserves_primary_not_second_completion(self):
        def modify(f):
            f["external"]["response"].update(status="timeout", output_sha256=None)
            f["external"]["review"] = f["comparison"] = None
        r = self.run_case(modify)
        self.assertEqual((r.disposition,r.reason), ("PRIMARY_ONLY_FIXTURE_DRAFT","provider_fixture_timeout"))
        self.assertEqual((r.known_tokens,r.known_cost_micros), (170,180))

    def test_unknown_timeout_usage_holds(self):
        def modify(f):
            f["external"]["response"].update(status="timeout", output_sha256=None, tokens=None)
            f["external"]["review"] = f["comparison"] = None
        r = self.hold("external_provider_fixture_timeout", modify)
        self.assertFalse(r.usage_complete)
        self.assertEqual(r.known_tokens,100)

    def test_retained_second_task_is_pending(self):
        def modify(f):
            f["tasks"][1]["signal"] = "ordinary"
            f["external"] = f["comparison"] = None
        r = self.run_case(modify)
        self.assertEqual((r.disposition,r.reason), ("PRIMARY_ONLY_FIXTURE_DRAFT","second_task_retained_pending"))
        self.assertFalse(r.usage_complete)

    def test_scope_and_duplicates_denied(self):
        for k,v in (("kind","permission_change"), ("data","restricted"),
                    ("stop_clear","no"), ("work_id","mock-work-001"),
                    ("input_sha256","b"*64)):
            self.hold("joint_selection", lambda f: f["tasks"][1].update({k:v}))

    def test_order_exact_binding(self):
        for k,v in (("subtask_slot",1),("parent_prompt_sha256","4"*64)):
            self.hold("external_order_binding", lambda f: f["external"]["spec"].update({k:v}))

    def test_parent_caps_before_and_after(self):
        self.hold("parent_proposed_budget_exceeded", lambda f: f["parent"].update(token_cap=249))
        self.hold("parent_budget_exceeded", lambda f: f["comparison"].update(cost_micros=100))

    def test_stale_joint_snapshot(self):
        self.hold("joint_freshness_or_scope", lambda f: f.update(now=1301))

    def test_no_primary_review_or_bad_binding(self):
        for k,v in (("decision","unknown"),("reviewer","mock-chatgpt"),
                    ("input_sha256","4"*64),("tokens",None)):
            self.hold("primary_fixture_not_reviewed", lambda f: f["primary"].update({k:v}))

    def test_review_pending_no_use(self):
        self.hold("external_separate_review_required",
                  lambda f: f["external"].update(review=None))

    def test_no_raw_output_or_real_authority(self):
        self.hold("comparison_not_bound", lambda f: f["comparison"].update(raw_output="mock"))
        self.hold("external_packet_missing", lambda f: f["external"].update(dispatch=True))

    def test_replay_not_actual_consumption(self):
        self.assertEqual(self.run_case(),self.run_case())
        self.hold("external_duplicate_response", lambda f: f["external"].update(
            consumed_messages=[f["external"]["attempt"]["message_id"]]))


if __name__ == "__main__":
    unittest.main()
