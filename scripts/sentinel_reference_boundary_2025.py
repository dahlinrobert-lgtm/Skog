"""Offline byte-pinned 2025 administrative candidate census. No geometry engine."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import sqlite3
import stat
import tempfile
import zipfile

ZIP_NAME = "kommun-lan-rike_2025.zip"
MEMBER = "kommun-lan-rike_2025.gpkg"
ZIP_BYTES = 5962980
GPKG_BYTES = 10981376
ZIP_SHA = "f8ecef5ca39fedc6bbb31ddb952050ebeb584a15f7f0fa881a54167faba5090e"
GPKG_SHA = "94edf29c9b2041bc1a207e58531e37db7b94e34e73cda6ed7aafb4fcce91a2c4"
COUNTS = {"kommun": 290, "lan": 21, "rike": 1}
TARGETS = {"2580": "Luleå kommun", "2582": "Bodens kommun"}
START, END = "2025-01-01", "2025-12-31"


class Blocked(ValueError):
    pass


def require(ok, reason):
    if not ok:
        raise Blocked(reason)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_pinned(path, size, sha):
    path = Path(path)
    require(not path.is_symlink() and path.is_file(), "not_regular_file")
    with path.open("rb") as source:
        payload = source.read(size + 1)
    require(len(payload) == size and digest(payload) == sha, "byte_pin_mismatch")
    return payload


def member_bytes(payload, expected_size):
    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        members = archive.infolist()
        require(len(members) == 1, "member_count")
        item = members[0]
        require(item.filename == MEMBER and item.file_size == expected_size
                and not item.flag_bits & 1
                and stat.S_IFMT(item.external_attr >> 16) in (0, stat.S_IFREG)
                and item.compress_type in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED),
                "member_metadata")
        with archive.open(item) as source:
            data = source.read(expected_size + 1)
            require(len(data) == expected_size and not source.read(1), "member_size")
        return data


def census(db):
    db.execute("PRAGMA trusted_schema=OFF")
    db.execute("PRAGMA query_only=ON")
    require(db.execute("PRAGMA application_id").fetchone() == (1196444487,),
            "application_id")
    require(db.execute("PRAGMA user_version").fetchone() == (10400,), "user_version")
    tables = {r[1] for r in db.execute("PRAGMA table_list")
              if r[0] == "main" and r[2] == "table"}
    require(set(COUNTS) | {"gpkg_contents", "gpkg_geometry_columns",
                           "gpkg_spatial_ref_sys"} <= tables, "required_tables")
    require(db.execute("PRAGMA integrity_check").fetchall() == [("ok",)], "integrity")
    contents = db.execute("SELECT table_name,data_type,srs_id FROM gpkg_contents LIMIT 4").fetchall()
    require(sorted(contents) == sorted((t, "features", 3006) for t in COUNTS), "contents")
    geom = db.execute("SELECT table_name,column_name,geometry_type_name,srs_id,z,m "
                      "FROM gpkg_geometry_columns LIMIT 4").fetchall()
    require(sorted(geom) == sorted((t, "geometri", "MULTIPOLYGON", 3006, 0, 0)
                                   for t in COUNTS), "geometry_metadata")
    require(db.execute("SELECT organization,organization_coordsys_id FROM "
                       "gpkg_spatial_ref_sys WHERE srs_id=3006 LIMIT 2").fetchall()
            == [("EPSG", 3006)], "crs")
    for t, count in COUNTS.items():
        # Table names are fixed constants, not source-derived identifiers.
        columns = {r[1]: (r[2], r[6]) for r in db.execute(f"PRAGMA table_xinfo({t})")}
        require(columns.get("geometri") == ("MULTIPOLYGON", 0), "geometry_column")
        require(db.execute(f"SELECT count(*) FROM {t}").fetchone() == (count,), "layer_count")
        require(db.execute(f"SELECT count(*) FROM {t} WHERE referensdatumfran=? "
                           "AND referensdatumtill=?", (START, END)).fetchone() == (count,),
                "reference_period")
    counties = db.execute("SELECT lanskod FROM lan LIMIT 22").fetchall()
    codes = {r[0] for r in counties}
    require(len(codes) == 21 and all(isinstance(c, str) and re.fullmatch(r"[0-9]{2}", c)
                                    for c in codes) and "25" in codes, "county_codes")
    municipalities = db.execute("SELECT kommunkod,lanskod FROM kommun LIMIT 291").fetchall()
    require(len({c for c, _ in municipalities}) == 290
            and all(isinstance(c, str) and re.fullmatch(r"[0-9]{4}", c)
                    and k in codes and c[:2] == k for c, k in municipalities),
            "municipality_codes")
    for code, name in TARGETS.items():
        rows = db.execute("SELECT lanskod,beslutatnamn FROM kommun WHERE kommunkod=? LIMIT 2",
                          (code,)).fetchall()
        require(rows == [("25", name)], "target_identity")
    require(db.execute("SELECT beslutatnamn FROM lan WHERE lanskod='25' LIMIT 2").fetchall()
            == [("Norrbottens län",)], "county_identity")
    return {"layer_counts": COUNTS.copy(), "epsg": 3006, "sqlite_integrity_ok": True,
            "unique_municipality_codes": 290, "unique_county_codes": 21,
            "target_municipality_counts": dict.fromkeys(TARGETS, 1),
            "target_county_code": "25", "reference_period": [START, END],
            "reference_period_rows": sum(COUNTS.values())}


def review(zip_path, gpkg_path):
    payload = read_pinned(zip_path, ZIP_BYTES, ZIP_SHA)
    separate = read_pinned(gpkg_path, GPKG_BYTES, GPKG_SHA)
    member = member_bytes(payload, GPKG_BYTES)
    require(member == separate, "member_identity_mismatch")
    with tempfile.TemporaryDirectory(prefix="skog-boundary-2025-") as directory:
        path = Path(directory) / "private.gpkg"
        path.write_bytes(member)
        db = sqlite3.connect(path.as_uri() + "?mode=ro&immutable=1", uri=True)
        try:
            report = census(db)
        finally:
            db.close()
    return dict(report, status="boundary_2025_candidate_census_complete",
                archive_bytes=ZIP_BYTES, archive_sha256=ZIP_SHA,
                member_bytes=GPKG_BYTES, member_sha256=GPKG_SHA,
                member_crc_verified=True, standalone_matches_member=True,
                temporary_cleanup_complete=True, geometry_values_read=False,
                topology_verified=False, geographic_containment_verified=False,
                supplier_checksum_verified=False, historical_fitness_verified=False,
                accepted_reference=False, actual_selection_verified=False,
                model_evaluation_authorized=False, customer_publication=False,
                network_requests=0)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--confirm-offline-boundary-2025", action="store_true")
    parser.add_argument("zip", nargs="?")
    parser.add_argument("gpkg", nargs="?")
    args = parser.parse_args()
    if not args.confirm_offline_boundary_2025:
        print(json.dumps({"status": "blocked", "reason": "confirmation_required"}))
        return 2
    try:
        require(args.zip and args.gpkg, "paths_required")
        report = review(args.zip, args.gpkg)
    except Blocked as exc:
        print(json.dumps({"status": "blocked", "reason": str(exc)}))
        return 2
    except (OSError, sqlite3.Error, zipfile.BadZipFile, ValueError, RuntimeError):
        print(json.dumps({"status": "blocked", "reason": "offline_review_failed"}))
        return 2
    print(json.dumps(report, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
