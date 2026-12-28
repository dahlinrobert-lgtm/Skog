"""G2c.4 synthetic receipt seam, no real site, case join or customer output."""
from dataclasses import asdict, dataclass
import json

from scripts import diary_geocoding_g2b_rehearsal as cases
from scripts.diary_aiv_observation_model import Key, assess, pin_ok
from scripts.diary_aiv_snapshot_delta import restore, attempt_pin, digest
from scripts.diary_aiv_geometry_quality import evaluate as quality, sha, MAX_BYTES

MAX_CASE_BATCHES = 8
MAX_RECORDS = 512


@dataclass(frozen=True)
class GeometryBinding:
    case_geometry: cases.Key
    aiv_geometry: Key
    packet_sha256: str


@dataclass(frozen=True)
class Bridge:
    attempt_sha256: str
    observation_sha256: str
    case_batch_sha256: str
    case_action: cases.Key
    aiv_action: Key
    geometries: tuple
    evidence_sha256: str
    assertion: str


@dataclass(frozen=True)
class Packet:
    geometry: Key
    raw: bytes


@dataclass(frozen=True)
class Pair:
    case: cases.Key
    action: cases.Key
    aiv_action: Key | None
    disposition: str
    reason: str
    geometry_count: int = 0


@dataclass(frozen=True)
class Result:
    decision: str
    reason: str
    pairs: tuple = ()
    unlinked_cases: tuple = ()
    actual_coverage_verified: bool = False
    actual_identity_verified: bool = False
    actual_case_link_verified: bool = False
    actual_geometry_verified: bool = False
    actual_site_verified: bool = False
    actual_work_verified: bool = False
    spatial_analysis_allowed: bool = False
    deletion_allowed: bool = False
    alerts_allowed: bool = False
    publication_allowed: bool = False


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def bridge_pin(bridge):
    return digest(asdict(bridge))


def case_replay(batches, pins):
    need(type(batches) is tuple and type(pins) is tuple
         and 1 <= len(batches) == len(pins) <= MAX_CASE_BATCHES, "case_history_bound")
    history = ()
    for batch,pin in zip(batches,pins):
        need(type(batch) is cases.Batch and pin_ok(pin), "case_batch")
        rows = (batch.cases,batch.actions,batch.geometries,batch.receipts,batch.reviews)
        need(all(type(r) is tuple for r in rows) and sum(map(len,rows)) <= MAX_RECORDS, "case_row_cap")
        history,result = cases.admit(history,batch,pin)
        need(result.decision != "HOLD", "case_history")
    return result


