"""GD8c.1: exact synthetic GeoPackage-shaped SQLite transport fixture.

The fixed bytes are an offline test specimen, not a generic untrusted
GeoPackage validator or a formal OGC conformance claim.
"""
import base64
import hashlib
import sqlite3
import struct
import zlib

EXPECTED_SIZE = 11264
EXPECTED_SHA256 = "e939104540af739525bee4a98e15e6042658c39d38c1c9f6bed5dc155eb3815c"
EXPECTED_MD5 = "99a82758d0504c19650aa59e37c95f0e"
# Frozen compressed bytes of a single synthetic SQLite 3.55.0 database.
# Independent of the SQLite version used to rebuild or read the specimen.
_ENCODED = (
    "eNrtmt9v2kYcwM82v9Ko06QqYplU9RYJAZodgQkhZJuULLlQVAIEzLa0yiwXDmIFbGYbNfQt6fp/"
    "LP/C9jfsdfsL9rCX7SXqy6S99CE72yEGh1TpS9XR+3CAvz/usO++9/XBUd8rqRaGbd3oKRbMgABg"
    "GLABIXCZBx6By+cIBoDEl/ZBofqoAN5A0HbmXtuHd7jX7DH7CpyB21IMhaIHOQaoWgsfmz90ydnK"
    "ysDSHVnu9I86cgfrPWwZQ7mpdwc9zZTTU9XhF3NsOBqPMy/3LOVpFztOTV2zsGaZEwK3VUObEoLS"
    "5tclBCdMMOHUlTWlh6GEvpNguUKejVIJVmvF3c3aPnyE9nnYUixFtoZ9nxMP1RZpRm2r2HAtjXJx"
    "r4FIBWw2DbVvqbrmGrbRzmajJMF4nIddxbTk5qGidTDcJmcmFXeR98Ejz4RpGW1L7eFEPLYvxHpC"
    "rCXFHq7Hdtdj7cdxPq7pz+LJJA97qiYfw+1Kg1ydKw09STketxHJs5mGKastWCxLqIBqPNyp1FCx"
    "ULYvOOHakrCGdlANlbdQ3e03s69YqtKVDdyWzaE58kvmA6HobvyNwzrqclmcEIN57vZV0xNiIBQM"
    "OUF1GmbC0WyWeZH2IsF3ptN07PW48HlA5wKvB4e/826IGt3oKJr6XPGiwGtg3EauSDda5POmNWnH"
    "UlvV1GmNjEcZ6Yc57i555dg/Afczd0reKJTZ4uT+WTuyCBbY03uL3xbqcG0FVeuFj/8qoEphq/5k"
    "ydUt8SStNnYdUU7nbUW9+hDVKsVtz2U1k1tLZ3K8mF9bFrM5UcxkVzMHB7w9hRGpWzAw1p6pzcMl"
    "PnXAk8QuPVlq4Q7REsVyKp1byWbEvJhN5/MrGVKxoQ1M3FoG4SxYiDxYbGjOvMUtSO5cHUPpH6rN"
    "cqWMBiO96799MSKcAQvMA+TV21IMC5uqotnVLq7qbRr2DadJ0hTs6k3y6mQPVVOI813n3vwTIIVC"
    "obxnfM/MC/eF5FeMjTnUrENsqU25T1Y7ltnGijUwsOnX10cy1LXuUEyJq0JaFMSclEqtO2U5lUo9"
    "ZjmWu7jjzP9zQAqFQplh7nHCnD9V0PlPoXy4899d//8BSKFQKLPEZ0xYWIgykYh/1ts/jVcrxbJ0"
    "uf7/G5BCoVBmk08CwsLctCxA1/8Uyge8/mePAQfOAfsvOGd/IcIZ+IY8bseNe/PF8Ntv2otT1RG6"
    "/z+T+//sK/DFu9//JzEbsQOX7v9fmpL29/8g+Adwv7KfMr8zP5LDWefko0g4KgjMScUZfH9G9Mvz"
    "E4Put8JEe2wIJgazqzzFXf8A2EkJOl+9rpTJ9zRbJoLhaC7HvNS9OeJ3mqoMXZ8lfpebsygPXZep"
    "pqtm7MT6NrOMh8+hVCzvj3c7yW5TdGMjOH6S/NhZkQzqJu1xh+RkOhwzXEuJo2x0c+13+Gcq9/e/"
    "3wApFArlf02KCYDPd+ztf3KLMo9gf6AdWYUqYOy/CzGM57jhvkU2/gPdAT/J"
)


