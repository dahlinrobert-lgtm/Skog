"""CI-only assertion for the known disposable DB with schema + migrations 002–007.

Never use this checker to certify a real project or to grant authorization.
It intentionally expects the minimal fixture auth schema (no auth.sessions).
"""
import json
import sys
from pathlib import Path


def check(report):
    assert set(report) == {
        "format", "read_only", "roles", "relations", "worker_rpcs",
        "auth_session_catalog", "status"
    }
    assert report["format"] == "skogssikt-auth-catalog-v1"
    assert report["read_only"] is True and report["status"] == "HOLD"
    roles = {r["role"]: r for r in report["roles"]}
    assert len(report["roles"]) == 3 and set(roles) == {"anon", "authenticated", "service_role"}
    for name in roles:
        r = roles[name]
        assert r["present"] is True and r["superuser"] is False
        assert r["bypassrls"] is (name == "service_role")
        assert r["member_of_service_role"] is (name == "service_role")

    tables = {r["relation"]: r for r in report["relations"]}
    customer = {"watch_areas", "alert_events", "push_subscriptions"}
    worker = {"source_observations", "poll_runs", "source_observation_history",
              "scan_sessions", "scan_seen_ids", "snapshot_envelopes"}
    assert len(report["relations"]) == 9 and set(tables) == customer | worker
    for name, row in tables.items():
        assert row["present"] is True and row["ordinary_table"] is True
        assert row["rls_enabled"] is True
        assert row["policy_count"] == (1 if name in customer else 0)
        grants = {r["role"]: r for r in row["grants"]}
        assert len(row["grants"]) == 3 and set(grants) == set(roles)
        for role, g in grants.items():
            read = (role == "authenticated" and name in customer) or (
                role == "service_role" and name in {"poll_runs", "scan_sessions"})
            write = role == "authenticated" and name in {"watch_areas", "push_subscriptions"}
            for key, expected in {
                "select_table": read, "insert_table": write, "update_table": write,
                "delete_table": write, "other_table": False, "select_any_column": read,
                "insert_any_column": write, "update_any_column": write,
                "references_any_column": False,
            }.items():
                assert g[key] is expected, (name, role, key)

    rpcs = {r["rpc"]: r for r in report["worker_rpcs"]}
    assert len(report["worker_rpcs"]) == 8 and set(rpcs) == {
        "start_scan", "commit_page", "finish_scan", "fail_scan", "recover_stale_scan",
        "match_observations", "register_snapshot", "pending_snapshot_scans"}
    for row in rpcs.values():
        assert row["present"] is True and row["security_definer"] is True
        matrix = {r["role"]: r["allowed"] for r in row["execute"]}
        assert len(row["execute"]) == 3
        assert matrix == {"anon": False, "authenticated": False, "service_role": True}
    assert report["auth_session_catalog"] == {
        "present": False, "ordinary_table": False, "id_and_user_id_columns": False}


if __name__ == "__main__":
    check(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")))
    print("PASS: fixed catalog-only report on disposable fixture; actual Auth not present, HOLD")
