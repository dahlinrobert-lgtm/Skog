"""Offline restricted MLSD-style wire fixture, not a live listing parser.

Only finite fabricated transcripts; no network, path, real credentials or
storage. Deliberately rejects unsupported facts/types and empty wire data.
"""
if __name__ == "__main__":
    print('{"status":"blocked","reason":"ftps_activation_not_implemented","network_requests":0}')
    raise SystemExit(2)

from . import sentinel_reference_laser_ftps_inventory_contract as inventory
from . import sentinel_reference_laser_ftps_transport_rehearsal as transport

MAX_LINE_BYTES = 512
FACTS = {"type", "size", "modify"}


def _wire_entries(raw):
    if type(raw) is not bytes or not 0 < len(raw) <= inventory.MAX_FIXTURE_BYTES:
        raise inventory.Stop("wire_byte_budget")
    if not raw.endswith(b"\r\n"):
        raise inventory.Stop("wire_incomplete_line")
    lines = raw[:-2].split(b"\r\n")
    if len(lines) > inventory.MAX_ROWS:
        raise inventory.Stop("row_budget")
    entries = []
    for line in lines:
        if not 0 < len(line) <= MAX_LINE_BYTES:
            raise inventory.Stop("wire_line_budget")
        # No tabs, control characters, UTF-8 guess or silent replacement.
        if any(c < 32 or c > 126 for c in line):
            raise inventory.Stop("wire_encoding")
        fact_text, separator, name = line.decode("ascii").partition(" ")
        if separator != " " or not fact_text.endswith(";"):
            raise inventory.Stop("wire_line_shape")
        facts = {}
        for pair in fact_text[:-1].split(";"):
            key, eq, value = pair.partition("=")
            key = key.lower()
            if eq != "=" or not key or not value:
                raise inventory.Stop("wire_fact_shape")
            if key not in FACTS:
                raise inventory.Stop("unexpected_fact")
            if key in facts:
                raise inventory.Stop("wire_duplicate_fact")
            facts[key] = value.lower() if key == "type" else value
        entries.append({"name": name, "facts": facts})
    return entries


def _parse_wire(raw):
    return inventory._census({"fixture_complete": True, "entries": _wire_entries(raw)})


def rehearse_wire_transcript(transcript):
    """Validate terminal transfer/close before interpreting artificial rows."""
    reason, raw = transport._validated_payload(transcript)
    if reason is not None:
        return transport._report(reason)
    try:
        census = _parse_wire(raw)
    except inventory.Stop as exc:
        return transport._report(exc.args[0])
    except (ValueError, TypeError, RecursionError, OverflowError):
        return transport._report("wire_invalid")
    return transport._report("synthetic_mlsd_census_complete", census)