def integrate(archive, expected, batches, case_pins, bridges=(), reviewed_pins=(), packets=()):
    """Combine exact independent fixture pins; no guessed cross-schema mapping.

    Latest *attempt* must be complete, not just a previous complete snapshot.
    Explicit mappings are conservative one-to-one within this fixture; all
    site geometry children of a mapped action must pass, or no site candidate.
    Known case relationships may remain unlocated. No coordinates returned.
    """
    try:
        replay = restore(archive,expected)
        if not replay.attempts or replay.dispositions[-1] != "COMPLETE_SYNTHETIC":
            return Result("ABSTAIN","latest_aiv_incomplete")
        attempt = replay.attempts[-1]
        graph = assess(attempt.raw,attempt.plan.raw_sha256).graph
        need(graph is not None, "aiv_graph")
        case_result = case_replay(batches,case_pins)
        latest_case = batches[-1]
        need(latest_case.scope == graph.scope, "scope")
        need(type(bridges) is tuple and type(reviewed_pins) is tuple
             and len(bridges) == len(reviewed_pins) <= MAX_RECORDS
             and type(packets) is tuple and len(packets) <= MAX_RECORDS, "bridge_bound")
        nodes = {n.key:n for n in graph.nodes}
        parents = {r.child:r.parent for r in graph.relations}
        relations = {link.action for link in case_result.links}
        geometries = {g.key:g for g in latest_case.geometries}
        by_action, by_aiv, mapped_geometry, by_packet = {}, set(), {}, {}
        total = 0
        for bridge,pin in zip(bridges,reviewed_pins):
            need(type(bridge) is Bridge and pin_ok(pin) and type(bridge.geometries) is tuple
                 and len(bridge.geometries) <= MAX_RECORDS
                 and type(bridge.case_action) is cases.Key and type(bridge.aiv_action) is Key,
                 "bridge_shape")
            total += len(bridge.geometries)
            need(total <= MAX_RECORDS and bridge.attempt_sha256 == attempt_pin(attempt)
                 and bridge.observation_sha256 == graph.pin and bridge.case_batch_sha256 == case_pins[-1]
                 and bridge.assertion == "synthetic-explicit-action-geometry-map"
                 and pin_ok(bridge.evidence_sha256)
                 and bridge.case_action in relations and bridge.case_action not in by_action
                 and bridge.aiv_action in nodes and bridge.aiv_action.kind == "action"
                 and bridge.aiv_action not in by_aiv, "bridge_binding")
            seen_case = set()
            for item in bridge.geometries:
                need(type(item) is GeometryBinding and type(item.case_geometry) is cases.Key
                     and type(item.aiv_geometry) is Key and pin_ok(item.packet_sha256)
                     and item.case_geometry in geometries and item.case_geometry not in seen_case
                     and item.aiv_geometry in nodes and item.aiv_geometry not in mapped_geometry,
                     "geometry_mapping")
                g = geometries[item.case_geometry]
                a = nodes[item.aiv_geometry]
                need(g.action == bridge.case_action and cases.GEOMETRY[g.semantics] == "SITE_METADATA_ONLY"
                     and a.key.kind == "geometry" and a.key.layer == g.key.layer
                     and a.crs == g.crs and parents.get(a.key) == bridge.aiv_action, "geometry_binding")
                seen_case.add(item.case_geometry)
                mapped_geometry[item.aiv_geometry] = item
            need(bridge_pin(bridge) == pin, "bridge_review_pin")
            by_action[bridge.case_action] = bridge
            by_aiv.add(bridge.aiv_action)
        for packet in packets:
            need(type(packet) is Packet and type(packet.geometry) is Key
                 and packet.geometry in mapped_geometry and packet.geometry not in by_packet
                 and type(packet.raw) is bytes and 0 < len(packet.raw) <= MAX_BYTES, "packet_shape")
            item = mapped_geometry[packet.geometry]
            need(sha(packet.raw) == item.packet_sha256, "packet_pin")
            result = quality(attempt.raw,graph.pin,packet.raw,item.packet_sha256)
            need(result.decision != "HOLD", "packet_quality_hold")
            # G2c.3 has already strictly parsed nonduplicate JSON, evaluated
            # observation/node/CRS/evidence binding and checked exact pin.
            ref = json.loads(packet.raw)["ref"]
            k = packet.geometry
            need((ref["kind"],ref["layer"],ref["local_id"]) ==
                 (k.kind,k.layer,k.local_id), "packet_geometry_binding")
            by_packet[k] = result
        out = []
        for link in case_result.links:
            bridge = by_action.get(link.action)
            if bridge is None:
                out.append(Pair(link.case,link.action,None,"UNLOCATED","no_explicit_mapping"))
                continue
            context = {k:semantics for k,semantics in link.geometry_context}
            aiv_children = {k for k,parent in parents.items() if parent == bridge.aiv_action
                            and k.kind == "geometry"}
            mapped_case = {x.case_geometry for x in bridge.geometries}
            mapped_aiv = {x.aiv_geometry for x in bridge.geometries}
            reason = None
            if (not context or any(s != "SITE_METADATA_ONLY" for s in context.values())
                    or not aiv_children or set(context) != mapped_case or aiv_children != mapped_aiv):
                reason = "incomplete_or_reference_context"
            elif not all(k in by_packet for k in mapped_aiv):
                reason = "missing_quality_packet"
            elif not all(by_packet[k].decision == "SYNTHETIC_QUALITY_ONLY" for k in mapped_aiv):
                reason = "geometry_abstention"
            if reason:
                out.append(Pair(link.case,link.action,bridge.aiv_action,"UNLOCATED",reason))
            else:
                out.append(Pair(link.case,link.action,bridge.aiv_action,
                                "SYNTHETIC_CANDIDATE_ONLY","all_fixture_receipts",len(mapped_aiv)))
        linked = {link.case for link in case_result.links}
        unlinked = tuple(sorted(x.key for x in latest_case.cases if x.key not in linked))
        return Result("SYNTHETIC_RECEIPTS_ONLY" if out else "UNLOCATED",
                      "independent_fixture_chain",tuple(out),unlinked)
    except (ValueError,TypeError,KeyError,AttributeError,RecursionError,OverflowError):
        return Result("HOLD","inconsistent_or_malformed_receipts")