def build_fixture():
    decoder = zlib.decompressobj()
    raw = decoder.decompress(base64.b64decode(_ENCODED, validate=True), EXPECTED_SIZE + 1)
    if (len(raw) != EXPECTED_SIZE or not decoder.eof or decoder.unused_data
            or decoder.unconsumed_tail
            or hashlib.sha256(raw).hexdigest() != EXPECTED_SHA256):
        raise ValueError("fixture_pin_mismatch")
    return raw


def _check_database(payload):
    db = sqlite3.connect(":memory:")
    try:
        # Deserialization and all SQL are reached only for the exact known pin.
        db.deserialize(payload)
        db.execute("PRAGMA query_only=ON")
        db.execute("PRAGMA trusted_schema=OFF")
        remaining = 100
        def progress():
            nonlocal remaining
            remaining -= 1
            return remaining <= 0

        db.set_progress_handler(progress, 100)
        def rows(query):
            return db.execute(query).fetchall()

        return (
            rows("PRAGMA query_only") == [(1,)]
            and rows("PRAGMA trusted_schema") == [(0,)]
            and rows("PRAGMA application_id") == [(0x47504B47,)]
            and rows("PRAGMA user_version") == [(10300,)]
            and rows("PRAGMA integrity_check") == [("ok",)]
            and rows("PRAGMA foreign_key_check") == []
            and rows("SELECT type,name FROM sqlite_schema WHERE name NOT LIKE 'sqlite_%' ORDER BY name")
            == [("table","gpkg_contents"),("table","gpkg_geometry_columns"),
                ("table","gpkg_spatial_ref_sys"),("table","synthetic_points")]
            and rows("SELECT srs_id,organization,organization_coordsys_id FROM gpkg_spatial_ref_sys ORDER BY srs_id")
            == [(-1,"NONE",-1),(0,"NONE",0),(4326,"EPSG",4326)]
            and rows("SELECT table_name,data_type,srs_id,min_x,min_y,max_x,max_y FROM gpkg_contents")
            == [("synthetic_points","features",-1,2.0,3.0,2.0,3.0)]
            and rows("SELECT table_name,column_name,geometry_type_name,srs_id,z,m FROM gpkg_geometry_columns")
            == [("synthetic_points","geom","POINT",-1,0,0)]
            and rows("SELECT fid,label,geom FROM synthetic_points")
            == [(1,"Syntetisk punkt",b"GP"+bytes([0,1])+struct.pack("<iBIdd",-1,1,1,2.0,3.0))]
        )
    finally:
        db.close()


def assess_fixture(payload):
    result = {
        "decision": "HOLD", "reason": "invalid_payload",
        "byte_identity_verified": False, "synthetic_database_verified": False,
        "synthetic_geometry_verified": False, "source_schema_verified": False,
        "real_geometry_verified": False, "transport_verified": False,
        "file_read_authorized": False, "upload_authorized": False,
        "pilot_authorized": False, "publication_authorized": False,
    }
    if type(payload) is not bytes or len(payload) != EXPECTED_SIZE:
        return result
    if hashlib.sha256(payload).hexdigest() != EXPECTED_SHA256:
        result["reason"] = "fixture_pin_mismatch"
        return result
    result.update(byte_identity_verified=True, reason="database_mismatch")
    if not payload.startswith(b"SQLite format 3\x00"):
        return result
    try:
        if not _check_database(payload):
            return result
    except (sqlite3.Error, AttributeError, ValueError, TypeError):
        return result
    result.update(synthetic_database_verified=True, synthetic_geometry_verified=True,
                  reason="exact_synthetic_fixture")
    return result
