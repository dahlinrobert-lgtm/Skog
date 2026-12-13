"""Synthetic-only adversarial SQLite replay study. No production trust or network."""
import os
import sqlite3
from scripts.harvest_crs_sqlite_replay_fixture import register, transition, inspect
from scripts.harvest_crs_response_evidence import require

def detect_snapshot_rollback(database_path, prior_state):
    """External caller-supplied prior state is an assumption, NOT authenticated witness."""
    require(type(database_path) is str and type(prior_state) is dict
            and set(prior_state)=={"decision_id","state"}
            and type(prior_state["decision_id"]) is str
            and prior_state["state"] in ("consumed","stopped"))
    require(os.path.isfile(database_path))
    with sqlite3.connect(database_path) as connection:
        current=inspect(connection, prior_state["decision_id"])["synthetic_state"]
    # A missing state or an earlier state can be classified only if prior_state is trusted.
    reverted = current=="missing" or (prior_state["state"]=="consumed" and current=="unconsumed") or (
        prior_state["state"]=="stopped" and current in ("unconsumed","consumed"))
    return {"rollback_suspected_by_untrusted_witness":reverted,
            "trusted_external_witness":False, "rollback_prevention":False,
            "live_budget":0,"live_authorized":False}

def attempt_across_connections(database_path, request, decision_id):
    """Sequential different-connection consume race simulation with conditional SQL UPDATE."""
    require(type(database_path) is str and os.path.isfile(database_path))
    result=[]
    for _ in range(2):
        with sqlite3.connect(database_path,timeout=2) as connection:
            try:
                result.append(transition(connection,request,decision_id,"consumed")["synthetic_state"])
            except ValueError:
                result.append("rejected")
    require(result==["consumed","rejected"])
    return {"first":"consumed","second":"rejected",
            "cross_process_safety_proven":False,"live_authorized":False,"live_budget":0}
