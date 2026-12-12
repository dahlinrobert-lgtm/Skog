"""Local experimental hash index; not a delta archive."""
import argparse
import gzip
import hashlib
import json
import shutil
import sqlite3
import struct
import tempfile
import zipfile
from pathlib import Path
from download_skogsstyrelsen_harvest_backups import SOURCES, sha256_file, quote_identifier, MAX_GPKG_UNCOMPRESSED_BYTES

def encode(value):
    if isinstance(value, bytes):
        return ["blob", value.hex()]
    if isinstance(value, float):
        return ["real", struct.pack(">d", value).hex()]
    return [type(value).__name__, value]

def serial(value):
    return json.dumps(value, ensure_ascii=True, separators=(",", ":"), allow_nan=False).encode("ascii")

def digest(value):
    return hashlib.sha256(value).hexdigest()

def hashes(geometry, attributes):
    from shapely import from_wkb, normalize, to_wkb
    if not isinstance(geometry, bytes) or len(geometry) < 8 or geometry[:3] != b"GP\x00":
        raise ValueError("invalid GeoPackage geometry")
    flags = geometry[3]
    envelope = (flags >> 1) & 7
    if envelope > 4 or flags & 0xe0:
        raise ValueError("unsupported geometry flags")
    endian = "<" if flags & 1 else ">"
    if struct.unpack(endian + "i", geometry[4:8])[0] != 3006:
        raise ValueError("unexpected geometry CRS")
    offset = 8 + (0, 32, 48, 48, 64)[envelope]
    shape = from_wkb(geometry[offset:])
    if shape.geom_type not in ("Polygon", "MultiPolygon"):
        raise ValueError("unexpected geometry type")
    raw = digest(geometry)
    canonical = digest(to_wkb(normalize(shape), byte_order=1, include_srid=False))
    attr = digest(serial(attributes))
    return raw, canonical, attr, digest(serial([raw, attr])), digest(serial([canonical, attr]))

def build(root, output):
    import shapely
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    records = manifest["sources"]
    if manifest.get("schema_version") != 1 or manifest.get("status") != "complete" or len(records) != len(SOURCES) or {r["dataset"] for r in records} != {s["dataset"] for s in SOURCES}:
        raise ValueError("complete v1 manifest required")
    output.mkdir()
    reports = []
    for source in SOURCES:
        record = next(r for r in records if r["dataset"] == source["dataset"])
        inspection = record["inspection"]
        path = root / source["filename"]
        if record["status"] != "verified" or inspection["status"] != "verified" or path.stat().st_size != record["bytes"] or sha256_file(path) != record["sha256"]:
            raise ValueError("ZIP identity mismatch")
        with zipfile.ZipFile(path) as archive, tempfile.TemporaryDirectory(prefix="harvest-index-") as tmp:
            member = archive.getinfo(inspection["geopackage_member"])
            if member.file_size != inspection["geopackage_bytes"] or not 0 < member.file_size <= MAX_GPKG_UNCOMPRESSED_BYTES:
                raise ValueError("GeoPackage size mismatch")
            target = Path(tmp) / "source.gpkg"
            with archive.open(member) as src, target.open("xb") as dst:
                shutil.copyfileobj(src, dst, 1024 * 1024)
            if sha256_file(target) != inspection["geopackage_sha256"]:
                raise ValueError("GeoPackage identity mismatch")
            db = sqlite3.connect(target.as_uri() + "?mode=ro", uri=True)
            try:
                layers = inspection["feature_layers"]
                if len(layers) != 1:
                    raise ValueError("expected one layer")
                layer = layers[0]
                table = layer["table_name"]
                geom = layer["geometry_column"]
                q = quote_identifier
                schema = db.execute(f"PRAGMA table_info({q(table)})").fetchall()
                names = {r[1] for r in schema}
                if not {"fid", "OBJECTID", geom} <= names or layer["srs_id"] != 3006:
                    raise ValueError("unexpected schema")
                attrs = sorted(names - {"fid", "OBJECTID", geom})
                columns = ", ".join(map(q, ["fid", "OBJECTID", geom] + attrs))
                destination = output / (source["dataset"] + ".jsonl.gz")
                raw_seen, canonical_seen = set(), set()
                count = size = 0
                stream_hash = hashlib.sha256()
                with destination.open("xb") as file, gzip.GzipFile(filename="", fileobj=file, mode="wb", mtime=0) as zipped:
                    header = serial({"version": 1, "dataset": source["dataset"], "layer": table, "crs": 3006, "schema": schema, "zip_sha256": record["sha256"], "shapely": shapely.__version__, "geos": shapely.geos_version_string}) + b"\n"
                    zipped.write(header)
                    stream_hash.update(header)
                    size += len(header)
                    for fid, oid, geometry, *values in db.execute(f"SELECT {columns} FROM {q(table)} ORDER BY {q('fid')}"):
                        h = hashes(geometry, [[k, encode(v)] for k, v in zip(attrs, values)])
                        raw_seen.add(h[3])
                        canonical_seen.add(h[4])
                        line = serial([fid, oid, *h]) + b"\n"
                        zipped.write(line)
                        stream_hash.update(line)
                        size += len(line)
                        count += 1
                if count != layer["feature_count"]:
                    raise ValueError("row count mismatch")
                reports.append({"dataset": source["dataset"], "rows": count, "raw_duplicate_excess": count-len(raw_seen), "normalized_duplicate_excess": count-len(canonical_seen), "uncompressed_bytes": size, "compressed_bytes": destination.stat().st_size, "stream_sha256": stream_hash.hexdigest(), "gzip_sha256": sha256_file(destination)})
            finally:
                db.close()
    report = {"status": "complete", "version": 1, "retrieved_at_utc": manifest["retrieved_at_utc"], "layers": reports}
    with (output / "report.json").open("x", encoding="utf-8") as file:
        json.dump(report, file, indent=2)
    return report

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backup-dir", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(build(args.backup_dir.resolve(), args.output_dir.resolve()), indent=2))

if __name__ == "__main__":
    main()
