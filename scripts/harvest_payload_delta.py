"""Synthetic feature-payload delta prototype, independent of production archives."""
import hashlib
import json
from collections import Counter

def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False).encode("ascii")

def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()

def snapshot(rows, schema, *, complete):
    if complete is not True:
        raise ValueError("incomplete input")
    objects = {}
    refs = []
    ids = set()
    for row in rows:
        fid, oid, payload = row
        if type(fid) is not int or type(oid) is not int or fid in ids:
            raise ValueError("invalid or duplicate fid")
        ids.add(fid)
        key = digest(payload)
        objects[key] = payload
        refs.append([fid, oid, key])
    refs.sort()
    if not refs:
        raise ValueError("empty input")
    manifest = {"schema": schema, "refs": refs}
    return manifest, objects

def restore(manifest, objects):
    rows = []
    seen = set()
    for fid, oid, key in manifest["refs"]:
        if fid in seen or key not in objects or digest(objects[key]) != key:
            raise ValueError("invalid reference or payload")
        seen.add(fid)
        rows.append([fid, oid, objects[key]])
    rebuilt, _ = snapshot(rows, manifest["schema"], complete=True)
    if rebuilt != manifest:
        raise ValueError("noncanonical manifest")
    return rows

def create_delta(base, target, base_objects, target_objects):
    restore(base, base_objects)
    restore(target, target_objects)
    if base["schema"] != target["schema"]:
        raise ValueError("schema mismatch")
    needed = {ref[2] for ref in target["refs"]}
    additions = {k: target_objects[k] for k in sorted(needed - set(base_objects))}
    return {"version": 1, "base_sha256": digest(base), "target_sha256": digest(target),
            "target": target, "objects": additions}

def apply_delta(base, base_objects, delta, expected_target_sha256):
    restore(base, base_objects)
    if delta["version"] != 1 or delta["base_sha256"] != digest(base):
        raise ValueError("wrong base")
    target = delta["target"]
    if target["schema"] != base["schema"] or digest(target) != delta["target_sha256"] or delta["target_sha256"] != expected_target_sha256:
        raise ValueError("target identity mismatch")
    needed = {ref[2] for ref in target["refs"]} - set(base_objects)
    if set(delta["objects"]) != needed:
        raise ValueError("unexpected payload set")
    objects = dict(base_objects)
    for key, payload in delta["objects"].items():
        if digest(payload) != key:
            raise ValueError("corrupt payload")
        objects[key] = payload
    rows = restore(target, objects)
    return rows, objects
