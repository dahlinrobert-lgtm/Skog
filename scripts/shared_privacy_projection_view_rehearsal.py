"""P0.5b.3 detached Swedish text-model fixture, not runtime/UI publication.

No external rendering, state, cache, storage or transport. The recheck is
momentary; concurrent changes after lock release remain outside this proof.
"""
from dataclasses import dataclass
import json

from scripts import shared_privacy_projection_admission_rehearsal as admission
from scripts import shared_privacy_customer_projection_rehearsal as projection
from scripts import shared_field_privacy_rehearsal as p01


@dataclass(frozen=True)
class Section:
    # Fixed labels and minimized human-readable text, no internal identifiers.
    selection: str
    status: str
    fields: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True)
class View:
    gate: p01.Result
    sections: tuple[Section, ...]
    notice: str = "Syntetiskt visningsprov – inte kunddata"


def unavailable():
    return View(p01.Result("synthetic_view_unavailable", "unavailable"),
                (Section("", "Informationen är inte tillgänglig."),))


_ROLES = {"selected_property": "Vald fastighet",
          "shared_boundary_neighbor": "Granne med gemensam gräns"}
_OBSERVATIONS = {"baseline": "Baslinje – inte en ny händelse",
                 "later_comparable_observation": "Senare jämförbar observation",
                 "historical_observation": "Historisk observation"}
_FRESHNESS = {"current_qualified": "Kvalificerad aktuell källobservation",
              "historical_qualified": "Kvalificerad historisk källobservation"}
_RELATIONS = {"polygon_positive": "Positiv ytskärning",
              "boundary_contact": "Gränskontakt – ingen beräknad yta"}


def _metric(value, state, unit):
    if state == "withheld":
        return "Uppgift visas inte"
    if state == "not_applicable":
        return "Ej tillämpligt"
    if state == "below_precision" and value == 0:
        return "Positivt värde under visningsprecision"
    # Exact admitted canonical values only; not a legal precision decision.
    return f"{value:.2f}".replace(".", ",") + " " + unit


def _sections(payload):
    # Private mapping of already exact-admitted canonical bytes, not a raw
    # input parser. Extra fields cannot be forwarded by this fixed mapping.
    body = json.loads(payload)
    if set(body) != {"rows", "scopes"}:
        raise ValueError("fixture schema")
    rows = {}
    for row in body["rows"]:
        if set(row) != set(projection.ROW_FIELDS) or row["scope_slot"] in rows:
            raise ValueError("fixture row")
        rows[row["scope_slot"]] = row
    result = []
    for scope in body["scopes"]:
        if set(scope) != set(projection.SCOPE_FIELDS):
            raise ValueError("fixture scope")
        slot = scope["scope_slot"]
        label = f"{_ROLES[scope['selection_role']]} ({slot + 1})"
        freshness = _FRESHNESS[scope["freshness_status"]]
        if (scope["source_label"] != projection.SOURCE
                or scope["coverage_status"] != "complete"):
            raise ValueError("fixture source")
        if scope["result_state"] == "verified_no_positive_relation":
            if slot in rows:
                raise ValueError("fixture zero")
            result.append(Section(label, "Ingen positiv relation i den prövade omfattningen.",
                                  (("Källobservation", freshness),)))
            continue
        if scope["result_state"] != "candidate_rows":
            raise ValueError("fixture result")
        r = rows.pop(slot)
        if (r["source_label"] != projection.SOURCE or r["selection_role"] != scope["selection_role"]
                or r["event_kind"] != "planned_notification"
                or r["relation_quality"] != "qualified_fixture_only"
                or r["geometry_basis"] != "current_property_geometry"
                or r["attribution_label"] != projection.ATTRIBUTION):
            raise ValueError("fixture enum")
        state = r["area_display_state"]
        if state not in ("quantified", "below_precision", "withheld", "not_applicable"):
            raise ValueError("fixture metric state")
        fields = (
            ("Källa", "Skogsstyrelsen – avverkningsanmälan (syntetisk källangivelse)"),
            ("Typ", "Anmäld planerad avverkning – inte utförd avverkning"),
            ("Relation", _RELATIONS[r["relation_kind"]]),
            ("Geometrigrund", "Aktuell fastighetsgeometri – inte historiskt ägande"),
            ("Anmälan inkom", r["source_received_day"] or "Uppgift visas inte"),
            ("Källversion observerad", r["observed_day"] or "Uppgift visas inte"),
            ("Observation", _OBSERVATIONS[r["observation_kind"]]),
            ("Källobservation", freshness),
            ("Berörd yta", _metric(r["intersection_area_ha"], state, "ha")),
            ("Andel av fastighetsgeometrin", _metric(r["share_property_pct"], state, "%")),
            ("Andel av källpolygonen", _metric(r["share_source_pct"], state, "%")),
        )
        result.append(Section(label, "Kvalificerad syntetisk relation", fields))
    if rows or not result:
        raise ValueError("fixture roster")
    return tuple(result)


def rehearse(primary, custody, docs, evidence, current, delivery, expected_graph,
             expected_heads, output_copy, now, expected_ticket, candidate_ticket,
             *, confirm_synthetic):
    """No cached result or stage-only path; independently recheck each call.

    J01 feed/detail only; history is J02 under P0.5a's stricter surface
    contract. J02 can be separately admitted to each of all three surfaces.
    The returned text fixture is not a token, grant, or actual visible page.
    """
    if (type(current) is not projection.Context
            or current.surface not in projection.SURFACES
            or (current.surface == "watch_history" and current.case != "J02")):
        return unavailable()
    result = admission.recheck(primary, custody, docs, evidence, current, delivery,
                               expected_graph, expected_heads, output_copy, now,
                               expected_ticket, candidate_ticket,
                               confirm_synthetic=confirm_synthetic)
    if (result.gate.classification != "synthetic_projection_rechecked"
            or result.fixture_rechecked is not True or result.ticket is not None):
        return unavailable()
    try:
        sections = _sections(delivery.payload)
    except (ValueError, KeyError, TypeError):
        return unavailable()
    return View(p01.Result("synthetic_view_model_consistent", "ok"), sections)
