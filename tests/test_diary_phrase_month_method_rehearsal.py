import unittest
from dataclasses import replace
from scripts import diary_phrase_month_method_rehearsal as m
from scripts import nature_snapshot_coverage_rehearsal as c
from tests.test_nature_snapshot_coverage_rehearsal import build


def fixture(total=2, *, complete=True, rows=None):
    county, phrase = "synthetic-county-a", "synthetic-phrase-a"
    n = 1 if total == 0 else total
    plan = c.Plan(c.DIARY, "synthetic-run-1", "2000-03-01T12:00:00Z", 0,
                  (county,), (phrase,), (c.Unit(county, phrase, n, total),), total)
    values = [(str(i), "value") for i in range(total)]
    partitions = [(0, i+1, [v], True) for i, v in enumerate(values)] or [(0, 1, [], True)]
    if rows is not None:
        partitions = rows
    _, obs, plan, plan_pin, pages = build(plan, values, partitions, complete=complete)
    t = m.Ticket(county, phrase, "2000-02-01", "2000-02-29", "synthetic-snapshot-a",
                 plan_pin, m.digest(obs), tuple(p.sha256 for p in pages))
    pin = m.digest(m.ticket_bytes(t))
    kinds = ["form", "county", "search"] + ["page"] * (n-1)
    events = []
    for i, kind in enumerate(kinds):
        echo = () if i == 0 else (county,) if i == 1 else (county, phrase, t.start, t.end)
        events.append(m.Attempt(i+1, pin, kind, "GET" if i == 0 else "POST",
                                m.ORIGIN, 200, i*10, i*10+5, 8000, 8000, 100, 50,
                                echo, t.snapshot if i >= 2 else "",
                                pages[i-2].sha256 if i >= 2 and i-2 < len(pages) else "",
                                total == 0 and i == 2))
    return t, pin, plan, obs, pages, tuple(events)


def mutate(args, i, **kw):
    traces = list(args[-1])
    traces[i] = replace(traces[i], **kw)
    return (*args[:-1], tuple(traces))


def resequence(args, trace):
    return (*args[:-1], tuple(replace(a, number=i+1, start_ms=i*10, end_ms=i*10+5)
                              for i, a in enumerate(trace)))


