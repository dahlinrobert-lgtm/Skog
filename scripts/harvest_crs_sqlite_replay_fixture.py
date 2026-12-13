"""Synthetic-only SQLite replay fixture. No network, owner authentication or live authority."""
import sqlite3
from scripts.harvest_crs_offline_decision_ledger import digest, validate_request
from scripts.harvest_crs_response_evidence import require

DDL = """
CREATE TABLE IF NOT EXISTS synthetic_decisions (
  decision_id TEXT PRIMARY KEY,
  request_sha256 TEXT NOT NULL,
  decision_type TEXT NOT NULL CHECK(decision_type IN ('approve','deny')),
  state TEXT NOT NULL CHECK(state IN ('unconsumed','consumed','stopped'))
);
"""

def initialize(connection):
    require(type(connection) is sqlite3.Connection)
    connection.execute(DDL)
    connection.commit()

def register(connection, request, decision):
    h = validate_request(request)
    require(type(decision) is dict and set(decision)==
            {"decision_id","request_sha256","owner_decision","synthetic"})
    require(decision["synthetic"] is True and decision["request_sha256"]==h
            and decision["owner_decision"] in ("approve","deny")
            and type(decision["decision_id"]) is str
            and 1<=len(decision["decision_id"])<=64
            and decision["decision_id"].isascii() and decision["decision_id"].isalnum())
    initialize(connection)
    with connection:
        connection.execute("INSERT INTO synthetic_decisions VALUES (?,?,?,?)",
                           (decision["decision_id"],h,decision["owner_decision"],"unconsumed"))
    return {"registered":True,"live_budget":0,"live_authorized":False}

def transition(connection, request, decision_id, target):
    h = validate_request(request)
    require(type(decision_id) is str and type(target) is str and target in ("consumed","stopped"))
    initialize(connection)
    previous = "unconsumed" if target=="consumed" else "consumed"
    with connection:
        cursor=connection.execute(
          "UPDATE synthetic_decisions SET state=? WHERE decision_id=? AND request_sha256=? "
          "AND decision_type='approve' AND state=?",
          (target,decision_id,h,previous))
        require(cursor.rowcount==1)
    return {"synthetic_state":target,"live_budget":0,"live_authorized":False,
            "authentic_owner_verified":False,"production_durable_replay_protection":False}

def inspect(connection, decision_id):
    require(type(decision_id) is str)
    initialize(connection)
    row=connection.execute("SELECT state FROM synthetic_decisions WHERE decision_id=?",(decision_id,)).fetchone()
    return {"synthetic_state":row[0] if row else "missing",
            "live_budget":0,"live_authorized":False,
            "authentic_owner_verified":False,"production_durable_replay_protection":False}
