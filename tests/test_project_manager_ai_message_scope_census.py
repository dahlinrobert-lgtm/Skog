"""Fixed synthetic census packets. No owner material or provider access."""
from dataclasses import asdict, replace
import json
import unittest

import project_manager_ai_message_scope_census as c

NOW = "2026-01-02T00:00:00Z"
CTX = c.Context("a" * 40, "b" * 40, NOW)


def packet(kind="owner_report", rows=None, **changes):
    if rows is None:
        rows = [{"field": f.name, "value": f.expected[0], "observed_at": NOW}
                for f in c.FIELDS if (f.owner if kind == "owner_report" else f.connector)]
    return dict(schema=c.SCHEMA, kind=kind, workspace=c.WORKSPACE,
                repository_id=c.REPOSITORY_ID, project_main=CTX.project_main,
                review_main=CTX.review_main, rows=rows) | changes


def raw(p):
    return json.dumps(p, ensure_ascii=False).encode()


def row(field, value, at=NOW):
    return {"field": field, "value": value, "observed_at": at}


class ScopeCensusTests(unittest.TestCase):
    def assert_hold(self, result):
        self.assertEqual(result.status, "HOLD")
        self.assertEqual(result.actual_github_calls, 0)
        self.assertEqual(result.gate_states, tuple((f"RG{i:02}", "HOLD") for i in range(1, 13)))
        for flag in ("execution_allowed", "identity_verified", "provenance_verified",
                     "effective_denial_verified", "mutation_authorized"):
            self.assertIs(getattr(result, flag), False)
        return {r.field: r for r in result.rows}

    def classify(self, own=None, direct=None, context=CTX):
        return c.classify(None if own is None else raw(own),
                          None if direct is None else raw(direct), context)

    def rejected(self, own, direct=None, context=CTX):
        r = c.classify(own, direct, context)
        rows = self.assert_hold(r)
        self.assertEqual(r.reason, "invalid_packet_or_context")
        self.assertEqual({x.assessment for x in rows.values()}, {"unknown"})
        return r

    def test_EC01_empty_evidence_hold(self):
        rows = self.assert_hold(self.classify())
        self.assertEqual(len(rows), len(c.FIELDS))
        self.assertEqual({r.comparison for r in rows.values()}, {"unknown"})

    def test_EC02_all_expected_still_hold(self):
        rows = self.assert_hold(self.classify(packet(), packet("connector_observation")))
        self.assertEqual({r.assessment for r in rows.values()}, {"expected_documentary"})
        self.assertEqual(rows["ruleset_default_active"].comparison, "consistent")
        self.assertEqual(rows["main_tree_workflows"].comparison, "connector_only")
        self.assertEqual(rows["app_identity"].comparison, "owner_only")

    def test_EC03_conflicting_sources_not_overwritten(self):
        o = packet(rows=[row("ruleset_bypass_actors", "present")])
        d = packet("connector_observation", [row("ruleset_bypass_actors", "none_reported")])
        x = self.assert_hold(self.classify(o, d))["ruleset_bypass_actors"]
        self.assertEqual((x.comparison, x.owner, x.connector_input, x.assessment),
                         ("conflict", "present", "none_reported", "conflict"))

    def test_EC04_broad_permissions_and_default_change_flagged(self):
        o = packet(rows=[row("app_repo_scope", "includes_other"),
                         row("workspace_github_mode", "allowed"),
                         row("default_workspace_github", "blocked"),
                         row("app_permissions", "write_or_admin")])
        rows = self.assert_hold(self.classify(o))
        self.assertEqual(sum(r.assessment == "needs_review" for r in rows.values()), 4)

    def test_EC05_catalog_absence_and_partial_not_denial(self):
        o = packet(rows=[row("read_resource_policy", "not_listed"),
                         row("workspace_allowlist", "partial"), row("workspace_catalog", "different")])
        rows = self.assert_hold(self.classify(o))
        self.assertEqual(rows["read_resource_policy"].assessment, "needs_review")
        self.assertEqual(rows["workspace_allowlist"].assessment, "needs_review")
        self.assertEqual(rows["workspace_catalog"].assessment, "needs_review")

    def test_EC06_unknown_and_missing_distinct(self):
        rows = self.assert_hold(self.classify(packet(rows=[row("app_identity", "unknown")])))
        self.assertEqual(rows["app_identity"].owner_state, "reported_unknown")
        self.assertEqual(rows["app_repo_scope"].owner_state, "absent")
        self.assertEqual(rows["app_identity"].assessment, "unknown")

    def test_EC07_age_future_boundary(self):
        o = packet(rows=[row("app_identity", "mistral_identified", "2025-12-31T23:59:59Z"),
                         row("app_repo_scope", "review_only", "2026-01-01T00:00:00Z"),
                         row("app_permissions", "read_only", "2026-01-02T00:00:01Z")])
        rows = self.assert_hold(self.classify(o))
        self.assertEqual(rows["app_identity"].owner_state, "stale")
        self.assertEqual(rows["app_repo_scope"].owner_state, "fresh")
        self.assertEqual(rows["app_permissions"].owner_state, "future")
        self.assertEqual(rows["app_identity"].owner, "unknown")
        self.assertEqual(rows["app_permissions"].owner, "unknown")

    def test_EC08_stale_does_not_override_fresh_other(self):
        o = packet(rows=[row("branch_protected", "no", "2025-12-31T00:00:00Z")])
        d = packet("connector_observation", [row("branch_protected", "yes")])
        x = self.assert_hold(self.classify(o,d))["branch_protected"]
        self.assertEqual((x.owner_state, x.comparison, x.assessment),
                         ("stale", "connector_only", "expected_documentary"))

    def test_EC09_wrong_scope_or_revision(self):
        for changes in ({"workspace": "Default Workspace"}, {"repository_id": 1431628710},
                        {"repository_id": True}, {"project_main": "c" * 40},
                        {"review_main": "c" * 40}, {"schema": "v2"}):
            with self.subTest(changes=changes):
                self.rejected(raw(packet(**changes)))

    def test_EC10_connector_cannot_claim_owner_fields(self):
        for field in ("app_permissions", "workspace_github_mode", "actions_setting"):
            with self.subTest(field=field):
                self.rejected(None, raw(packet("connector_observation", [row(field, "unknown")])))
        self.rejected(raw(packet(rows=[row("main_tree_workflows", "none_in_tree")])))

    def test_EC11_channel_swaps_and_fabricated_authority(self):
        self.rejected(raw(packet("connector_observation")), raw(packet()))
        self.rejected(raw(packet(execution_allowed=True)))
        self.rejected(raw(packet(rows=[row("branch_protected", "yes") | {"source": "attested"}])))

    def test_EC12_duplicate_keys_rows_and_unknown_fields(self):
        p = raw(packet())
        self.rejected(p.replace(b'"kind":', b'"kind":"owner_report","kind":', 1))
        self.rejected(p.replace(b'"field":', b'"field":"app_identity","field":', 1))
        self.rejected(raw(packet(rows=[row("app_identity","unknown")] * 2)))
        self.rejected(raw(packet(rows=[row("new_field","unknown")])))

    def test_EC13_malformed_types_and_timestamps(self):
        for v in (None, True, 1, [], {}):
            self.rejected(raw(packet(rows=[row("app_identity", v)])))
        for at in ("2026-01-02T00:00:00+00:00", "2026-02-31T00:00:00Z", "2026-1-02T00:00:00Z"):
            self.rejected(raw(packet(rows=[row("app_identity","unknown",at)])))
        self.rejected(raw(packet(rows={})))
        self.rejected(raw(packet(rows=[True])))

    def test_EC14_bytes_and_parser_bounds(self):
        for data in (b"", b" " * (c.MAX_BYTES + 1), b"\xef\xbb\xbf"+raw(packet()),
                     b"\xff", b"\x00", b"NaN", b"[]", b"[" * 1500 + b"]" * 1500,
                     bytearray(raw(packet()))):
            self.rejected(data)

    def test_EC15_private_text_and_instruction_not_echoed(self):
        marker = "INERT_SYNTHETIC_SECRET_MARKER"
        for p in (packet(rows=[row("app_identity", marker)]), packet(note=marker)):
            result = self.rejected(raw(p))
            self.assertNotIn(marker, repr(asdict(result)))

    def test_EC16_wrong_context_and_no_partial_use(self):
        for ctx in (None, replace(CTX, project_main="A"*40), replace(CTX, now_utc="unknown")):
            self.rejected(raw(packet()), context=ctx)
        self.rejected(raw(packet()), b'{"bad":1}')

    def test_EC17_order_independent_documentary_comparison(self):
        p = packet()
        q = dict(p, rows=list(reversed(p["rows"])))
        self.assertEqual(self.classify(p), self.classify(q))

    def test_EC18_source_claim_does_not_attest_identity(self):
        d = packet("connector_observation")
        result = self.classify(None, d)
        rows = self.assert_hold(result)
        self.assertEqual(rows["ruleset_default_active"].comparison, "connector_only")
        self.assertEqual(rows["actions_setting"].assessment, "unknown")
        self.assertEqual(rows["app_repo_scope"].assessment, "unknown")

    def test_EC19_undated_owner_codes_not_fresh_or_conflict(self):
        o = packet(rows=[row("app_repo_scope", "selected_review_public_read", None),
                         row("branch_protected", "no", None)])
        d = packet("connector_observation", [row("branch_protected", "yes")])
        rows = self.assert_hold(self.classify(o, d))
        scope = rows["app_repo_scope"]
        self.assertEqual((scope.owner, scope.owner_state, scope.owner_undated_value,
                          scope.assessment), ("unknown", "time_unknown",
                                              "selected_review_public_read", "unknown"))
        branch = rows["branch_protected"]
        self.assertEqual((branch.owner_state, branch.owner_undated_value,
                          branch.comparison, branch.connector_input),
                         ("time_unknown", "no", "connector_only", "yes"))
        self.rejected(None, raw(packet("connector_observation",
                                     [row("branch_protected", "yes", None)])))

    def test_EC20_selected_repo_plus_public_read_is_not_isolated(self):
        o = packet(rows=[row("app_repo_scope", "selected_review_public_read"),
                         row("app_permissions", "write_or_admin")])
        rows = self.assert_hold(self.classify(o))
        self.assertEqual(rows["app_repo_scope"].assessment, "needs_review")
        self.assertEqual(rows["app_permissions"].assessment, "needs_review")
