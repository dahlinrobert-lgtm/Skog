"""Offline-only bounded synthetic MLSD-like inventory contract.

No FTP client, credentials, listing, path selection, original data or storage
operations. The private fixture interface is not a live transport contract.
"""
import datetime as dt
import json
import re
import sys

MAX_ROWS = 256
MAX_FIXTURE_BYTES = 65536
MAX_FILE_BYTES = 1 << 40
MAX_TOTAL_BYTES = 1 << 44
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_. -]{0,127}", re.ASCII)
SIZE = re.compile(r"0|[1-9][0-9]{0,12}", re.ASCII)
MODIFY = re.compile(r"[0-9]{14}", re.ASCII)
RESERVED = {"CON", "PRN", "AUX", "NUL", *(f"COM{n}" for n in range(1, 10)),
            *(f"LPT{n}" for n in range(1, 10))}
FLAGS = ("actual_source_presence_verified", "actual_historical_coverage_verified",
         "actual_reference_verified", "model_evaluation_authorized",
         "live_execution_authorized", "download_authorized", "storage_write_authorized")


class Stop(ValueError):
    pass


def _unique(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise Stop("fixture_invalid")
        out[key] = value
    return out


def _report(reason, census=None):
    return {"status": "blocked", "reason": reason, "synthetic_census": census,
            "network_requests": 0, "source_files_opened": 0,
            "source_bytes_downloaded": 0, "storage_writes": 0,
            "listing_is_historical_coverage_evidence": False,
            "modify_is_acquisition_date": False, **dict.fromkeys(FLAGS, False)}


def _safe_name(value):
    if (type(value) is not str or NAME.fullmatch(value) is None
            or value.endswith((".", " "))
            or value.split(".", 1)[0].rstrip(" ").upper() in RESERVED):
        raise Stop("unsafe_name")
    return value.casefold()


def _modify(value):
    if type(value) is not str or MODIFY.fullmatch(value) is None:
        raise Stop("invalid_modify")
    try:
        # Remote modification timestamp only, never scan or publication date.
        stamp = dt.datetime.strptime(value, "%Y%m%d%H%M%S")
        if stamp.strftime("%Y%m%d%H%M%S") != value:
            raise Stop("invalid_modify")
    except ValueError:
        raise Stop("invalid_modify") from None


def _census(fixture):
    if (type(fixture) is not dict or set(fixture) != {"fixture_complete", "entries"}
            or fixture["fixture_complete"] is not True or type(fixture["entries"]) is not list):
        raise Stop("fixture_incomplete")
    entries = fixture["entries"]
    if len(entries) > MAX_ROWS:
        raise Stop("row_budget")
    seen = set()
    file_count = directory_count = bytes_total = largest = with_modify = 0
    categories = dict(archive=0, raster_extension=0, other=0)
    for row in entries:
        if type(row) is not dict or set(row) != {"name", "facts"} or type(row["facts"]) is not dict:
            raise Stop("fixture_invalid")
        name = _safe_name(row["name"])
        if name in seen:
            raise Stop("duplicate_name")
        seen.add(name)
        facts = row["facts"]
        kind = facts.get("type")
        if type(kind) is not str or kind not in ("file", "dir"):
            raise Stop("unsupported_type")
        if set(facts) - {"type", "size", "modify"}:
            raise Stop("unexpected_fact")
        if "modify" in facts:
            _modify(facts["modify"])
            with_modify += 1
        if kind == "dir":
            if "size" in facts:
                raise Stop("invalid_size")
            directory_count += 1
            continue
        size = facts.get("size")
        if type(size) is not str or SIZE.fullmatch(size) is None:
            raise Stop("invalid_size")
        n = int(size)
        if n > MAX_FILE_BYTES or bytes_total + n > MAX_TOTAL_BYTES:
            raise Stop("byte_budget")
        bytes_total += n
        largest = max(largest, n)
        file_count += 1
        category = ("archive" if name.endswith((".zip", ".gz", ".7z")) else
                    "raster_extension" if name.endswith((".tif", ".tiff")) else "other")
        categories[category] += 1
    return {"entries": len(entries), "files": file_count, "directories": directory_count,
            "declared_file_bytes": bytes_total, "largest_declared_file_bytes": largest,
            "entries_with_modify": with_modify, "suffix_counts": categories}


def review_synthetic(raw):
    """Review only supplied artificial bytes; no file/stream/path is accepted."""
    try:
        if type(raw) is not bytes or not 0 < len(raw) <= MAX_FIXTURE_BYTES:
            raise Stop("fixture_byte_budget")
        fixture = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique)
        return _report("synthetic_inventory_complete", _census(fixture))
    except Stop as exc:
        # Every Stop site uses a fixed local enum, never fixture text.
        return _report(exc.args[0])
    except (ValueError, TypeError, RecursionError, OverflowError):
        return _report("fixture_invalid")


def main():
    # No CLI flags, input paths, credentials, environment or network.
    print(json.dumps(_report("ftps_activation_not_implemented"), sort_keys=True))
    return 2


if __name__ == "__main__":
    sys.exit(main())
