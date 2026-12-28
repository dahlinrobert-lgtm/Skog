"""D2.2f.5: exact synthetic diary replay -> shared diagnostic wire.
Not a source parser, real clock, or release/payload admission.
"""
from scripts import diary_incremental_cursor_rehearsal as d
from scripts import diary_multiscope_freshness_rehearsal as m
from scripts import diary_freshness_consumer_rehearsal as c
import re

ALIAS = re.compile(r"synthetic-[a-z0-9]{1,24}")
ALIAS_SCHEMA = "synthetic-scope-alias-v1"
CONTEXT_SCHEMA = "synthetic-consumer-context-v1"
BINDING_SCHEMA = "synthetic-diary-bridge-binding-v1"
MAX_ALIAS = 4096


def adapt(candidate, candidate_pin, alias_raw, alias_pin, selected_scope,
          roster_raw, roster_pin, evidence_raw, evidence_pin, streams, as_of,
          map_packet=None):
    """Only accepted entire replay may be narrowed to one declared scope.

    Alias roster is independently supplied, explicitly binds full identities,
    and must be injective within this roster. No truncated identity digest.
    """
    trusted = c.accept(candidate, candidate_pin, roster_raw, roster_pin,
                       evidence_raw, evidence_pin, streams, as_of, map_packet)
    view = d.parse(trusted, c.MAX_OUTPUT)
    d.require(type(alias_raw) is bytes and 0 < len(alias_raw) <= MAX_ALIAS,
              "alias bytes")
    manifest = m.pinned(alias_raw, alias_pin, ALIAS_SCHEMA, ("roster", "aliases"))
    rows = view["scopes"]
    aliases = manifest["aliases"]
    d.require(manifest["roster"] == roster_pin and type(aliases) is list
              and len(aliases) == len(rows) and d.token(selected_scope, d.HEX),
              "alias roster")
    seen = set()
    selected = None
    for row, alias in zip(rows, aliases):
        d.require(type(alias) is dict and set(alias) == {"scope", "alias"}
                  and alias["scope"] == row["scope"]
                  and d.token(alias["alias"], ALIAS) and alias["alias"] not in seen,
                  "alias identity/order")
        seen.add(alias["alias"])
        if row["scope"] == selected_scope:
            selected = (row, alias["alias"])
    d.require(selected is not None, "scope not declared")
    row, name = selected
    # Bind the full accepted view, including aggregate coverage, map provenance,
    # other scopes, gap labels and evidence not transported as display fields.
    binding = d.sha(d.raw({"schema": BINDING_SCHEMA,
                           "view_sha256": d.sha(trusted), "aliases_sha256": alias_pin,
                           "scope_sha256": selected_scope}))
    result = {
        "schema": CONTEXT_SCHEMA, "source": "synthetic-diary", "scope": name,
        "context": binding, "asOf": view["as_of_tick"], "status": row["status"],
        "lastCompleteTick": row["last_complete_tick"],
        "attemptTick": row["last_attempt_tick"],
        "observationReceipt": row["last_complete_receipt"],
        "mapBuildTick": view["map"]["built_tick"], "mapStatus": view["map"]["status"],
        # D2.2f.2 intentionally projects NO window counts; a verified complete
        # zero-result window is recent but never asserted as zero by this bridge.
        "result": "NOT_PROJECTED",
    }
    raw = d.raw(result)
    d.require(len(raw) <= 4096, "context bound")
    return raw
