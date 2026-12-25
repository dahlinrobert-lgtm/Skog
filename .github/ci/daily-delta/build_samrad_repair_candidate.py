"""Rebuild a review-only event bundle from pinned, already-retained public data."""
import argparse
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from importlib.metadata import version

MAX_FILE = 16 * 1024 * 1024
MAX_BUNDLE = 16 * 1024 * 1024
SAMRAD = "skogsstyrelsen.samrad"
PLANNED = "skogsstyrelsen.harvest_notifications"


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def blob_id(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()


def read_checked(root, pin):
    path = root / pin["path"]
    require(path.is_file() and not path.is_symlink() and 0 < pin["size"] <= MAX_FILE
            and path.stat().st_size == pin["size"], "pinned path or size mismatch")
    with path.open("rb") as stream:
        raw = stream.read(MAX_FILE + 1)
    require(len(raw) == pin["size"] and blob_id(raw) == pin["sha"], "pinned Git identity mismatch")
    return raw


def verify_head(root, expected):
    value = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
    require(value == expected, "checkout head mismatch")


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def indexed(bundle, section, key):
    rows = bundle[section]
    result = {x[key]: x for x in rows}
    require(len(result) == len(rows), "duplicate derived identifier")
    return result


def compare(before, after, strict=True):
    result = {}
    for section, key in (("source_runs","run_id"),("observations","observation_id"),
                         ("events","event_id"),("relationships","relationship_id"),("chains","chain_id")):
        old, new = indexed(before, section, key), indexed(after, section, key)
        lost = set(old) - set(new)
        if strict and section != "relationships":
            require(not lost, "derived identifier loss: " + section)
        result[section] = {"before":len(old),"after":len(new),
                           "removed":len(lost),"added":len(set(new)-set(old)),
                           "changed_existing":sum(old[k]!=new[k] for k in set(old)&set(new))}
    for section in ("source_runs","observations"):
        same = [x for x in before[section] if x.get("source_id")==PLANNED] == [x for x in after[section] if x.get("source_id")==PLANNED]
        if strict:
            require(same, "planned source input changed")
        result[section]["planned_unchanged"] = same
    old_planned = [x for x in before["events"] if x["event_id"].startswith("planned-harvest:")]
    new_planned = [x for x in after["events"] if x["event_id"].startswith("planned-harvest:")]
    if strict:
        require(old_planned == new_planned, "planned events changed")
    result["events"]["planned_unchanged"] = old_planned == new_planned
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("base","history","review","pins","output"):
        parser.add_argument("--"+name,type=Path,required=True)
    a = parser.parse_args()
    require(not a.output.exists(), "output already exists")
    pins = json.loads(a.pins.read_text())
    for name in ("base","history","review"):
        verify_head(getattr(a,name),pins[name])
    main = {p["path"]:read_checked(a.base,p) for p in pins["main_inputs"]}
    review = {p["path"]:read_checked(a.review,p) for p in pins["review_inputs"]}
    archive = {p["path"]:read_checked(a.history,p) for p in pins["archive"]}
    directory = a.history/"data/samrad_snapshots"
    require({x.relative_to(a.history).as_posix() for x in directory.iterdir()} == set(archive),
            "unexpected archive path inventory")
    old_names = set(pins["main_archive_paths"])
    require(len(archive)==45 and len(old_names)==44 and old_names < set(archive), "unexpected archive union")
    newest = max(archive)
    require(set(archive)-old_names=={newest}, "unexpected missing original")
    sys.path.insert(0,str(a.base.resolve()))
    from scripts.samrad_archive_receipt import decode, validate_payload, MAX_EXPANDED, sha
    manifest = decode(review["data/samrad_latest_manifest.json"])
    require(manifest["snapshot"]["path"]==newest and manifest["snapshot"]["bytes"]==len(archive[newest])
            and manifest["snapshot"]["sha256"]==sha(archive[newest]), "latest original mismatch")
    with gzip.GzipFile(fileobj=io.BytesIO(archive[newest])) as f:
        expanded=f.read(MAX_EXPANDED+1)
    require(len(expanded)<=MAX_EXPANDED,"expanded size limit")
    payload=decode(expanded)
    validate_payload(manifest,payload,{"checked_at":manifest["checked_at"],"scope_hash":manifest["scope_hash"]})
    rendered=(json.dumps(payload,ensure_ascii=False,indent=2,allow_nan=False)+"\n").encode()
    require(rendered==review["data/samrad_latest.json"],"latest exact bytes disagree")
    require(main["data/harvest_event_bundle.json"]==main["docs/data/harvest_event_bundle.json"],"main bundle copies differ")
    prior = decode(main["data/harvest_event_bundle.json"])
    with tempfile.TemporaryDirectory(prefix="samrad-repair-") as tmp:
        root=Path(tmp)
        for path,data in main.items():
            write(root/path,data)
        for path in old_names:
            write(root/path,archive[path])
        out=root/"data/harvest_event_bundle.json"
        def build():
            subprocess.run([sys.executable,str(root/"scripts/build_harvest_event_bundle.py")],
                           cwd=root,check=True,timeout=60,env={**os.environ,"PROJ_NETWORK":"OFF"})
            require(0<out.stat().st_size<=MAX_BUNDLE,"bundle size limit")
            raw=out.read_bytes()
            return raw,decode(raw)
        baseline_raw,baseline=build()
        write(root/newest,archive[newest])
        for path,data in review.items():
            write(root/path,data)
        candidate_raw,candidate=build()
        again,_=build()
        require(again==candidate_raw,"nondeterministic rebuild")
        require(sum(x["source_id"]==SAMRAD for x in candidate["source_runs"])==21,"unexpected eligible Samråd run count")
        require(any(x.get("snapshot_ref")==newest for x in candidate["source_runs"]),"latest observation not represented")
        rebuilt=compare(baseline,candidate)
        existing=compare(prior,candidate,strict=False)
        # Re-read original input bytes to ensure the builder never changed the archive.
        require(all((root/path).read_bytes()==data for path,data in archive.items()),"archive mutated during rebuild")
        report={"status":"PASS","publication_authorized":False,"source_total_reconciled":False,
                "pins":{"base":pins["base"],"history":pins["history"],"review":pins["review"]},
                "archive_paths":45,"eligible_samrad_observations":21,"newest":newest,
                "latest_pair_verified":True,"schema_validation_passed":True,
                "deterministic_rebuild":True,"planned_events_unchanged":True,
                "bundle_sha256":hashlib.sha256(candidate_raw).hexdigest(),
                "bundle_git_blob":blob_id(candidate_raw),"bundle_bytes":len(candidate_raw),
                "fresh_baseline_delta":rebuilt,"existing_bundle_delta":existing,"existing_bundle_delta_requires_review":True,
                "packages":{name:version(name) for name in ("shapely","pyproj","jsonschema")}}
        a.output.mkdir()
        write(a.output/"harvest_event_bundle.json",candidate_raw)
        write(a.output/"receipt.json",(json.dumps(report,indent=2,sort_keys=True)+"\n").encode())
        print(json.dumps(report,sort_keys=True))


if __name__=="__main__":
    main()
