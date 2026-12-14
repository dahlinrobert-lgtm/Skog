"""Offline date lookup; does not establish pixel provenance."""
import csv
import io
from types import MappingProxyType
from scripts.validate_satmosaik_metadata import validate, members


class DateLookup:
    def __init__(self, raw: bytes):
        if not isinstance(raw, bytes):
            raise TypeError("immutable archive bytes required")
        report = validate(raw)
        self.sha256 = report["sha256"]
        records = {}
        for year, data in members(raw, "Satmosaik_2_0/Metadata/").items():
            for row in csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline="")):
                records[year, int(row["Mosaic_index"])] = MappingProxyType(dict(row))
        self._records = MappingProxyType(records)

    def lookup(self, year: int, index: int):
        if type(year) is not int or type(index) is not int:
            raise TypeError("integer year and index required")
        row = self._records.get((year, index))
        return {
            "year": year, "index": index, "archive_sha256": self.sha256,
            "status": "metadata_match" if row is not None else "unknown",
            "observation_date": row["Imaging_DateTime"][:10] if row is not None else None,
            "observation_timestamp_original": row["Imaging_DateTime"] if row is not None else None,
            "timezone": None,
            "source_metadata": dict(row) if row is not None else None,
            "pixel_provenance_verified": False,
        }