class MethodTests(unittest.TestCase):
    def checked(self, args, reason=None):
        out = m.review(*args)
        self.assertEqual(out.decision, "HOLD")
        for k, v in vars(out).items():
            if k.endswith(("_allowed", "_verified")):
                self.assertIs(v, False)
        if reason is None:
            self.assertEqual(out.classification, "synthetic_method_consistent")
            self.assertEqual(out.coverage_code, "COMPLETE_SYNTHETIC")
        else:
            self.assertEqual(out.classification, "unverified")
            self.assertEqual(out.reason, reason)
        return out

    def test_exact_month_and_pages(self):
        r = self.checked(fixture())
        self.assertEqual((r.accounted_prefix_attempts, r.accounted_prefix_wire,
                          r.accounted_prefix_decoded), (4, 400, 200))

    def test_explicit_zero_and_missing_zero(self):
        self.checked(fixture(0))
        self.checked(mutate(fixture(0), 2, explicit_zero=False), "filter_snapshot_page_or_zero")

    def test_false_zero_denied(self):
        self.checked(mutate(fixture(), 2, explicit_zero=True), "filter_snapshot_page_or_zero")

    def test_bad_month_and_noncanonical(self):
        a = fixture()
        for start, end in (("2000-02-02", "2000-02-29"), ("2000-02-01", "2000-02-28"),
                           ("2000-02-01", "2000-03-01"), ("2000-2-01", "2000-02-29")):
            with self.subTest(start=start, end=end):
                with self.assertRaises((m.Hold, ValueError)):
                    m.ticket_bytes(replace(a[0], start=start, end=end))

    def test_stale_ticket_pin(self):
        a = fixture()
        self.checked((replace(a[0], snapshot="synthetic-other"), *a[1:]), "ticket_pin")

    def test_wrong_coverage_plan_or_bytes(self):
        a = fixture()
        self.checked((*a[:2], replace(a[2], expected_revision=1), *a[3:]), "coverage_plan")
        self.checked((*a[:3], a[3] + b" ", *a[4:]), "observation_pin")

    def test_page_bytes_and_order(self):
        a = fixture()
        self.checked((*a[:4], tuple(reversed(a[4])), a[5]), "page_pins")
        self.checked((*a[:4], (replace(a[4][0], raw=a[4][0].raw+b" "), a[4][1]), a[5]), "page_pins")

    def test_scope_and_snapshot_drift(self):
        for changes in ({"echo": ("synthetic-other",)}, {"snapshot": "synthetic-other"},
                        {"page_sha256": "0"*64}):
            self.checked(mutate(fixture(), 3, **changes), "filter_snapshot_page_or_zero")

    def test_county_readback(self):
        self.checked(mutate(fixture(), 1, echo=("synthetic-other",)), "county_readback")

    def test_search_before_selection(self):
        a = fixture()
        self.checked(resequence(a, (a[5][0], a[5][2], a[5][1], a[5][3])), "stage_order")

    def test_missing_terminal(self):
        a = fixture()
        self.checked((*a[:-1], a[-1][:-1]), "missing_terminal")

    def test_extra_activity_after_terminal(self):
        a = fixture()
        self.checked(resequence(a, a[-1] + (a[-1][-1],)), "activity_after_terminal")

    def test_retry_redirect_detail_attachment_and_status(self):
        for kind in ("retry", "redirect", "detail", "attachment"):
            self.checked(mutate(fixture(), 2, kind=kind), "transport_stop")
        for status in (302, 403, 429, 500, 503):
            r = self.checked(mutate(fixture(), 2, status=status), "transport_stop")
            self.assertEqual(r.accounted_prefix_attempts, 3)

    def test_origin_and_replay_binding(self):
        for kw in ({"origin": "synthetic-other"}, {"ticket_sha256": "0"*64}, {"number": 7}):
            self.checked(mutate(fixture(), 2, **kw), "trace_binding_or_time")

    def test_deadline_and_overlap(self):
        self.checked(mutate(fixture(), 2, end_ms=120001), "trace_binding_or_time")
        self.checked(mutate(fixture(), 2, start_ms=14), "trace_binding_or_time")

    def test_wire_and_decoded_reservations(self):
        for kw in ({"wire": 8001}, {"decoded": 8001}):
            self.checked(mutate(fixture(), 2, **kw), "reservation_breach")
        for kw in ({"reserve_wire": m.MAX_WIRE}, {"reserve_decoded": m.MAX_DECODED}):
            self.checked(mutate(fixture(), 2, **kw), "reservation_budget")

    def test_asset_budget_and_hidden_traffic(self):
        a = fixture()
        asset = replace(a[-1][0], kind="asset", status=204, decoded=0)
        self.checked(resequence(a, a[-1][:1] + (asset,) * 8 + a[-1][1:]))
        self.checked(resequence(a, a[-1][:1] + (asset,) * 9 + a[-1][1:]), "reservation_budget")
        self.checked(resequence(a, a[-1][:1] + (replace(asset, echo=("bad",)),) + a[-1][1:]), "asset_binding")

    def test_even_exact_pins_cannot_bypass_b3(self):
        r = self.checked(fixture(complete=False), "coverage_rejected")
        self.assertEqual(r.coverage_code, "QUARANTINE_COVERAGE")
        r = self.checked(fixture(rows=[(0, 1, [("0", "value")], True),
                                      (0, 2, [("0", "value")], True)]), "coverage_rejected")
        self.assertEqual(r.coverage_code, "HOLD_EVIDENCE")

    def test_bool_and_invalid_envelope(self):
        self.checked(mutate(fixture(), 0, wire=True), "attempt_shape")
        a = fixture()
        self.checked((*a[:-1], list(a[-1])), "trace_bound")


if __name__ == "__main__":
    unittest.main()
