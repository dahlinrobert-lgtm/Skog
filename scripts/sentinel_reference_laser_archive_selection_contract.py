"""Bind a synthetic MLSD selection to a synthetic verified archive.

No live listing, network, path, credentials or storage. Digests bind fixture
identity, not authenticity or authorization.
"""
if __name__ == "__main__":
    print('{"status":"blocked","reason":"archive_selection_activation_not_implemented","network_requests":0}')
    raise SystemExit(2)

import hashlib
import json
from . import sentinel_reference_laser_ftps_inventory_contract as inventory
from . import sentinel_reference_laser_ftps_transport_rehearsal as transport
from . import sentinel_reference_laser_ftps_mlsd_rehearsal as wire
from . import sentinel_reference_laser_private_archive_contract as archive


def _digest(obj):
    raw = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")
    return hashlib.sha256(raw).hexdigest()


def _report(reason, selection=None, manifest=None, plan=None, binding=None):
    return {**archive._report(reason, plan, manifest),
            "synthetic_selection_sha256": selection,
            "synthetic_binding_sha256": binding,
            "actual_listing_complete": False,
            "actual_selection_verified": False,
            "receipt_is_authorization": False}


def _selection(transcript, generation, names):
    generation = archive._generation(generation)
    if type(names) is not list or not 1 <= len(names) <= archive.MAX_FILES:
        raise inventory.Stop("selection_budget")
    folded = set()
    for name in names:
        key = inventory._safe_name(name)
        if key in folded:
            raise inventory.Stop("selection_duplicate")
        folded.add(key)
    reason, raw = transport._validated_payload(transcript)
    if reason is not None:
        raise inventory.Stop(reason)
    entries = wire._wire_entries(raw)
    # Validate the ENTIRE listing, including unselected rows, before selection.
    inventory._census({"fixture_complete": True, "entries": entries})
    by_name = {row["name"]: row["facts"] for row in entries}
    selected = {}
    for name in names:
        facts = by_name.get(name)
        if facts is None:
            raise inventory.Stop("selection_missing")
        if facts["type"] != "file" or int(facts["size"]) == 0:
            raise inventory.Stop("selection_not_nonempty_file")
        date = facts.get("modify")
        modified = None if date is None else (
            f"{date[:4]}-{date[4:6]}-{date[6:8]}T{date[8:10]}:{date[10:12]}:{date[12:14]}Z")
        selected[name] = (int(facts["size"]), modified)
    receipt = _digest({"version": "fixture-selection-v1", "generation": generation,
                       "scope": "fixture-small-sample",
                       "wire_sha256": hashlib.sha256(raw).hexdigest(),
                       "names": sorted(names)})
    return receipt, selected


def select_synthetic(transcript, generation, names):
    """Issue a digest-only receipt for an explicit bounded name selection."""
    try:
        receipt, _ = _selection(transcript, generation, names)
        return _report("synthetic_selection_complete", selection=receipt)
    except inventory.Stop as exc:
        return _report(exc.args[0])


def verify_synthetic_binding(transcript, receipt, fixture, observations):
    """Replay selection, match exact listed facts, then verify all three copies."""
    try:
        archive._digest(receipt)
        archive._plan(fixture)
        entries = fixture["entries"]
        calculated, selected = _selection(transcript, fixture["generation"],
                                          [row["name"] for row in entries])
        if receipt != calculated:
            raise inventory.Stop("selection_receipt_mismatch")
        for row in entries:
            size, modified = selected[row["name"]]
            if row["declared_bytes"] != size:
                raise inventory.Stop("selection_size_mismatch")
            if row["remote_modified_utc"] != modified:
                raise inventory.Stop("selection_modify_mismatch")
        checked = archive.verify_synthetic_copies(fixture, observations)
        if checked["reason"] != "synthetic_manifest_verified":
            raise inventory.Stop(checked["reason"])
        manifest = checked["synthetic_manifest_sha256"]
        plan = checked["synthetic_capacity_plan"]
        binding = _digest({"version": "fixture-archive-binding-v1",
                           "selection_sha256": calculated,
                           "manifest_sha256": manifest, "capacity_plan": plan})
        return _report("synthetic_archive_binding_complete", calculated,
                       manifest, plan, binding)
    except inventory.Stop as exc:
        return _report(exc.args[0])
