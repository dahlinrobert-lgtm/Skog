"""Fixed local-only 2025 boundary header reader; not a transfer or approval gate.

A separate supervised caller must establish authorization, deadline, private
staging and cleanup of input copies. No network or native GIS entrypoint.
"""
if __name__ == "__main__":
    print('{"decision":"HOLD","reason":"supervised_reader_required"}')
    raise SystemExit(2)

import sqlite3
import sys
import tempfile
import time
from pathlib import Path

from scripts import sentinel_reference_boundary_2025 as boundary
from scripts import sentinel_reference_laser_boundary_header_contract as header

EXPECTED_RUNTIME = ((3, 12, 16), "3.55.0")
TARGET = ("2580", "25", "Luleå kommun")
WHERE = " FROM main.kommun WHERE kommunkod=? AND lanskod=? AND beslutatnamn=? LIMIT 2"


def _project(db):
    """Fixed SQL projection; never materialize the complete BLOB in Python."""
    rows = db.execute("SELECT typeof(geometri),length(geometri),substr(geometri,1,8)"
                      + WHERE, TARGET).fetchall()
    boundary.require(len(rows) == 1, "boundary_target_count")
    kind, length, first = rows[0]
    boundary.require(kind == "blob" and type(length) is int
                     and 17 < length <= header.MAX_GEOMETRY_BYTES
                     and type(first) is bytes and len(first) == 8,
                     "boundary_target_blob")
    boundary.require(first[:3] == b"GP\x00" and not first[3] & 0xF0
                     and ((first[3] >> 1) & 7) in (0, 1),
                     "boundary_initial_header")
    extent = 17 + 32 * ((first[3] >> 1) & 7)
    boundary.require(length > extent, "boundary_target_extent")
    rows = db.execute("SELECT substr(geometri,1,?)" + WHERE,
                      (extent, *TARGET)).fetchall()
    boundary.require(len(rows) == 1 and type(rows[0][0]) is bytes
                     and len(rows[0][0]) == extent and rows[0][0][:8] == first,
                     "boundary_projection_mismatch")
    result = header.screen_boundary_header(rows[0][0], length)
    boundary.require(result["header_screen_consistent"], result["reason"])
    return result


def review_local_pair(zip_path, gpkg_path, *, deadline):
    """Return sanitized header receipt after exact pin/census, or raise.

    Deadline is a caller-provided absolute monotonic time, at most 300 seconds
    ahead. Checkpoints and SQLite progress handler are cooperative, NOT a hard
    deadline for I/O, transfer, or cleanup. Caller must supervise separately.
    """
    def live():
        return time.monotonic() < deadline

    boundary.require(type(deadline) in (int, float)
                     and 0 < deadline - time.monotonic() <= 300,
                     "boundary_deadline_invalid")
    boundary.require((tuple(sys.version_info[:3]), sqlite3.sqlite_version)
                     == EXPECTED_RUNTIME, "boundary_runtime_version_mismatch")
    payload = boundary.read_pinned(zip_path, boundary.ZIP_BYTES, boundary.ZIP_SHA)
    boundary.require(live(), "boundary_deadline_expired")
    standalone = boundary.read_pinned(gpkg_path, boundary.GPKG_BYTES, boundary.GPKG_SHA)
    boundary.require(live(), "boundary_deadline_expired")
    member = boundary.member_bytes(payload, boundary.GPKG_BYTES)
    boundary.require(member == standalone, "member_identity_mismatch")
    boundary.require(live(), "boundary_deadline_expired")
    with tempfile.TemporaryDirectory(prefix="skog-boundary-header-") as directory:
        path = Path(directory) / "private.gpkg"
        path.write_bytes(member)
        boundary.require(live(), "boundary_deadline_expired")
        db = sqlite3.connect(path.as_uri() + "?mode=ro&immutable=1", uri=True)
        try:
            db.set_progress_handler(lambda: int(not live()), 1000)
            db.execute("PRAGMA trusted_schema=OFF")
            db.execute("PRAGMA query_only=ON")
            # No extension enabling, dynamic SQL, geometry functions or GIS.
            census = boundary.census(db)
            boundary.require(live(), "boundary_deadline_expired")
            result = _project(db)
        finally:
            db.close()
    boundary.require(live(), "boundary_deadline_expired")
    return dict(result, source_byte_pin_verified=True,
                archive_sha256=boundary.ZIP_SHA, member_sha256=boundary.GPKG_SHA,
                source_census=census, query_scope="kommun:2580:25",
                sqlite_version=sqlite3.sqlite_version,
                python_version=".".join(map(str, sys.version_info[:3])),
                runtime_version_match=True, temporary_database_cleanup_complete=True,
                physical_page_reads_bounded_to_prefix=False,
                input_copy_cleanup_verified=False, hard_deadline_verified=False)
