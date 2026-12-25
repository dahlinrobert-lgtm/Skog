#!/usr/bin/env python3
"""Offline comparison of retained snapshot payloads; never writes archive/source data.

Measures hypothetical gzip frame stores, including manifest and periodic full
state checkpoints. Preserves exact *expanded JSON* bytes, not original gzip
headers. Not a production codec or a source eligibility check.
"""
import argparse
import copy
import gzip
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

LAYERS = ("points", "lines", "areas")
NAME = re.compile(r"samrad_(\d{8}T\d{6}Z)\.json\.gz")
MAX_GZIP = 64 * 1024 * 1024
MAX_RAW = 256 * 1024 * 1024


def dump(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def pack(value):
    return gzip.compress(dump(value), compresslevel=9, mtime=0)


def unpack(blob):
    return json.loads(gzip.decompress(blob), object_pairs_hook=unique_pairs)


def split(raw):
    value = json.loads(raw, object_pairs_hook=unique_pairs)
    if dump(value) != raw:
        raise ValueError("input not exact compact JSON roundtrip")
    if (value.get("schema_version") != 1 or value.get("status") != "success"
            or value.get("source_id") != "skogsstyrelsen.samrad"
            or not isinstance(value.get("scope_hash"), str) or not value["scope_hash"]
            or set(value["layers"]) != set(LAYERS)):
        raise ValueError("unsupported snapshot envelope")
    state = {}
    for name in LAYERS:
        layer = value["layers"][name]
        rows = layer["features"]
        if layer.get("status") != "success" or not isinstance(rows, list):
            raise ValueError("unsupported layer")
        entries = {}
        for row in rows:
            key = row.get("id")
            if key is None or key == "":
                key = row.get("properties", {}).get("ObjectId")
            if key is None or key == "":
                key = row.get("properties", {}).get("OBJECTID")
            if isinstance(key, bool) or not isinstance(key, (str, int)) or key == "":
                raise ValueError("missing/unsupported feature identity")
            key = str(key)
            if key in entries:
                raise ValueError("ambiguous layer identity")
            entries[key] = row
        state[name] = entries
        layer["features"] = []
    return value, state


def geometry_encode(state, pool):
    result = copy.deepcopy(state)
    additions = {}
    for rows in result.values():
        for row in rows.values():
            if "geometry" not in row:
                raise ValueError("missing geometry key")
            geometry = row["geometry"]
            digest = sha(dump(geometry))
            if digest in pool and dump(pool[digest]) != dump(geometry):
                raise ValueError("geometry digest collision")
            if digest not in pool:
                additions[digest] = geometry
                pool[digest] = geometry
            row["geometry"] = digest
    return result, additions


def frame(meta, state, old, checkpoint):
    updates, removals, orders = {}, {}, {}
    for layer in LAYERS:
        prev, cur = old.get(layer, {}), state[layer]
        updates[layer] = {k: v for k, v in cur.items()
                          if checkpoint or k not in prev or dump(prev[k]) != dump(v)}
        removals[layer] = [] if checkpoint else [k for k in prev if k not in cur]
        if checkpoint or list(prev) != list(cur):
            orders[layer] = list(cur)
    return {"checkpoint": checkpoint, "meta": meta,
            "upsert": updates, "remove": removals, "order": orders}


def restore(blob, state, pool=None):
    f = unpack(blob)
    if f["checkpoint"]:
        state = {k: {} for k in LAYERS}
    else:
        state = {layer: dict(rows) for layer, rows in state.items()}
    for layer in LAYERS:
        for key in f["remove"][layer]:
            del state[layer][key]
        state[layer].update(f["upsert"][layer])
        if layer in f["order"]:
            order = f["order"][layer]
            if len(order) != len(state[layer]) or set(order) != set(state[layer]):
                raise ValueError("invalid order")
            state[layer] = {key: state[layer][key] for key in order}
    meta = f["meta"]
    for layer in LAYERS:
        rows = copy.deepcopy(list(state[layer].values()))
        if pool is not None:
            for row in rows:
                digest = row["geometry"]
                geometry = pool[digest]
                if sha(dump(geometry)) != digest:
                    raise ValueError("geometry digest mismatch")
                row["geometry"] = geometry
        meta["layers"][layer]["features"] = rows
    return dump(meta), state


def benchmark(entries, checkpoint_every, pooled):
    frames, pools, index = [], [], []
    old, pool = {}, {}
    previous_scope = None
    changes = Counter()
    checkpoint_at = 0
    for i, (name, raw, original_size, original_sha) in enumerate(entries):
        meta, state = split(raw)
        scope = meta["scope_hash"]
        checkpoint = i % checkpoint_every == 0 or scope != previous_scope
        if checkpoint:
            checkpoint_at = i
        previous_scope = scope
        if i:
            if scope == entries_scope:
                for layer in LAYERS:
                    prev, cur = previous_raw[layer], state[layer]
                    changes["added"] += len(cur.keys() - prev.keys())
                    changes["removed"] += len(prev.keys() - cur.keys())
                    changes["changed"] += sum(dump(prev[k]) != dump(cur[k]) for k in prev.keys() & cur.keys())
                    changes["unchanged"] += sum(dump(prev[k]) == dump(cur[k]) for k in prev.keys() & cur.keys())
            else:
                changes["scope_transitions"] += 1
        previous_raw, entries_scope = state, scope
        if pooled:
            state, additions = geometry_encode(state, pool)
            pools.append(pack(additions) if additions else b"")
        else:
            pools.append(b"")
        blob = pack(frame(meta, state, old, checkpoint))
        frames.append(blob)
        index.append({"path": name, "expanded_sha256": sha(raw),
                      "original_gzip_sha256": original_sha, "original_bytes": original_size,
                      "frame_sha256": sha(blob), "pool_sha256": sha(pools[-1]),
                      "checkpoint": checkpoint_at})
        old = state
    manifest = pack({"version": 1, "pooled": pooled, "checkpoint_every": checkpoint_every, "entries": index})
    # Read back from serialized frames, resetting state at each checkpoint.
    # This reconstructs every target along its checkpoint chain in order.
    # A pooled checkpoint additionally needs the earlier geometry pool.
    read_index = unpack(manifest)["entries"]
    playback_pool = {} if pooled else None
    replay = {}
    for i, row in enumerate(read_index):
        if pooled:
            if sha(pools[i]) != row["pool_sha256"]:
                raise ValueError("pool digest mismatch")
            if pools[i]:
                for digest, geometry in unpack(pools[i]).items():
                    if digest in playback_pool or sha(dump(geometry)) != digest:
                        raise ValueError("invalid geometry pool")
                    playback_pool[digest] = geometry
        if sha(frames[i]) != row["frame_sha256"]:
            raise ValueError("frame digest mismatch")
        if i == row["checkpoint"]:
            replay = {}
        raw, replay = restore(frames[i], replay, playback_pool)
        if raw != entries[i][1] or sha(raw) != row["expanded_sha256"]:
            raise ValueError("expanded JSON replay mismatch")
    frame_bytes, pool_bytes = sum(map(len, frames)), sum(map(len, pools))
    return {"mode": "geometry_pool" if pooled else "whole_feature",
            "checkpoint_every": checkpoint_every, "frames_bytes": frame_bytes,
            "pool_bytes": pool_bytes, "manifest_bytes": len(manifest),
            "total_bytes": frame_bytes + pool_bytes + len(manifest),
            "reconstructed": len(entries), "checkpoints": sum(i == x["checkpoint"] for i,x in enumerate(index)),
            "max_replay_frames": max(i-x["checkpoint"]+1 for i,x in enumerate(index)),
            "unique_geometries": len(pool) if pooled else None, "adjacent_feature_counts": dict(changes)}


def identity_census(entries):
    """Diagnostic UUID comparison only; never emits identifiers or events."""
    counts = Counter()
    seen_oids, seen_uuids, uuid_oids = set(), set(), {}
    previous = None
    for _, raw, _, _ in entries:
        meta, state = split(raw)
        current = {}
        for layer, rows in state.items():
            for oid, row in rows.items():
                seen_oids.add((layer, oid))
                uuid = row.get("properties", {}).get("UUID")
                if not isinstance(uuid, str) or not uuid:
                    counts["missing_uuid"] += 1
                    continue
                key = (layer, uuid)
                if key in current:
                    raise ValueError("ambiguous UUID within layer; diagnostic HOLD")
                current[key] = (oid, row)
                seen_uuids.add(key)
                uuid_oids.setdefault(key, set()).add(oid)
        if previous is not None and meta["scope_hash"] == prior_scope:
            counts["uuid_added"] += len(current.keys() - previous.keys())
            counts["uuid_removed"] += len(previous.keys() - current.keys())
            for key in current.keys() & previous.keys():
                oid_a, a = previous[key]
                oid_b, b = current[key]
                counts["uuid_shared"] += 1
                counts["oid_changed_on_uuid"] += oid_a != oid_b
                counts["geometry_changed_on_uuid"] += a.get("geometry") != b.get("geometry")
                counts["non_oid_properties_changed_on_uuid"] += (
                    {k:v for k,v in a["properties"].items() if k != "ObjectId"} !=
                    {k:v for k,v in b["properties"].items() if k != "ObjectId"})
                counts["exact_same_on_uuid"] += dump(a) == dump(b)
        previous, prior_scope = current, meta["scope_hash"]
    return {"unique_layer_oid": len(seen_oids), "unique_layer_uuid": len(seen_uuids),
            "uuid_with_multiple_oids": sum(len(ids) > 1 for ids in uuid_oids.values()),
            "counts": dict(counts)}


def read_entries(directory, manifest):
    entries = []
    expected = json.loads(manifest.read_text())
    for item in expected:
        name = Path(item["path"]).name
        if not NAME.fullmatch(name):
            raise ValueError("unexpected path")
        file = directory / name
        if file.stat().st_size != item["size"] or item["size"] > MAX_GZIP:
            raise ValueError("gzip size mismatch")
        b = file.read_bytes()
        oid = hashlib.sha1(f"blob {len(b)}\0".encode() + b).hexdigest()
        if oid != item["sha"]:
            raise ValueError("Git blob mismatch")
        with gzip.open(file, "rb") as stream:
            raw = stream.read(MAX_RAW+1)
        if len(raw) > MAX_RAW:
            raise ValueError("expanded limit")
        entries.append((name, raw, len(b), sha(b)))
    if not entries or [e[0] for e in entries] != sorted(set(e[0] for e in entries)):
        raise ValueError("empty, duplicate or unordered input")
    return entries


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    entries = read_entries(args.directory, args.manifest)
    results = [benchmark(entries, n, pool) for n in (15, 45) for pool in (False, True)]
    print(json.dumps({"observations": len(entries), "days": len({e[0][7:15] for e in entries}),
        "first": entries[0][0], "last": entries[-1][0],
        "original_gzip_bytes": sum(e[2] for e in entries),
        "expanded_bytes": sum(len(e[1]) for e in entries), "identity_census": identity_census(entries), "variants": results}, indent=2))


if __name__ == "__main__":
    main()
